-- Mockbuster AI
-- Final analyst reporting permissions.
-- Rental analytics and masked customer information.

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
ON public.film TO analyst;

GRANT SELECT (
    actor_id,
    first_name,
    last_name
)
ON public.actor TO analyst;

GRANT SELECT (
    actor_id,
    film_id
)
ON public.film_actor TO analyst;

GRANT SELECT (
    category_id,
    name
)
ON public.category TO analyst;

GRANT SELECT (
    film_id,
    category_id
)
ON public.film_category TO analyst;

GRANT SELECT ON public.most_rented_films TO analyst;

GRANT SELECT ON
    public.analyst_monthly_rentals,
    reporting.masked_customers
TO analyst;
