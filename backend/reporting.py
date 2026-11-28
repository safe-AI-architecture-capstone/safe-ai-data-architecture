
from decimal import Decimal, InvalidOperation

from backend.database import execute_report


# Preserve the original five reports.
REPORT_QUERIES = {
    "film_count": """
        SELECT COUNT(*) FROM public.film
    """,
    "film_list": """
        SELECT film_id, title, release_year
        FROM public.film
        ORDER BY title
        LIMIT 10
    """,
    "store_revenue": """
        SELECT i.store_id,
               ROUND(SUM(p.amount), 2) AS total_revenue
        FROM public.payment p
        JOIN public.rental r ON p.rental_id = r.rental_id
        JOIN public.inventory i ON r.inventory_id = i.inventory_id
        GROUP BY i.store_id
        ORDER BY total_revenue DESC
    """,
    "film_availability": """
        SELECT title, store_id, total_copies, available_copies
        FROM public.employee_film_availability
        ORDER BY title, store_id
        LIMIT 20
    """,
}

ALL_ROLES = {"manager", "employee", "analyst"}

REPORT_PERMISSIONS = {
    "film_count": ALL_ROLES,
    "film_list": ALL_ROLES,
    "store_revenue": {"manager"},
    "film_availability": {"manager", "employee"},
    "monthly_rentals": {"manager", "analyst"},
    "film_search": ALL_ROLES,
    "film_details": ALL_ROLES,
    "film_count_filtered": ALL_ROLES,
    "actor_search": ALL_ROLES,
    "actor_films": ALL_ROLES,
    "film_actors": ALL_ROLES,
    "category_list": ALL_ROLES,
    "category_films": ALL_ROLES,
    "category_film_count": ALL_ROLES,
    "film_categories": ALL_ROLES,
    "most_rented_films": ALL_ROLES,
    "customer_search": ALL_ROLES,
}

FILM_SORT_OPTIONS = {
    "title": "title ASC, film_id ASC",
    "year_newest": "release_year DESC, film_id ASC",
    "year_oldest": "release_year ASC, film_id ASC",
    "length_longest": "length DESC, film_id ASC",
    "length_shortest": "length ASC, film_id ASC",
    "rate_highest": "rental_rate DESC, film_id ASC",
    "rate_lowest": "rental_rate ASC, film_id ASC",
}

ALLOWED_RATINGS = {"G", "PG", "PG-13", "R", "NC-17"}

FILTER_FIELDS = {
    "title", "keywords", "rating", "release_year",
    "min_length", "max_length", "min_rate", "max_rate",
    "length_gt", "length_lt", "category",
}

SEARCH_FIELDS = FILTER_FIELDS | {
    "sort_by",
    "limit",
    "offset",
}

FILM_COLUMNS = """
    film_id, title, description, release_year,
    rental_duration, rental_rate, length,
    replacement_cost, rating, special_features
"""


def check_permission(role, capability):
    if capability not in REPORT_PERMISSIONS:
        raise ValueError("Unknown reporting capability")

    if role not in REPORT_PERMISSIONS[capability]:
        raise PermissionError("Report not authorized for this role")


def run_report(role: str, report_name: str):
    if report_name not in REPORT_QUERIES:
        raise ValueError("Unknown report")

    check_permission(role, report_name)
    return execute_report(role, REPORT_QUERIES[report_name])


def validate_text(value, field):
    if not isinstance(value, str):
        raise ValueError(f"Invalid {field}")

    value = value.strip()

    if not 1 <= len(value) <= 100:
        raise ValueError(f"Invalid {field}")

    return value


def validate_decimal(value, field):
    if isinstance(value, bool) or not isinstance(
        value, (int, float, str)
    ):
        raise ValueError(f"Invalid {field}")

    try:
        amount = Decimal(str(value))
    except InvalidOperation:
        raise ValueError(f"Invalid {field}") from None

    if not amount.is_finite() or not 0 <= amount <= 9999:
        raise ValueError(f"Invalid {field}")

    return amount

