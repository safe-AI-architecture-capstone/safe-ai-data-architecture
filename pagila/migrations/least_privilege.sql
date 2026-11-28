-- Requirement 3: Least Privilege
-- Mockbuster AI Security Architecture
--
-- Restricts unnecessary schema, database,
-- and privileged function permissions.

BEGIN;

-- Prevent unauthorized object creation
-- within the public schema.

REVOKE CREATE ON SCHEMA public FROM PUBLIC;

REVOKE CREATE ON SCHEMA public
FROM reporting_agent, manager, employee,
     analyst, auth_service;


-- Prevent unnecessary temporary table creation.

REVOKE TEMPORARY ON DATABASE pagila FROM PUBLIC;

REVOKE TEMPORARY ON DATABASE pagila
FROM reporting_agent, manager, employee,
     analyst, auth_service;


-- Prevent execution of a privileged function
-- that could bypass customer data masking.

REVOKE EXECUTE ON FUNCTION
public.rewards_report(integer, numeric)
FROM PUBLIC;

REVOKE EXECUTE ON FUNCTION
public.rewards_report(integer, numeric)
FROM reporting_agent, manager, employee,
     analyst, auth_service;

COMMIT;