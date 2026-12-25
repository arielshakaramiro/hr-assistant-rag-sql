-- One-time bootstrap for a MANAGED Postgres (e.g. Neon) deploy.
--
-- Local dev uses docker/init-ro-role.sql, which Postgres runs automatically on first init and
-- uses the psql `\connect` meta-command. A managed provider does NOT run that script and the
-- meta-command only works in the psql CLI, so run THIS file once against the target database
-- before the first `alembic upgrade head`. Without it the RLS migration's `GRANT ... TO hr_ro`
-- fails because the role does not exist yet.
--
-- Connect to the application database (the one in DATABASE_URL) and run:
--   psql "<DATABASE_URL>" -f docker/neon-bootstrap.sql
-- It is idempotent — safe to run again.

-- pgvector, used by the policy-chunk embeddings.
CREATE EXTENSION IF NOT EXISTS vector;

-- The read-only role the SQL agent connects as (DATABASE_URL_RO). SELECT only; row scope and
-- table grants are applied by the Alembic RLS migration after the tables exist. Use a strong
-- password that matches DATABASE_URL_RO (do not keep the dev default in a real deploy).
DO $$
BEGIN
    IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'hr_ro') THEN
        CREATE ROLE hr_ro WITH LOGIN PASSWORD 'CHANGE_ME_TO_MATCH_DATABASE_URL_RO';
    END IF;
END
$$;

GRANT USAGE ON SCHEMA public TO hr_ro;
-- Future tables created by the migration owner are SELECT-able by hr_ro (row scope enforced
-- separately by the RLS policies in the migration).
ALTER DEFAULT PRIVILEGES IN SCHEMA public GRANT SELECT ON TABLES TO hr_ro;
