-- Mockbuster AI
-- Final manager reporting permissions.
-- Read-only access to approved columns and reporting views.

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
ON public.film TO manager;

GRANT SELECT (
    actor_id,
    first_name,
    last_name
)
ON public.actor TO manager;

GRANT SELECT (
    actor_id,
    film_id
)
ON public.film_actor TO manager;

GRANT SELECT (
    category_id,
    name
)
ON public.category TO manager;

GRANT SELECT (
    film_id,
    category_id
)
ON public.film_category TO manager;

GRANT SELECT ON public.most_rented_films TO manager;

GRANT SELECT ON
    public.analyst_monthly_rentals,
    public.employee_film_availability,
    public.rental_by_category,
    reporting.manager_customers,
    reporting.store_revenue
TO manager;
