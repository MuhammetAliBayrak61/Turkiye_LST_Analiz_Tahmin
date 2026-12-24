"""Provision and verify an API reader only in the dedicated local staging cluster."""
import argparse
import json
from pathlib import Path
import sys
from uuid import uuid4
import psycopg
from psycopg import sql
from psycopg.errors import InsufficientPrivilege

DB="lst_v7_staging"
OWNER="lst_staging"
READER="lst_api_reader"
TABLES=("lst_release","lst_release_province","lst_active_release")
LABEL="Türkiye LST isolated staging API reader v8"


def connect(user,secret):
    return psycopg.connect(host="db",dbname=DB,user=user,password=Path(secret).read_text().strip(),
                           connect_timeout=5,application_name="lst_staging_acl")


def provision(admin,reader_secret):
    with connect(OWNER,admin) as db:
        if db.execute("SELECT current_database(),current_user").fetchone()!=(DB,OWNER):
            raise ValueError("Unexpected target")
        db.execute("SELECT pg_advisory_xact_lock(73682120)")
        others=db.execute("SELECT rolname FROM pg_roles WHERE rolcanlogin AND rolname<>ALL(%s)",([OWNER,READER],)).fetchall()
        if others:
            raise ValueError("Unexpected users in this cluster; inspect PUBLIC grants first")
        dbs=db.execute("SELECT datname FROM pg_database WHERE datallowconn").fetchall()
        if any(name not in (DB,"postgres","template1","template_postgis") for (name,) in dbs):
            raise ValueError("Unexpected databases in this dedicated cluster")
        existing=db.execute("SELECT shobj_description(oid,'pg_authid') FROM pg_roles WHERE rolname=%s",(READER,)).fetchone()
        if existing and existing[0]!=LABEL:
            raise ValueError("Existing unmanaged reader login")
        if not existing:
            db.execute("CREATE ROLE lst_api_reader LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS")
            db.execute(sql.SQL("COMMENT ON ROLE lst_api_reader IS {}").format(sql.Literal(LABEL)))
            # libpq derives the SCRAM verifier client-side. Disable statement and error
            # statement logging during credential provisioning.
            db.execute("SET LOCAL password_encryption='scram-sha-256'")
            db.execute("SET LOCAL log_statement='none'")
            db.execute("SET LOCAL log_min_error_statement='panic'")
            db.pgconn.change_password(READER.encode(),reader_secret.read_bytes().strip())
        for (name,) in dbs:
            db.execute(sql.SQL("REVOKE CONNECT, TEMPORARY, CREATE ON DATABASE {} FROM PUBLIC").format(sql.Identifier(name)))
        db.execute("GRANT CONNECT ON DATABASE lst_v7_staging TO lst_api_reader")
        db.execute("REVOKE CREATE ON SCHEMA public FROM PUBLIC")
        db.execute("GRANT USAGE ON SCHEMA public TO lst_api_reader")
        for (schema,) in db.execute("SELECT nspname FROM pg_namespace WHERE nspname IN ('topology','tiger','tiger_data')"):
            db.execute(sql.SQL("REVOKE ALL ON SCHEMA {} FROM PUBLIC").format(sql.Identifier(schema)))
        db.execute("REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC")
        db.execute("REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC")
        db.execute("GRANT SELECT ON public.lst_release,public.lst_release_province,public.lst_active_release TO lst_api_reader")
        db.execute("ALTER ROLE lst_api_reader IN DATABASE lst_v7_staging SET default_transaction_read_only=on")


