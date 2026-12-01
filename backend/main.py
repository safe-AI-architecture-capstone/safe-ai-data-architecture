from fastapi.responses import JSONResponse
import os
import psycopg
import secrets
from pathlib import Path

import gradio as gr
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.sessions import SessionMiddleware

from backend.auth import authenticate_user
from backend.chat_service import generate_response
from backend.reporting import run_report
from backend.request_security import (
    audit,
    check_rate_limit,
    clear_context,
    acquire_reporting_slot,
    release_reporting_slot,
)

# Load API key from .env
load_dotenv(Path(__file__).with_name(".env"))



app = FastAPI()

from threading import Lock

active_sessions: set[str] = set()
session_lock = Lock()


def is_session_active(session_id):
    with session_lock:
        return session_id in active_sessions


PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "front_end"

app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ["SESSION_SECRET"],
    same_site="lax",
    https_only=False  # Local development only
)

app.mount(
    "/css",
    StaticFiles(directory=FRONTEND_DIR / "css"),
    name="css"
)

app.mount(
    "/assets",
    StaticFiles(directory=FRONTEND_DIR / "assets"),
    name="assets"
)


class LoginRequest(BaseModel):
    email: str
    password: str

class ChatRequest(BaseModel):
    message: str


@app.get("/")
def login_page():
    return FileResponse(FRONTEND_DIR / "index.html")



@app.post("/login")
def login(data: LoginRequest, request: Request):
    user = authenticate_user(
        username=data.email,
        password=data.password
    )

    if user is None:
        # Record failed login attempt
        audit(
            "login_failed",
            reason="invalid_credentials",
        )

        raise HTTPException(
            status_code=401,
            detail="Invalid username or password."
        )

    # Clear any previous reporting context
    old_session_id = request.session.get("session_id")

    if old_session_id:
        with session_lock:
            active_sessions.discard(old_session_id)

        clear_context(old_session_id)

    request.session.clear()

    session_id = secrets.token_urlsafe(32)

    with session_lock:
        active_sessions.add(session_id)

    request.session["session_id"] = session_id

    request.session["user"] = user["username"]
    request.session["user_id"] = user["user_id"]
    request.session["role"] = user["role"]

    # Record successful login
    audit(
        "login_success",
        user=user["username"],
        role=user["role"],
    )

    return {
        "success": True,
        "role": user["role"]
    }



@app.post("/logout")
def logout(request: Request):
    session_id = request.session.get("session_id")

    if session_id:
        with session_lock:
            active_sessions.discard(session_id)

        clear_context(session_id)

    audit(
        "logout",
        user=request.session.get("user"),
        role=request.session.get("role"),
    )

    request.session.clear()

    return {"success": True}


def require_login(request: Request):
    user = request.session.get("user")
    session_id = request.session.get("session_id")

    if not user or not is_session_active(session_id):
        audit(
            "authentication_denied",
            user=user,
            reason="invalid_or_revoked_session",
            endpoint=request.url.path,
        )

        request.session.clear()

        raise HTTPException(
            status_code=401,
            detail="Authentication required."
        )

    return user

def require_role(request: Request):
    require_login(request)

    role = request.session.get("role")

    if role not in {"manager", "employee", "analyst"}:
        raise HTTPException(
            status_code=403,
            detail="Invalid or unauthorized role."
        )

    return role

def enforce_rate_limit(request: Request):
    require_role(request)

    user_id = request.session.get("user_id")
    user = request.session.get("user")
    role = request.session.get("role")

    if user_id is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required."
        )

    allowed, retry_after = check_rate_limit(user_id)

    if not allowed:
        audit(
            "rate_limit_exceeded",
            user=user,
            role=role,
            endpoint=request.url.path,
        )

        raise HTTPException(
            status_code=429,
            detail="Too many requests. Please try again later.",
            headers={"Retry-After": str(retry_after)},
        )

