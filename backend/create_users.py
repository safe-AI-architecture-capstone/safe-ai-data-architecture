
import getpass
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv
from password_utils import hash_password

load_dotenv(Path(__file__).with_name(".env"))

USERS = {
    "manager_demo": "manager",
    "employee_demo": "employee",
    "analyst_demo": "analyst",
}


def main():
    print("Mockbuster AI — Account Setup")

    # Administrative connection is used only for setup.
    admin_user = input("PostgreSQL admin username [postgres]: ").strip() or "postgres"
    admin_password = getpass.getpass("PostgreSQL admin password: ")

    with psycopg.connect(
        host=os.getenv("DB_HOST", "127.0.0.1"),
        port=os.getenv("DB_PORT", "5433"),
        dbname=os.getenv("DB_NAME", "pagila"),
        user=admin_user,
        password=admin_password,
    ) as conn:
        with conn.cursor() as cur:
            for username, role in USERS.items():
                print(f"\nCreating {username} ({role})")

                password = getpass.getpass("New account password: ")
                confirmation = getpass.getpass("Confirm password: ")

                if not password or password != confirmation:
                    print("Password missing or mismatch. Skipping.")
                    continue

                password_hash = hash_password(password)

                cur.execute(
                    """
                    INSERT INTO auth.app_users
                        (username, password_hash, app_role)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (username) DO NOTHING
                    RETURNING user_id
                    """,
                    (username, password_hash, role),
                )

                result = cur.fetchone()

                if result:
                    print(f"Created {username}")
                else:
                    print(f"{username} already exists. No changes made.")

    print("\nAccount setup complete.")


if __name__ == "__main__":
    main()
