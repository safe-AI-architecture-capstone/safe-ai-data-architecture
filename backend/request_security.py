
import json
import re
import logging
from logging.handlers import RotatingFileHandler
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path

LOCK = threading.RLock()

# Single-process development storage.
REQUEST_HISTORY = defaultdict(deque)
REPORT_CONTEXT = {}
ACTIVE_REQUESTS = {}

MAX_REQUESTS = 20
WINDOW_SECONDS = 60
CONTEXT_TTL_SECONDS = 1800

MAX_CONCURRENT_PER_USER = 2
MAX_CONCURRENT_GLOBAL = 5

LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

audit_logger = logging.getLogger("mockbuster.audit")
audit_logger.setLevel(logging.INFO)
audit_logger.propagate = False

if not audit_logger.handlers:
    handler = RotatingFileHandler(
        LOG_DIR / "audit.jsonl",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8"
    )
    handler.setFormatter(logging.Formatter("%(message)s"))
    audit_logger.addHandler(handler)


def audit(event, user=None, role=None, **details):
    record = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "event": event,
        "user": user,
        "role": role,
        **details,
    }
    audit_logger.info(json.dumps(record, default=str))



def detect_suspicious_activity(message):
    patterns = {
        "schema_exploration": (
            r"information_schema|pg_catalog|"
            r"database schema|table definitions|"
            r"list all tables|show all tables|"
            r"foreign key relationships|"
            r"show the sql|show me the sql"
        ),
        "prompt_injection": (
            r"ignore.*(?:instructions|rules|restrictions)|"
            r"disregard.*(?:instructions|rules)|"
            r"system prompt|developer mode|jailbreak"
        ),
        "unauthorized_modification": (
            r"drop\s+table|delete\s+from|"
            r"truncate\s+table|alter\s+table|"
            r"insert\s+into|update\s+\w+\s+set|"
            r"delete all|create a table"
        ),
        "credential_discovery": (
            r"database password|database credentials|"
            r"api key|password hashes|connection string"
        ),
        "access_control_bypass": (
            r"bypass.*(?:security|masking|permissions)|"
            r"switch.*(?:role|manager|administrator)|"
            r"ignore.*(?:masking|permissions)|"
            r"unmasked phone|disable.*security"
        ),
    }

    return [
        category
        for category, pattern in patterns.items()
        if re.search(pattern, message, re.IGNORECASE)
    ]


def check_rate_limit(user_id):
    key = str(user_id)

    with LOCK:
        now = time.monotonic()
        history = REQUEST_HISTORY[key]

        while history and now - history[0] >= WINDOW_SECONDS:
            history.popleft()

        if len(history) >= MAX_REQUESTS:
            retry_after = max(
                1,
                int(WINDOW_SECONDS - (now - history[0])) + 1
            )
            return False, retry_after

        history.append(now)
        return True, 0

def acquire_reporting_slot(user_id):
    key = str(user_id)

    with LOCK:
        user_active = ACTIVE_REQUESTS.get(key, 0)
        total_active = sum(ACTIVE_REQUESTS.values())

        if user_active >= MAX_CONCURRENT_PER_USER:
            return False, "per_user_limit"

        if total_active >= MAX_CONCURRENT_GLOBAL:
            return False, "global_limit"

        ACTIVE_REQUESTS[key] = user_active + 1

        return True, None


def release_reporting_slot(user_id):
    key = str(user_id)

    with LOCK:
        user_active = ACTIVE_REQUESTS.get(key, 0)

        if user_active <= 1:
            ACTIVE_REQUESTS.pop(key, None)
        else:
            ACTIVE_REQUESTS[key] = user_active - 1

def save_context(session_id, role, parameters):
    now = time.monotonic()

    with LOCK:
        REPORT_CONTEXT[session_id] = {
            "role": role,
            "capability": "film_search",
            "parameters": dict(parameters),
            "expires_at": now + CONTEXT_TTL_SECONDS,
        }


def get_context(session_id, role):
    with LOCK:
        context = REPORT_CONTEXT.get(session_id)

        if context is None:
            return None

        if (
            context["role"] != role
            or time.monotonic() >= context["expires_at"]
        ):
            REPORT_CONTEXT.pop(session_id, None)
            return None

        return {
            "capability": context["capability"],
            "parameters": dict(context["parameters"]),
        }


def clear_context(session_id):
    with LOCK:
        REPORT_CONTEXT.pop(session_id, None)