def enforce_concurrency_limit(
    request: Request,
    _rate_limit: None = Depends(enforce_rate_limit),
):
    user_id = request.session.get("user_id")
    user = request.session.get("user")
    role = request.session.get("role")

    allowed, reason = acquire_reporting_slot(user_id)

    if not allowed:
        audit(
            "concurrency_limit_exceeded",
            user=user,
            role=role,
            endpoint=request.url.path,
            reason=reason,
        )

        raise HTTPException(
            status_code=503,
            detail=(
                "Too many active reporting requests. "
                "Please try again shortly."
            ),
        )

    try:
        yield
    finally:
        release_reporting_slot(user_id)


@app.exception_handler(psycopg.Error)
async def handle_database_error(request: Request, exc: psycopg.Error):
    if isinstance(exc, psycopg.errors.QueryCanceled):
        reason = "query_canceled"
    elif isinstance(exc, psycopg.errors.LockNotAvailable):
        reason = "lock_unavailable"
    elif isinstance(exc, psycopg.OperationalError):
        reason = "database_operational_error"
    else:
        reason = "database_error"

    audit(
        "database_error",
        user=request.session.get("user"),
        role=request.session.get("role"),
        reason=reason,
        error_type=type(exc).__name__,
        outcome="failed",
    )

    return JSONResponse(
        status_code=503,
        content={"detail": "Database reporting request failed."},
    )


@app.get("/reports/{report_name}")
def get_report(
    report_name: str,
    request: Request,
    role: str = Depends(require_role),
    _concurrency_limit: None = Depends(
        enforce_concurrency_limit
    ),
):
    user = request.session.get("user")

    try:
        rows = run_report(role, report_name)

        audit(
            "report_success",
            user=user,
            role=role,
            report=report_name,
        )

        return {
            "report": report_name,
            "role": role,
            "rows": [list(row) for row in rows],
        }

    except ValueError:
        audit(
            "report_denied",
            user=user,
            role=role,
            report=report_name,
            reason="unknown_report",
        )
        raise HTTPException(
            status_code=404,
            detail="Unknown report.",
        )

    except PermissionError:
        audit(
            "report_denied",
            user=user,
            role=role,
            report=report_name,
            reason="unauthorized",
        )
        raise HTTPException(
            status_code=403,
            detail="Not authorized to access this report.",
        )

    except psycopg.Error:
        raise

    except Exception:
        audit(
            "report_error",
            user=user,
            role=role,
            report=report_name,
        )
        raise HTTPException(
            status_code=500,
            detail="Unable to execute report.",
        )



@app.post("/chat")
def chat(
    data: ChatRequest,
    request: Request,
    user: str = Depends(require_login),
    role: str = Depends(require_role),
    _concurrency_limit: None = Depends(
        enforce_concurrency_limit
    ),
):
    try:
        answer = generate_response(
        data.message,
        user,
        role,
        session_id=request.session.get("session_id"),
)

        audit(
            "chat_response_sent",
            user=user,
            role=role,
            endpoint="/chat",
        )

        return {"response": answer}

    except (ValueError, PermissionError) as exc:
        audit(
            "chat_denied",
            user=user,
            role=role,
            reason=type(exc).__name__,
        )

        raise HTTPException(
            status_code=400 if isinstance(exc, ValueError) else 403,
            detail="Invalid or unauthorized reporting request."
        )

    except RuntimeError:
        audit(
            "chat_error",
            user=user,
            role=role,
        )

        raise HTTPException(
            status_code=502,
            detail="Unable to process the reporting request."
        )




from front_end.chatbot.app import demo


def authenticated_user(request: Request):
    session_id = request.session.get("session_id")
    user = request.session.get("user")

    if not user or not is_session_active(session_id):
        return None

    return user


app = gr.mount_gradio_app(
    app,
    demo,
    path="/chatbot",
    auth_dependency=authenticated_user
)
