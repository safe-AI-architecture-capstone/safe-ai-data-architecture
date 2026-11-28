BEGIN;

-- ==========================================
-- 1. Aggregated financial reporting
-- ==========================================

CREATE SCHEMA IF NOT EXISTS reporting;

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

REVOKE ALL ON reporting.store_revenue
FROM PUBLIC, reporting_agent, manager, employee, analyst;

GRANT SELECT ON reporting.store_revenue TO manager;


-- ==========================================
-- 2. Remove unnecessary Manager access
-- ==========================================

REVOKE SELECT ON
    public.film_embedding,
    public.packages_apt_postgresql_org,
    public.packages_yum_postgresql_org,
    public.staff,
    public.staff_list,
    public.city,
    public.country,
    public.language,
    public.store,
    public.actor_info,
    public.film_list,
    public.nicer_but_slower_film_list,
    public.sales_by_film_category,
    public.sales_by_store,
    public.payment,
    public.rental,
    public.inventory
FROM manager;


-- ==========================================
-- 3. Restrict payment partitions
-- ==========================================

DO $$
DECLARE
    partition_record RECORD;
BEGIN
    FOR partition_record IN
        SELECT relid
        FROM pg_partition_tree('public.payment')
        WHERE relid <> 'public.payment'::regclass
    LOOP
        EXECUTE format(
            'REVOKE SELECT ON %s FROM manager',
            partition_record.relid
        );
    END LOOP;
END $$;


-- ==========================================
-- 4. Remove redundant customer access
-- ==========================================

REVOKE SELECT (
    customer_id,
    first_name,
    last_name
)
ON public.customer FROM employee;

REVOKE SELECT (
    activebool,
    customer_id,
    email,
    first_name,
    last_name,
    store_id
)
ON public.customer FROM manager;


-- ==========================================
-- 5. Column-level data minimization
-- ==========================================

REVOKE SELECT ON
    public.film,
    public.actor,
    public.film_actor,
    public.category,
    public.film_category
FROM manager, employee, analyst;

GRANT SELECT (
    film_id,
    title,
    description,
    release_year,
    rental_duration,
    rental_rate,
    length,
    replacement_cost,
    rating,
    special_features,
    fulltext
)
ON public.film
TO manager, employee, analyst;

GRANT SELECT (
    actor_id,
    first_name,
    last_name
)
ON public.actor
TO manager, employee, analyst;

GRANT SELECT (
    actor_id,
    film_id
)
ON public.film_actor
TO manager, employee, analyst;

GRANT SELECT (
    category_id,
    name
)
ON public.category
TO manager, employee, analyst;

GRANT SELECT (
    film_id,
    category_id
)
ON public.film_category
TO manager, employee, analyst;


-- ==========================================
-- 6. Remove redundant inventory access
-- ==========================================

REVOKE SELECT ON public.inventory
FROM employee;


-- ==========================================
-- 7. Retain approved category revenue view
-- ==========================================

GRANT SELECT ON public.rental_by_category
TO manager;

COMMIT;