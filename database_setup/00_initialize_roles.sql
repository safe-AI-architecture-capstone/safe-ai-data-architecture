-- Mockbuster AI
-- Consolidated role initialization and shared security controls.
-- Based on the original Mockbuster role setup and security migrations.
-- Requires PostgreSQL 16 or later.

DO $$
BEGIN
    IF EXISTS (
        SELECT 1 FROM pg_roles
        WHERE rolname IN (
            'manager', 'employee', 'analyst',
            'reporting_agent', 'auth_service', 'admin_role'
        )
    ) THEN
        RAISE EXCEPTION
            'Existing application roles detected. Use a fresh PostgreSQL instance.';
    END IF;
END
$$;

CREATE ROLE manager
    NOLOGIN INHERIT NOSUPERUSER NOCREATEDB
    NOCREATEROLE NOREPLICATION NOBYPASSRLS;

CREATE ROLE employee
    NOLOGIN INHERIT NOSUPERUSER NOCREATEDB
    NOCREATEROLE NOREPLICATION NOBYPASSRLS;

CREATE ROLE analyst
    NOLOGIN INHERIT NOSUPERUSER NOCREATEDB
    NOCREATEROLE NOREPLICATION NOBYPASSRLS;

CREATE ROLE reporting_agent
    LOGIN NOINHERIT NOSUPERUSER NOCREATEDB
    NOCREATEROLE NOREPLICATION NOBYPASSRLS
    CONNECTION LIMIT 5;

CREATE ROLE auth_service
    LOGIN NOINHERIT NOSUPERUSER NOCREATEDB
    NOCREATEROLE NOREPLICATION NOBYPASSRLS
    CONNECTION LIMIT 5;

-- Prevent unauthorized schema and temporary object creation.

REVOKE CREATE ON SCHEMA public FROM PUBLIC;

REVOKE TEMPORARY ON DATABASE pagila FROM PUBLIC;

-- Remove public access to reporting data.

REVOKE ALL ON ALL TABLES IN SCHEMA public FROM PUBLIC;

REVOKE ALL ON ALL SEQUENCES IN SCHEMA public FROM PUBLIC;

-- Prevent execution of the privileged customer rewards function.

REVOKE EXECUTE ON FUNCTION
    public.rewards_report(integer, numeric)
FROM PUBLIC;

CREATE SCHEMA IF NOT EXISTS reporting AUTHORIZATION postgres;

REVOKE ALL ON SCHEMA reporting FROM PUBLIC;

GRANT USAGE ON SCHEMA public, reporting
TO manager, employee, analyst;
