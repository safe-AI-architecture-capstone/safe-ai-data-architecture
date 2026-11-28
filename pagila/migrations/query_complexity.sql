-- Mockbuster AI
-- Requirement 4: Rate Limiting and Operational Controls
-- Query Complexity and PostgreSQL Resource Restrictions

BEGIN;

-- Restrict working memory per query operation.
ALTER ROLE reporting_agent IN DATABASE pagila
    SET work_mem = '4MB';

-- Restrict temporary disk consumption per process.
ALTER ROLE reporting_agent IN DATABASE pagila
    SET temp_file_limit = '64MB';

-- Disable parallel query workers.
ALTER ROLE reporting_agent IN DATABASE pagila
    SET max_parallel_workers_per_gather = 0;

-- Restrict statement execution duration.
ALTER ROLE reporting_agent IN DATABASE pagila
    SET statement_timeout = '5s';

-- Restrict database lock waiting duration.
ALTER ROLE reporting_agent IN DATABASE pagila
    SET lock_timeout = '2s';

-- Terminate excessively idle transactions.
ALTER ROLE reporting_agent IN DATABASE pagila
    SET idle_in_transaction_session_timeout = '10s';

COMMIT;