
-- Customer Data Masking Migration
-- Mockbuster AI
--
-- Run after the Pagila database and business roles
-- have been created.

BEGIN;

-- 1. Create reporting schema

CREATE SCHEMA IF NOT EXISTS reporting;


-- 2. Create masked customer view for Employee and Analyst

CREATE OR REPLACE VIEW reporting.masked_customers AS
SELECT
    c.customer_id,
    c.first_name,
    c.last_name,
    CASE
        WHEN c.email IS NULL THEN NULL
        ELSE LEFT(c.email, 1) || '***@' ||
             SPLIT_PART(c.email, '@', 2)
    END AS masked_email,
    CASE
        WHEN a.phone IS NULL THEN NULL
        WHEN LENGTH(a.phone) <= 4 THEN '******'
        ELSE '******' || RIGHT(a.phone, 4)
    END AS masked_phone,
    c.store_id,
    c.activebool
FROM public.customer c
JOIN public.address a
    ON c.address_id = a.address_id;


-- 3. Create Manager customer view

CREATE OR REPLACE VIEW reporting.manager_customers AS
SELECT
    c.customer_id,
    c.first_name,
    c.last_name,
    c.email,
    CASE
        WHEN a.phone IS NULL THEN NULL
        WHEN LENGTH(a.phone) <= 4 THEN '******'
        ELSE '******' || RIGHT(a.phone, 4)
    END AS masked_phone,
    c.store_id,
    c.activebool
FROM public.customer c
JOIN public.address a
    ON c.address_id = a.address_id;


-- 4. Grant access to reporting schema

GRANT USAGE ON SCHEMA reporting
TO manager, employee, analyst;


-- 5. Reset customer view permissions

REVOKE ALL ON reporting.masked_customers
FROM PUBLIC, reporting_agent, manager, employee, analyst;

REVOKE ALL ON reporting.manager_customers
FROM PUBLIC, reporting_agent, manager, employee, analyst;


-- 6. Assign role-specific view permissions

GRANT SELECT ON reporting.masked_customers
TO employee, analyst;

GRANT SELECT ON reporting.manager_customers
TO manager;


-- 7. Restrict Manager access to raw customer data

REVOKE SELECT ON public.customer FROM manager;

REVOKE SELECT ON public.address FROM manager;

GRANT SELECT (
    customer_id,
    first_name,
    last_name,
    email,
    store_id,
    activebool
)
ON public.customer TO manager;


-- 8. Prevent access through the original customer list

REVOKE SELECT ON public.customer_list FROM manager;


COMMIT;