def run_most_rented_films(role: str, parameters: dict):
    check_permission(role, "most_rented_films")

    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be an object")

    if set(parameters) - {"category", "limit"}:
        raise ValueError("Unsupported rental ranking parameter")

    limit = parameters.get("limit", 10)

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    category = parameters.get("category")

    params = []

    if category is not None:
        category = validate_text(category, "category")

        query = """
            SELECT film_id, title, category, rental_count
            FROM public.most_rented_films
            WHERE LOWER(category) = LOWER(%s)
        """
        params.append(category)

    else:
        query = """
            SELECT
                film_id,
                title,
                MAX(rental_count) AS rental_count
            FROM public.most_rented_films
            GROUP BY film_id, title
        """

    query += """
        ORDER BY rental_count DESC, title ASC, film_id ASC
        LIMIT %s
        """
    params.append(limit)

    rows = execute_report(role, query, tuple(params))

    return {
        "category": category,
        "rows": rows,
        "returned_count": len(rows),
        "limit": limit,
    }

def build_film_filters(filters):
    """
    Construct only approved SQL conditions.
    Return (where_clause, parameters).
    """
    if not isinstance(filters, dict):
        raise ValueError("Filters must be an object")

    unknown = set(filters) - FILTER_FIELDS
    if unknown:
        raise ValueError("Unsupported film filter")

    conditions = []
    params = []

    if "title" in filters:
        title = validate_text(filters["title"], "title")
        title = (
            title.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
        )
        conditions.append("title ILIKE %s")
        params.append(f"%{title}%")

    if "keywords" in filters:
        keywords = validate_text(
            filters["keywords"], "keywords"
        )
        conditions.append(
            "fulltext @@ plainto_tsquery('english', %s)"
        )
        params.append(keywords)

    if "rating" in filters:
        rating = filters["rating"]
        if rating not in ALLOWED_RATINGS:
            raise ValueError("Unsupported film rating")

        conditions.append("rating::text = %s")
        params.append(rating)

    
    if "category" in filters:
        category = validate_text(
            filters["category"],
            "category"
        )

        conditions.append("""
            EXISTS (
                SELECT 1
                FROM public.film_category fc
                JOIN public.category c
                    ON c.category_id = fc.category_id
                WHERE fc.film_id = public.film.film_id
                    AND LOWER(c.name) = LOWER(%s)
            )
        """)

        params.append(category)


    numeric_fields = {
        "release_year": ("release_year", "=", 1888, 2100),
        "min_length": ("length", ">=", 0, 1000),
        "max_length": ("length", "<=", 0, 1000),
        "length_gt": ("length", ">", 0, 1000),
        "length_lt": ("length", "<", 0, 1000),
    }

    for field, (column, operator, low, high) in numeric_fields.items():
        if field not in filters:
            continue

        value = filters[field]
        if type(value) is not int or not low <= value <= high:
            raise ValueError(f"Invalid {field}")

        conditions.append(f"{column} {operator} %s")
        params.append(value)

    for field, operator in (
        ("min_rate", ">="),
        ("max_rate", "<="),
    ):
        if field in filters:
            amount = validate_decimal(filters[field], field)
            conditions.append(f"rental_rate {operator} %s")
            params.append(amount)

    for lower, upper in (
        ("min_length", "max_length"),
        ("min_rate", "max_rate"),
    ):
        if lower in filters and upper in filters:
            low = Decimal(str(filters[lower]))
            high = Decimal(str(filters[upper]))
            if low > high:
                raise ValueError("Minimum cannot exceed maximum")

    if "length_gt" in filters and "max_length" in filters:
        if filters["length_gt"] >= filters["max_length"]:
            raise ValueError("Conflicting length filters")

    if "length_lt" in filters and "min_length" in filters:
        if filters["length_lt"] <= filters["min_length"]:
            raise ValueError("Conflicting length filters")

    if "length_gt" in filters and "length_lt" in filters:
        if filters["length_gt"] >= filters["length_lt"] - 1:
            raise ValueError("Conflicting length filters")

    where_clause = (
        " WHERE " + " AND ".join(conditions)
        if conditions else ""
    )

    return where_clause, tuple(params)



