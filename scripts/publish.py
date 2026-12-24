"""Append-only releases and a transactional active pointer. No legacy rows deleted."""
import argparse
import datetime as dt
import json
import math
import os
from pathlib import Path
import psycopg
from release import validate_snapshot

def publishable_families(region):
    return {(r['mode'],r['model'],r['h']) for r in region.get('runs',[]) if r.get('publishable')}

def verify_temporal_successor(previous, snapshot, today=None):
    """Permit expired targets to retire only on a complete, newer observation release."""
    cutoff=(today or dt.datetime.now(dt.timezone.utc).date()).isoformat()
    for city,old in previous:
        new=snapshot["regions"][city]
        by_date={r["date"]:r for r in new.get("provinceHistory",[])}
        history=old.get("provinceHistory",[])
        if not history or not by_date or max(by_date)<=max(r["date"] for r in history):
            raise ValueError(f"Temporal release must advance real observation history for {city}")
        for row in history:
            updated=by_date.get(row["date"])
            if updated is None or any(not _same_observation(value,updated.get(k)) for k,value in row.items()):
                raise ValueError(f"Historical province observation changed for {city} {row['date']}")
        for key in ("experimentCells","cells","spatialExperiments"):
            if old.get(key) and new.get(key)!=old[key]:
                raise ValueError(f"Archived spatial data changed for {city}: {key}")
        family=lambda r:(r["mode"],r["model"],r["h"])
        new_runs=new.get("runs",[])
        if not {family(r) for r in old.get("runs",[])} <= {family(r) for r in new_runs}:
            raise ValueError(f"Forecast families disappeared for {city}")
        live={family(r) for r in new_runs if r.get("publishable") and r["date"][:10]>=cutoff}
        required={family(r) for r in old.get("runs",[]) if r.get("publishable") and r["date"][:10]>=cutoff}
        if not required<=live:
            raise ValueError(f"Unexpired published forecast family lost for {city}")
    if not any(r.get("publishable") and r["date"][:10]>=cutoff for region in snapshot["regions"].values()
               for r in region.get("runs",[]) if r["mode"]=="province"):
        raise ValueError("Temporal successor has no current publishable province forecasts")


def _same_observation(old,new):
    if isinstance(old,(int,float)) and isinstance(new,(int,float)):
        return math.isclose(old,new,abs_tol=1e-9,rel_tol=1e-12)
    return old==new


def publish_snapshot(snapshot, *, connection=None, initialize=False, seed_only=False, allow_coverage_drop=False, temporal_successor_of=None):
    validate_snapshot(snapshot)
    release_id=snapshot['release']['id']
    with psycopg.connect(connection if connection is not None else os.environ.get('DATABASE_URL','')) as db:
        if initialize:
            db.execute(Path('sql/init.sql').read_text(encoding='utf8'))
        # Serialize publishers. A failure rolls back inserts and activation together.
        db.execute('SELECT pg_advisory_xact_lock(73682119)')
        active=db.execute('SELECT release_id FROM lst_active_release WHERE singleton=true').fetchone()
        if seed_only and active:
            return active[0]
        if temporal_successor_of is not None:
            if not active or active[0]!=temporal_successor_of or allow_coverage_drop:
                raise ValueError("Active release changed before temporal successor validation")
            previous=db.execute("SELECT name,result FROM lst_release_province WHERE release_id=%s",(active[0],)).fetchall()
            verify_temporal_successor(previous,snapshot)
        elif active and not allow_coverage_drop:
            previous=db.execute("SELECT name,result FROM lst_release_province WHERE release_id=%s",(active[0],)).fetchall()
            dropped=[city for city,region in previous if not publishable_families(region)<=publishable_families(snapshot['regions'].get(city,{}))
                     or len(snapshot['regions'].get(city,{}).get('runs',[]))<len(region.get('runs',[]))]
            if dropped:raise ValueError('Tahmin kapsamı azaldı; açık inceleme gerekli: '+', '.join(dropped))
        existing=db.execute('SELECT metadata FROM lst_release WHERE id=%s',(release_id,)).fetchone()
        if existing:
            raise ValueError('Yayın kimliği zaten kayıtlı; geçmiş yayın değiştirilmez')
        db.execute('INSERT INTO lst_release(id,metadata) VALUES(%s,%s::jsonb)',(release_id,json.dumps(snapshot['release'])))
        for feature in snapshot['features']:
            city=feature['properties']['name']
            db.execute('''INSERT INTO lst_release_province(release_id,name,geom,result)
                VALUES(%s,%s,ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(%s),4326)),%s::jsonb)''',
                (release_id,city,json.dumps(feature['geometry']),json.dumps(snapshot['regions'][city],allow_nan=False)))
        count=db.execute('SELECT count(*) FROM lst_release_province WHERE release_id=%s',(release_id,)).fetchone()[0]
        if count!=81:raise ValueError('Yayın il sayısı 81 değil')
        db.execute('''INSERT INTO lst_active_release(singleton,release_id) VALUES(true,%s)
            ON CONFLICT(singleton) DO UPDATE SET release_id=excluded.release_id''',(release_id,))
    return release_id

def activate_existing(release_id,expected_current,*,connection=None):
    """Explicit owner-authorized rollback; immutable rows remain intact; CAS prevents races."""
    if not release_id or not expected_current:raise ValueError('Target and expected current release are required')
    with psycopg.connect(connection if connection is not None else os.environ.get('DATABASE_URL','')) as db:
        db.execute('SELECT pg_advisory_xact_lock(73682119)')
        active=db.execute('SELECT release_id FROM lst_active_release WHERE singleton=true').fetchone()
        if not active or active[0]!=expected_current:raise ValueError('Active release changed; rollback rejected')
        meta=db.execute('SELECT metadata FROM lst_release WHERE id=%s',(release_id,)).fetchone()
        rows=db.execute('SELECT name,result,ST_AsGeoJSON(geom)::json FROM lst_release_province WHERE release_id=%s',(release_id,)).fetchall()
        if not meta:raise ValueError('Unknown rollback release')
        validate_snapshot(dict(release=meta[0],regions={n:r for n,r,g in rows},
            features=[dict(properties=dict(name=n),geometry=g) for n,r,g in rows]))
        db.execute('UPDATE lst_active_release SET release_id=%s WHERE singleton=true',(release_id,))
    return dict(previous_release=expected_current,active_release=release_id)

if __name__=='__main__':
    p=argparse.ArgumentParser();choice=p.add_mutually_exclusive_group(required=True)
    choice.add_argument('--snapshot',type=Path)
    choice.add_argument('--activate-existing',help='Changes the active DB pointer; requires separate owner approval')
    p.add_argument('--expected-current',help='Required for rollback; compare-and-swap guard')
    p.add_argument('--initialize',action='store_true',help='Şema oluşturur; mevcut DB için önce onay alın')
    p.add_argument('--seed-only',action='store_true',help='Etkin yayın varsa dokunma')
    p.add_argument('--allow-coverage-drop',action='store_true',help='Yalnızca kullanıcı kapsam azalmasını onayladıktan sonra')
    a=p.parse_args()
    if a.activate_existing:
        if not a.expected_current or a.initialize or a.seed_only or a.allow_coverage_drop:p.error('Rollback requires --expected-current and no publish flags')
        print(json.dumps(activate_existing(a.activate_existing,a.expected_current)))
    else:
        print(publish_snapshot(json.loads(a.snapshot.read_text(encoding='utf8')),initialize=a.initialize,seed_only=a.seed_only,allow_coverage_drop=a.allow_coverage_drop))
