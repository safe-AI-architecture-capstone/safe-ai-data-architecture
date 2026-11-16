
-- ============================================
-- MOCKBUSTER AI DATABASE ROLE SETUP
-- PostgreSQL 16+
-- Run as postgres against the pagila database
-- ============================================

BEGIN;

-- 1. CREATE BUSINESS ROLES

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1 FROM pg_roles WHERE rolname = 'manager'
    ) THEN
        CREATE ROLE manager NOLOGIN;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_roles WHERE rolname = 'employee'
    ) THEN
        CREATE ROLE employee NOLOGIN;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_roles WHERE rolname = 'analyst'
    ) THEN
        CREATE ROLE analyst NOLOGIN;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_roles WHERE rolname = 'admin_role'
    ) THEN
        CREATE ROLE admin_role NOLOGIN;
    END IF;

    IF NOT EXISTS (
        SELECT 1 FROM pg_roles
        WHERE rolname = 'reporting_agent'
    ) THEN
        CREATE ROLE reporting_agent LOGIN NOINHERIT;
    END IF;
END
$$;

-- 2. ENSURE REPORTING AGENT DOES NOT
-- AUTOMATICALLY INHERIT ROLE PRIVILEGES

ALTER ROLE reporting_agent NOINHERIT;

GRANT CONNECT ON DATABASE pagila TO reporting_agent;

-- 3. GRANT SCHEMA ACCESS

GRANT USAGE ON SCHEMA public
TO manager, employee, analyst, admin_role;

-- 4. MANAGER REPORTING ACCESS
-- Existing project policy: all public tables

GRANT SELECT ON ALL TABLES IN SCHEMA public
TO manager;

-- 5. EMPLOYEE REPORTING ACCESS

GRANT SELECT ON TABLE
    public.film,
    public.category,
    public.film_category,
    public.actor
TO employee;

-- 6. ANALYST REPORTING ACCESS

GRANT SELECT ON TABLE
    public.film,
    public.category,
    public.film_category,
    public.actor
TO analyst;

-- 7. ADMINISTRATOR
-- No additional table privileges are granted.
-- Add only the permissions approved by your team.

-- 8. EXPLICIT ROLE SWITCHING
-- PostgreSQL 16+ membership options

GRANT manager TO reporting_agent
    WITH INHERIT FALSE, SET TRUE;

GRANT employee TO reporting_agent
    WITH INHERIT FALSE, SET TRUE;

GRANT analyst TO reporting_agent
    WITH INHERIT FALSE, SET TRUE;

GRANT admin_role TO reporting_agent
    WITH INHERIT FALSE, SET TRUE;

COMMIT;

-- 9. VERIFY ROLE CONFIGURATION

SELECT
    rolname,
    rolcanlogin,
    rolinherit
FROM pg_roles
WHERE rolname IN (
    'manager',
    'employee',
    'analyst',
    'admin_role',
    'reporting_agent'
)
ORDER BY rolname;

-- 10. VERIFY REPORTING PERMISSIONS

SELECT
    role_name,
    has_table_privilege(
        role_name, 'public.film', 'SELECT'
    ) AS film,
    has_table_privilege(
        role_name, 'public.category', 'SELECT'
    ) AS category,
    has_table_privilege(
        role_name, 'public.film_category', 'SELECT'
    ) AS film_category,
    has_table_privilege(
        role_name, 'public.actor', 'SELECT'
    ) AS actor,
    has_table_privilege(
        role_name, 'public.payment', 'SELECT'
    ) AS payment
FROM (
    VALUES
        ('manager'),
        ('employee'),
        ('analyst'),
        ('admin_role')
) AS roles(role_name);
