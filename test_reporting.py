
from backend.reporting import run_report

for role in ["manager", "employee", "analyst"]:
    print(f"\nRole: {role}")

    for report in ["film_count", "film_list"]:
        try:
            result = run_report(role, report)
            print(f"{report}: {result}")
        except Exception as error:
            print(f"{report}: ERROR - {error}")