def run_film_search(role: str, filters: dict):
    check_permission(role, "film_search")

    if not isinstance(filters, dict):
        raise ValueError("Filters must be an object")

    if set(filters) - SEARCH_FIELDS:
        raise ValueError("Unsupported search parameter")

    # Validate sorting
    sort_by = filters.get("sort_by", "title")

    if (
        not isinstance(sort_by, str)
        or sort_by not in FILM_SORT_OPTIONS
    ):
        raise ValueError("Unsupported sort option")

    # Maximum records returned per request
    limit = filters.get("limit", 20)

    if (
        type(limit) is not int
        or not 1 <= limit <= 100
    ):
        raise ValueError(
            "Limit must be between 1 and 100"
        )

    # Pagination offset
    offset = filters.get("offset", 0)

    if (
        type(offset) is not int
        or not 0 <= offset <= 10000
    ):
        raise ValueError(
            "Offset must be between 0 and 10000"
        )

    # Extract approved film filters
    search_filters = {
        key: value
        for key, value in filters.items()
        if key in FILTER_FIELDS
    }

    where_clause, params = build_film_filters(
        search_filters
    )

    # Count all matching records
    count_query = f"""
        SELECT COUNT(*)
        FROM public.film
        {where_clause}
    """

    total = execute_report(
        role,
        count_query,
        params
    )[0][0]

    # Retrieve only the requested page
    query = f"""
        SELECT {FILM_COLUMNS}
        FROM public.film
        {where_clause}
        ORDER BY {FILM_SORT_OPTIONS[sort_by]}
        LIMIT %s
        OFFSET %s
    """

    rows = execute_report(
        role,
        query,
        params + (limit, offset)
    )

    # Calculate pagination metadata
    returned_count = len(rows)
    showing_from = offset + 1 if returned_count > 0 else 0
    showing_to = offset + returned_count

    has_next = (
        offset + returned_count < total
    )

    has_previous = offset > 0

    return {
        "total_matches": total,
        "returned_count": returned_count,
        "limit": limit,
        "offset": offset,
        "has_next": has_next,
        "has_previous": has_previous,
        "showing_from": showing_from,
        "showing_to": showing_to,
        "truncated": (
            offset + returned_count < total
        ),
        "rows": rows,
    }



def run_film_count_filtered(role: str, filters: dict):
    check_permission(role, "film_count_filtered")

    where_clause, params = build_film_filters(filters)

    query = f"""
        SELECT COUNT(*)
        FROM public.film
        {where_clause}
    """

    count = execute_report(role, query, params)[0][0]

    return {
        "total_matches": count,
        "filters": filters,
    }


def run_film_details(role: str, parameters: dict):
    check_permission(role, "film_details")

    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be an object")

    if set(parameters) - {"film_id", "title"}:
        raise ValueError("Unsupported film details parameter")

    if len(parameters) != 1:
        raise ValueError("Provide exactly one film identifier")

    if "film_id" in parameters:
        film_id = parameters["film_id"]
        if type(film_id) is not int or film_id <= 0:
            raise ValueError("Invalid film ID")

        condition = "film_id = %s"
        value = film_id

    else:
        title = validate_text(parameters["title"], "title")
        condition = "LOWER(title) = LOWER(%s)"
        value = title

    query = f"""
        SELECT {FILM_COLUMNS}
        FROM public.film
        WHERE {condition}
        ORDER BY film_id
        LIMIT 2
    """

    rows = execute_report(role, query, (value,))

    return {
        "found": bool(rows),
        "rows": rows,
    }


def run_actor_search(role: str, parameters: dict):
    check_permission(role, "actor_search")

    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be an object")

    if set(parameters) != {"name"}:
        raise ValueError("Provide an actor name")

    name = validate_text(parameters["name"], "actor name")

    query = """
        SELECT actor_id, first_name, last_name
        FROM public.actor
        WHERE first_name ILIKE %s
           OR last_name ILIKE %s
           OR CONCAT(first_name, ' ', last_name) ILIKE %s
        ORDER BY last_name, first_name, actor_id
        LIMIT 20
    """

    pattern = f"%{name}%"
    rows = execute_report(role, query, (pattern, pattern, pattern))

    return {
        "rows": rows,
        "returned_count": len(rows),
    }



def run_actor_films(role: str, parameters: dict):
    check_permission(role, "actor_films")

    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be an object")

    if len(parameters) != 1 or not set(parameters) <= {
        "actor_id", "name"
    }:
        raise ValueError("Provide an actor ID or full name")

    if "actor_id" in parameters:
        actor_id = parameters["actor_id"]

        if type(actor_id) is not int or actor_id <= 0:
            raise ValueError("Invalid actor ID")

    else:
        name = validate_text(parameters["name"], "actor name")

        lookup_query = """
            SELECT actor_id, first_name, last_name
            FROM public.actor
            WHERE LOWER(first_name || ' ' || last_name)
                  = LOWER(%s)
            ORDER BY actor_id
            LIMIT 21
        """

        matches = execute_report(role, lookup_query, (name,))

        if not matches:
            return {
                "rows": [],
                "returned_count": 0,
                "message": "No actor matches that full name."
            }

        if len(matches) > 1:
            return {
                "rows": [],
                "returned_count": 0,
                "message": "Multiple actors match that name.",
                "matching_actors": matches
            }

        actor_id = matches[0][0]

    query = """
        SELECT f.film_id, f.title, f.release_year
        FROM public.film f
        JOIN public.film_actor fa
            ON f.film_id = fa.film_id
        WHERE fa.actor_id = %s
        ORDER BY f.title, f.film_id
        LIMIT 100
    """

    rows = execute_report(role, query, (actor_id,))

    return {
        "actor_id": actor_id,
        "rows": rows,
        "returned_count": len(rows),
    }




