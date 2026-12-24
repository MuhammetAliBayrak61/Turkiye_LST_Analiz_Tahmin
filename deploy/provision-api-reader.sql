\set ON_ERROR_STOP on
-- Review the target tables and PUBLIC grants before running this file.
CREATE ROLE lst_api_reader LOGIN NOINHERIT NOSUPERUSER NOCREATEDB NOCREATEROLE NOREPLICATION NOBYPASSRLS;
\password lst_api_reader
REVOKE CREATE, TEMPORARY ON DATABASE lst FROM lst_api_reader;
REVOKE ALL ON SCHEMA public FROM lst_api_reader;
REVOKE ALL ON public.lst_release, public.lst_release_province, public.lst_active_release FROM lst_api_reader;
REVOKE ALL ON public.lst_release, public.lst_release_province, public.lst_active_release FROM PUBLIC;
GRANT CONNECT ON DATABASE lst TO lst_api_reader;
GRANT USAGE ON SCHEMA public TO lst_api_reader;
GRANT SELECT ON public.lst_release, public.lst_release_province, public.lst_active_release TO lst_api_reader;
ALTER ROLE lst_api_reader IN DATABASE lst SET default_transaction_read_only = on;
