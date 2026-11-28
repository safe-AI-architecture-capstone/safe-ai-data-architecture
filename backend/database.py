
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

# Load credentials from backend/.env
load_dotenv(Path(__file__).with_name(".env"), override=True)

ALLOWED_ROLES = {"manager", "employee", "analyst"}
MAX_RESULT_ROWS = 100


def execute_report(role: str, query: str, params=None):
    """
    Execute a predefined reporting query under
    the authenticated user's PostgreSQL role.
    """

    if role not in ALLOWED_ROLES:
        raise ValueError("Unauthorized database role")

    # The query must be selected by trusted backend code,
    # never passed directly from the chatbot or user.
    with psycopg.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        connect_timeout=5,
    ) as conn:

        with conn.transaction():
            with conn.cursor() as cur:
                cur.execute("SET TRANSACTION READ ONLY")
                cur.execute(f"SET LOCAL ROLE {role}")
                cur.execute("SET LOCAL statement_timeout = '5000ms'")
                cur.execute(query, params)

                rows = cur.fetchmany(MAX_RESULT_ROWS + 1)

                if len(rows) > MAX_RESULT_ROWS:
                    raise ValueError(
                        "Query exceeded the maximum permitted result size"
                    )

                return rows
