-- Mockbuster AI
-- Final employee reporting permissions.
-- Restricted reporting and masked customer information.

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
ON public.film TO employee;

GRANT SELECT (
    actor_id,
    first_name,
    last_name
)
ON public.actor TO employee;

GRANT SELECT (
    actor_id,
    film_id
)
ON public.film_actor TO employee;

GRANT SELECT (
    category_id,
    name
)
ON public.category TO employee;

GRANT SELECT (
    film_id,
    category_id
)
ON public.film_category TO employee;

GRANT SELECT ON public.most_rented_films TO employee;

GRANT SELECT ON
    public.employee_film_availability,
    reporting.masked_customers
TO employee;
