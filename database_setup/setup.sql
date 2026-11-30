-- ============================================
-- MOCKBUSTER AI CONSOLIDATED DATABASE SETUP
-- PostgreSQL 16+
-- Run as postgres after Pagila initialization.
-- Requires a fresh PostgreSQL instance.
-- ============================================

\set ON_ERROR_STOP on

BEGIN;

DO $$
BEGIN
    IF current_database() <> 'pagila' THEN
        RAISE EXCEPTION 'Setup must target the pagila database.';
    END IF;

    IF current_user <> 'postgres' THEN
        RAISE EXCEPTION 'Setup must be executed as postgres.';
    END IF;
END
$$;

\echo Initializing application roles...
\ir 00_initialize_roles.sql

\echo Creating approved reporting views...
\ir 01_reporting_views.sql

\echo Configuring manager permissions...
\ir 02_manager.sql

\echo Configuring employee permissions...
\ir 03_employee.sql

\echo Configuring analyst permissions...
\ir 04_analyst.sql

\echo Configuring reporting agent...
\ir 05_reporting_agent.sql

\echo Configuring authentication service...
\ir 06_auth_service.sql

COMMIT;

\echo Mockbuster AI database setup complete.
\echo Configure service passwords and application accounts next.
