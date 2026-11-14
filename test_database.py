
from backend.database import execute_report

query = "SELECT COUNT(*) FROM public.film"

for role in ["manager", "employee", "analyst"]:
    try:
        result = execute_report(role, query)
        print(f"{role}: {result}")
    except Exception as error:
        print(f"{role}: ERROR - {error}")