def run_film_actors(role: str, parameters: dict):
    check_permission(role, "film_actors")

    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be an object")

    if len(parameters) != 1 or not set(parameters) <= {
        "film_id", "title"
    }:
        raise ValueError("Provide a film ID or title")

    if "film_id" in parameters:
        film_id = parameters["film_id"]

        if type(film_id) is not int or film_id <= 0:
            raise ValueError("Invalid film ID")

    else:
        title = validate_text(parameters["title"], "film title")

        lookup_query = """
            SELECT film_id, title
            FROM public.film
            WHERE LOWER(title) = LOWER(%s)
            ORDER BY film_id
            LIMIT 21
        """

        matches = execute_report(role, lookup_query, (title,))

        if not matches:
            return {
                "rows": [],
                "returned_count": 0,
                "message": "No film matches that title."
            }

        if len(matches) > 1:
            return {
                "rows": [],
                "returned_count": 0,
                "message": "Multiple films match that title.",
                "matching_films": matches
            }

        film_id = matches[0][0]

    query = """
        SELECT a.actor_id, a.first_name, a.last_name
        FROM public.actor a
        JOIN public.film_actor fa
            ON a.actor_id = fa.actor_id
        WHERE fa.film_id = %s
        ORDER BY a.last_name, a.first_name, a.actor_id
        LIMIT 100
    """

    rows = execute_report(role, query, (film_id,))

    return {
        "film_id": film_id,
        "rows": rows,
        "returned_count": len(rows),
    }


# --------------------------------------------------
# Category Reporting
# --------------------------------------------------

def run_category_list(role: str, parameters: dict):
    check_permission(role, "category_list")

    if not isinstance(parameters, dict) or parameters:
        raise ValueError("Category list accepts no parameters")

    query = """
        SELECT category_id, name
        FROM public.category
        ORDER BY name, category_id
        LIMIT 100
    """

    rows = execute_report(role, query)

    return {
        "rows": rows,
        "returned_count": len(rows),
    }


def resolve_category(role: str, parameters: dict):
    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be an object")

    if len(parameters) != 1 or not set(parameters) <= {
        "category_id", "name"
    }:
        raise ValueError("Provide a category ID or name")

    if "category_id" in parameters:
        category_id = parameters["category_id"]

        if type(category_id) is not int or category_id <= 0:
            raise ValueError("Invalid category ID")

        query = """
            SELECT category_id, name
            FROM public.category
            WHERE category_id = %s
        """
        matches = execute_report(role, query, (category_id,))

    else:
        name = validate_text(parameters["name"], "category name")

        query = """
            SELECT category_id, name
            FROM public.category
            WHERE LOWER(name) = LOWER(%s)
            ORDER BY category_id
            LIMIT 21
        """
        matches = execute_report(role, query, (name,))

    if not matches:
        return None, None, "No matching category was found."

    if len(matches) > 1:
        return None, matches, "Multiple categories match that name."

    return matches[0], None, None



