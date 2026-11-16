
-- ============================================
-- MOCKBUSTER AI AUTHENTICATION SETUP
-- Run as postgres against the pagila database
-- ============================================

BEGIN;

-- 1. CREATE AUTHENTICATION SCHEMA

CREATE SCHEMA IF NOT EXISTS auth;

-- 2. CREATE APPLICATION USERS TABLE

CREATE TABLE IF NOT EXISTS auth.app_users (
    user_id BIGINT GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    username VARCHAR(100) NOT NULL UNIQUE,

    password_hash TEXT NOT NULL,

    app_role VARCHAR(20) NOT NULL
        CHECK (app_role IN (
            'manager',
            'employee',
            'analyst'
        )),

    is_active BOOLEAN NOT NULL DEFAULT TRUE,

    created_at TIMESTAMPTZ NOT NULL
        DEFAULT CURRENT_TIMESTAMP
);

-- 3. CREATE AUTHENTICATION DATABASE ROLE

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_roles
        WHERE rolname = 'auth_service'
    ) THEN
        CREATE ROLE auth_service LOGIN NOINHERIT;
    END IF;
END
$$;

-- 4. GRANT DATABASE CONNECTION

GRANT CONNECT ON DATABASE pagila
TO auth_service;

-- 5. GRANT AUTH SCHEMA ACCESS

GRANT USAGE ON SCHEMA auth
TO auth_service;

-- 6. GRANT MINIMUM LOGIN QUERY PERMISSIONS

GRANT SELECT (
    user_id,
    username,
    password_hash,
    app_role,
    is_active
)
ON auth.app_users
TO auth_service;

COMMIT;

-- 7. VERIFY AUTHENTICATION ROLE

SELECT
    rolname,
    rolcanlogin
FROM pg_roles
WHERE rolname = 'auth_service';

-- 8. VERIFY TABLE STRUCTURE

SELECT
    column_name,
    data_type,
    is_nullable
FROM information_schema.columns
WHERE table_schema = 'auth'
  AND table_name = 'app_users'
ORDER BY ordinal_position;
