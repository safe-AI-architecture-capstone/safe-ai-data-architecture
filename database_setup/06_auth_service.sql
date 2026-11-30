-- Mockbuster AI
-- Authentication schema and restricted service role.
-- Based on the original mockbuster_auth.sql implementation.

CREATE SCHEMA IF NOT EXISTS auth AUTHORIZATION postgres;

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

REVOKE ALL ON SCHEMA auth FROM PUBLIC;

REVOKE ALL ON auth.app_users FROM PUBLIC;

GRANT CONNECT ON DATABASE pagila TO auth_service;

GRANT USAGE ON SCHEMA auth TO auth_service;

GRANT SELECT (
    user_id,
    username,
    password_hash,
    app_role,
    is_active
)
ON auth.app_users TO auth_service;

ALTER ROLE auth_service CONNECTION LIMIT 5;

-- Password is assigned separately during deployment.
-- Application accounts are created using backend/create_users.py.