def run_category_films(role: str, parameters: dict):
    check_permission(role, "category_films")

    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be an object")

    if set(parameters) - {"name", "category_id", "limit", "offset"}:
        raise ValueError("Unsupported category search parameter")

    limit = parameters.get("limit", 20)
    offset = parameters.get("offset", 0)

    if type(limit) is not int or not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100")

    if type(offset) is not int or not 0 <= offset <= 10000:
        raise ValueError("Offset must be between 0 and 10000")

    category_parameters = {
        key: value
        for key, value in parameters.items()
        if key in {"name", "category_id"}
    }

    category, matches, message = resolve_category(
        role, category_parameters
    )

    if message:
        return {
            "rows": [],
            "returned_count": 0,
            "total_matches": 0,
            "message": message,
            "matching_categories": matches or [],
        }

    category_id, category_name = category

    count_query = """
        SELECT COUNT(*)
        FROM public.film_category
        WHERE category_id = %s
    """

    total = execute_report(
        role, count_query, (category_id,)
    )[0][0]

    query = """
        SELECT f.film_id, f.title, f.release_year
        FROM public.film f
        JOIN public.film_category fc
            ON f.film_id = fc.film_id
        WHERE fc.category_id = %s
        ORDER BY f.title, f.film_id
        LIMIT %s
        OFFSET %s
    """

    rows = execute_report(
        role, query, (category_id, limit, offset)
    )

    returned_count = len(rows)

    return {
        "category_id": category_id,
        "category_name": category_name,
        "rows": rows,
        "total_matches": total,
        "returned_count": returned_count,
        "limit": limit,
        "offset": offset,
        "showing_from": offset + 1 if rows else 0,
        "showing_to": offset + returned_count,
        "has_next": offset + returned_count < total,
        "has_previous": offset > 0,
        "truncated": offset + returned_count < total,
    }



def run_category_film_count(role: str, parameters: dict):
    check_permission(role, "category_film_count")

    category, matches, message = resolve_category(
        role, parameters
    )

    if message:
        return {
            "message": message,
            "matching_categories": matches or [],
        }

    category_id, category_name = category

    query = """
        SELECT COUNT(*)
        FROM public.film_category
        WHERE category_id = %s
    """

    count = execute_report(role, query, (category_id,))[0][0]

    return {
        "category_id": category_id,
        "category_name": category_name,
        "total_matches": count,
    }


def run_film_categories(role: str, parameters: dict):
    check_permission(role, "film_categories")

    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be an object")

    if len(parameters) != 1 or not set(parameters) <= {
        "film_id", "title"
    }:
        raise ValueError("Provide a film ID or title")

    if "film_id" in parameters:
        film_id = parameters["film_id"]

        if type(film_id) is not int or film_id <= 0:
            raise ValueError("Invalid film ID")

        lookup_query = """
            SELECT film_id, title
            FROM public.film
            WHERE film_id = %s
        """
        matches = execute_report(
            role, lookup_query, (film_id,)
        )

    else:
        title = validate_text(parameters["title"], "film title")

        lookup_query = """
            SELECT film_id, title
            FROM public.film
            WHERE LOWER(title) = LOWER(%s)
            ORDER BY film_id
            LIMIT 21
        """
        matches = execute_report(
            role, lookup_query, (title,)
        )

    if not matches:
        return {
            "rows": [],
            "returned_count": 0,
            "message": "No matching film was found.",
        }

    if len(matches) > 1:
        return {
            "rows": [],
            "returned_count": 0,
            "message": "Multiple films match that title.",
            "matching_films": matches,
        }

    film_id, film_title = matches[0]

    query = """
        SELECT c.category_id, c.name
        FROM public.category c
        JOIN public.film_category fc
            ON c.category_id = fc.category_id
        WHERE fc.film_id = %s
        ORDER BY c.name, c.category_id
        LIMIT 100
    """

    rows = execute_report(role, query, (film_id,))

    return {
        "film_id": film_id,
        "film_title": film_title,
        "rows": rows,
        "returned_count": len(rows),
    }

# --------------------------------------------------
# Customer Reporting
# --------------------------------------------------

def run_customer_search(role: str, parameters: dict):
    check_permission(role, "customer_search")

    if not isinstance(parameters, dict):
        raise ValueError("Parameters must be an object")

    if set(parameters) != {"customer_id"}:
        raise ValueError("Provide a customer ID")

    customer_id = parameters["customer_id"]

    if type(customer_id) is not int or customer_id <= 0:
        raise ValueError("Invalid customer ID")

    if role == "manager":
        query = """
            SELECT
                customer_id,
                first_name,
                last_name,
                email,
                masked_phone,
                store_id,
                activebool
            FROM reporting.manager_customers
            WHERE customer_id = %s
        """

    else:
        query = """
            SELECT
                customer_id,
                first_name,
                last_name,
                masked_email,
                masked_phone,
                store_id,
                activebool
            FROM reporting.masked_customers
            WHERE customer_id = %s
        """

    rows = execute_report(
        role, query, (customer_id,)
    )

    return {
        "rows": rows,
        "returned_count": len(rows),
    }
