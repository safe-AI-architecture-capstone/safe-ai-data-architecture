
import os
from pathlib import Path

import psycopg
from dotenv import load_dotenv

from backend.password_utils import verify_password

load_dotenv(Path(__file__).with_name(".env"))


def authenticate_user(username: str, password: str):
    """
    Authenticate an application user using auth.app_users.
    Returns user information or None.
    """

    with psycopg.connect(
        host=os.environ["DB_HOST"],
        port=os.environ["DB_PORT"],
        dbname=os.environ["DB_NAME"],
        user=os.environ["AUTH_DB_USER"],
        password=os.environ["AUTH_DB_PASSWORD"],
        connect_timeout=5,
    ) as conn:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT user_id, username, password_hash,
                       app_role, is_active
                FROM auth.app_users
                WHERE username = %s
                """,
                (username,),
            )

            row = cur.fetchone()

    if row is None:
        return None

    user_id, stored_username, password_hash, role, is_active = row

    if not is_active:
        return None

    if role not in {"manager", "employee", "analyst"}:
        return None

    if not verify_password(password, password_hash):
        return None

    return {
        "user_id": user_id,
        "username": stored_username,
        "role": role,
    }
