-- Mockbuster AI
-- Approved reporting objects based on the Pagila sample database.
-- Pagila upstream: https://github.com/devrimgunduz/pagila
-- Definitions reproduced from the verified working database.

-- Monthly rental trends.

CREATE OR REPLACE VIEW public.analyst_monthly_rentals AS
SELECT
    date_trunc('month', rental_date) AS month,
    COUNT(*) AS rental_count
FROM public.rental
GROUP BY date_trunc('month', rental_date);

-- Film availability by store.

CREATE OR REPLACE VIEW public.employee_film_availability AS
SELECT
    f.title,
    i.store_id,
    COUNT(*) AS total_copies,
    COUNT(*) FILTER (
        WHERE NOT EXISTS (
            SELECT 1
            FROM public.rental r
            WHERE r.inventory_id = i.inventory_id
              AND r.return_date IS NULL
        )
    ) AS available_copies
FROM public.inventory i
JOIN public.film f
    ON i.film_id = f.film_id
GROUP BY f.title, i.store_id;

-- Film popularity by category.

CREATE OR REPLACE VIEW public.most_rented_films AS
SELECT
    f.film_id,
    f.title,
    c.name AS category,
    COUNT(r.rental_id) AS rental_count
FROM public.film f
JOIN public.film_category fc
    ON fc.film_id = f.film_id
JOIN public.category c
    ON c.category_id = fc.category_id
JOIN public.inventory i
    ON i.film_id = f.film_id
JOIN public.rental r
    ON r.inventory_id = i.inventory_id
GROUP BY f.film_id, f.title, c.name;

-- Category revenue.
-- This materialized view is already included in upstream Pagila.
-- Preserve the existing object and refresh its stored results.

CREATE MATERIALIZED VIEW IF NOT EXISTS public.rental_by_category AS
SELECT
    c.name AS category,
    SUM(p.amount) AS total_sales
FROM public.payment p
JOIN public.rental r
    ON p.rental_id = r.rental_id
JOIN public.inventory i
    ON r.inventory_id = i.inventory_id
JOIN public.film f
    ON i.film_id = f.film_id
JOIN public.film_category fc
    ON f.film_id = fc.film_id
JOIN public.category c
    ON fc.category_id = c.category_id
GROUP BY c.name
ORDER BY SUM(p.amount) DESC;

REFRESH MATERIALIZED VIEW public.rental_by_category;

-- Manager customer reporting.
-- Full email, masked phone, no street address.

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

-- Employee and analyst customer reporting.
-- Masked email and phone, no street address.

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

-- Aggregated store revenue.

CREATE OR REPLACE VIEW reporting.store_revenue AS
SELECT
    i.store_id,
    ROUND(SUM(p.amount), 2) AS total_revenue
FROM public.payment p
JOIN public.rental r
    ON p.rental_id = r.rental_id
JOIN public.inventory i
    ON r.inventory_id = i.inventory_id
GROUP BY i.store_id;

-- Preserve administrator ownership.

ALTER VIEW public.analyst_monthly_rentals OWNER TO postgres;
ALTER VIEW public.employee_film_availability OWNER TO postgres;
ALTER VIEW public.most_rented_films OWNER TO postgres;
ALTER MATERIALIZED VIEW public.rental_by_category OWNER TO postgres;
ALTER VIEW reporting.manager_customers OWNER TO postgres;
ALTER VIEW reporting.masked_customers OWNER TO postgres;
ALTER VIEW reporting.store_revenue OWNER TO postgres;

REVOKE ALL ON ALL TABLES IN SCHEMA reporting FROM PUBLIC;

REVOKE ALL ON
    public.analyst_monthly_rentals,
    public.employee_film_availability,
    public.most_rented_films,
    public.rental_by_category
FROM PUBLIC;
