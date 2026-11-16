
import json
import logging
import threading
import time
from collections import defaultdict, deque
from datetime import datetime, timezone
from pathlib import Path

LOCK = threading.RLock()

# Single-process development storage.
REQUEST_HISTORY = defaultdict(deque)
REPORT_CONTEXT = {}

MAX_REQUESTS = 20
WINDOW_SECONDS = 60
CONTEXT_TTL_SECONDS = 1800

LOG_DIR = Path(__file__).resolve().parent / "logs"
LOG_DIR.mkdir(exist_ok=True)

audit_logger = logging.getLogger("mockbuster.audit")
audit_logger.setLevel(logging.INFO)
audit_logger.propagate = False

if not audit_logger.handlers:
    handler = logging.FileHandler(
        LOG_DIR / "audit.jsonl",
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


def check_rate_limit(user_id):
    now = time.monotonic()
    key = str(user_id)

    with LOCK:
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
