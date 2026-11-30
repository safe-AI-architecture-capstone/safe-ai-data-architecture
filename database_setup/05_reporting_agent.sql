-- Mockbuster AI
-- Reporting service role and operational restrictions.

GRANT CONNECT ON DATABASE pagila TO reporting_agent;

-- Explicit role switching without inherited permissions.

GRANT manager TO reporting_agent
    WITH ADMIN FALSE, INHERIT FALSE, SET TRUE;

GRANT employee TO reporting_agent
    WITH ADMIN FALSE, INHERIT FALSE, SET TRUE;

GRANT analyst TO reporting_agent
    WITH ADMIN FALSE, INHERIT FALSE, SET TRUE;

ALTER ROLE reporting_agent CONNECTION LIMIT 5;

-- Query complexity and resource restrictions.

ALTER ROLE reporting_agent IN DATABASE pagila
    SET work_mem = '4MB';

ALTER ROLE reporting_agent IN DATABASE pagila
    SET temp_file_limit = '64MB';

ALTER ROLE reporting_agent IN DATABASE pagila
    SET max_parallel_workers_per_gather = 0;

ALTER ROLE reporting_agent IN DATABASE pagila
    SET statement_timeout = '5s';

ALTER ROLE reporting_agent IN DATABASE pagila
    SET lock_timeout = '2s';

ALTER ROLE reporting_agent IN DATABASE pagila
    SET idle_in_transaction_session_timeout = '10s';

-- Password is assigned separately during deployment.
-- No credentials are stored in this script.
