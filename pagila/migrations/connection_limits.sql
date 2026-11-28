-- Mockbuster AI
-- Database Connection Restrictions
-- Requirement 4: Rate Limiting and Operational Controls
--
-- Restricts application database connections to reduce
-- resource exhaustion and excessive concurrent activity.

BEGIN;

-- Align database reporting connections with the
-- application's global reporting concurrency limit.
ALTER ROLE reporting_agent CONNECTION LIMIT 5;

-- Restrict concurrent authentication connections.
ALTER ROLE auth_service CONNECTION LIMIT 5;

COMMIT;