def verify(admin,secret):
    probe="lst_acl_probe_"+uuid4().hex
    result={"reader":READER,"database":DB,"rejected":{}}
    with connect(OWNER,admin) as db:
        db.execute(sql.SQL("CREATE TABLE public.{} (id integer)").format(sql.Identifier(probe)))
    try:
        with connect(READER,secret) as reader:
            reader.autocommit=True
            identity,read_only=reader.execute("SELECT current_user,current_setting('default_transaction_read_only')").fetchone()
            if identity!=READER or read_only!="on":
                raise ValueError("Unexpected database identity or transaction default")
            perms=reader.execute("""SELECT n.nspname,c.relname FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace
                WHERE n.nspname NOT LIKE 'pg_%' AND n.nspname<>'information_schema' AND c.relkind IN ('r','v','m','p','f')
                AND has_schema_privilege(n.oid,'USAGE') AND has_table_privilege(c.oid,'SELECT') ORDER BY 2""").fetchall()
            if set(perms)!={("public",t) for t in TABLES}:raise ValueError("Unexpected effective application relation grants")
            result["readable_relations"]=[name for _,name in perms]
            for table in TABLES:
                reader.execute(sql.SQL("SELECT 1 FROM public.{} LIMIT 1").format(sql.Identifier(table))).fetchall()
            databases=reader.execute("SELECT datname FROM pg_database WHERE datallowconn AND has_database_privilege(datname,'CONNECT')").fetchall()
            if databases!=[(DB,)]:raise ValueError("Reader can connect outside staging")
            owner=reader.execute("""SELECT bool_or(pg_has_role(c.relowner,'MEMBER') OR pg_has_role(n.nspowner,'MEMBER')
                OR has_table_privilege(c.oid,'INSERT,UPDATE,DELETE,TRUNCATE,TRIGGER,REFERENCES'))
                FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname='public' AND c.relname=ANY(%s)""",(list(TABLES),)).fetchone()[0]
            if owner:raise ValueError("Reader has application owner or write privileges")
            memberships=reader.execute("SELECT count(*) FROM pg_auth_members WHERE member=(SELECT oid FROM pg_roles WHERE rolname=current_user)").fetchone()[0]
            if memberships:raise ValueError("Unexpected indirect reader memberships")
            result["role_memberships"]=memberships
            # Read-write transactions prove ACL denials independently of the default setting.
            for name,query in {"INSERT":"INSERT INTO lst_release(id,metadata) SELECT 'unused','{}'::jsonb WHERE false",
                  "UPDATE":"UPDATE lst_release SET metadata=metadata WHERE false","DELETE":"DELETE FROM lst_release WHERE false",
                  "CREATE":"CREATE TABLE public.lst_acl_test_create(id integer)","CREATE_TEMP":"CREATE TEMP TABLE lst_acl_temp(id integer)",
                  "TRUNCATE":"TRUNCATE lst_release",
                  "ALTER":"ALTER TABLE lst_release ADD COLUMN lst_acl_test integer",
                  "SET_ROLE":"SET ROLE lst_staging",
                  "DROP":sql.SQL("DROP TABLE public.{}").format(sql.Identifier(probe))}.items():
                reader.execute("BEGIN READ WRITE")
                try:
                    reader.execute(query)
                except InsufficientPrivilege as exc:
                    result["rejected"][name]=exc.sqlstate
                else:
                    raise ValueError("Unexpectedly permitted "+name)
                finally:
                    reader.execute("ROLLBACK")
            result["connected_databases"]=[d for (d,) in databases]
            result["active_release"]=reader.execute("SELECT release_id FROM lst_active_release").fetchone()[0]
    finally:
        with connect(OWNER,admin) as db:
            db.execute(sql.SQL("DROP TABLE public.{}").format(sql.Identifier(probe)))
    return result


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify-only",action="store_true")
    parser.add_argument("--admin-secret",type=Path,default=Path("/run/secrets/staging_db_password"))
    parser.add_argument("--reader-secret",type=Path,default=Path("/run/secrets/staging_api_password"))
    a=parser.parse_args()
    try:
        if not a.verify_only:provision(a.admin_secret,a.reader_secret)
        print(json.dumps(verify(a.admin_secret,a.reader_secret)))
    except Exception as e:
        print("Staging reader check failed: "+type(e).__name__+" "+str(getattr(e,"sqlstate","") or ""),file=sys.stderr)
        sys.exit(1)
