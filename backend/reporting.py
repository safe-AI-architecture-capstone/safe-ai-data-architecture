
from backend.database import execute_report

# Only queries defined here can be executed
REPORT_QUERIES = {
    "film_count": """
        SELECT COUNT(*)
        FROM public.film
    """,
    "film_list": """
        SELECT film_id, title, release_year
        FROM public.film
        ORDER BY title
        LIMIT 10
    """,
}

# Roles authorized to run each report
REPORT_PERMISSIONS = {
    "film_count": {"manager", "employee", "analyst"},
    "film_list": {"manager", "employee", "analyst"},
}


def run_report(role: str, report_name: str):
    if report_name not in REPORT_QUERIES:
        raise ValueError("Unknown report")

    if role not in REPORT_PERMISSIONS[report_name]:
        raise PermissionError("Report not authorized for this role")

    return execute_report(role, REPORT_QUERIES[report_name])
