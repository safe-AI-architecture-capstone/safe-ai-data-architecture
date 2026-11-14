import os
import secrets
from pathlib import Path

import gradio as gr
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from starlette.middleware.sessions import SessionMiddleware

from backend.chat_service import generate_response
from backend.reporting import run_report

# Load API key from .env
load_dotenv(Path(__file__).with_name(".env"))



app = FastAPI()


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


@app.get("/")
def login_page():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.post("/login")
def login(data: LoginRequest, request: Request):
    valid_email = os.environ["DEMO_USER_EMAIL"]
    valid_password = os.environ["DEMO_USER_PASSWORD"]

    if not (
        secrets.compare_digest(data.email, valid_email)
        and secrets.compare_digest(data.password, valid_password)
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials"
        )

    request.session["user"] = data.email
    request.session["role"] = "manager"

    return {"success": True, "role": "manager"}


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return {"success": True}



class ChatRequest(BaseModel):
    message: str


def require_login(request: Request):
    user = request.session.get("user")

    if not user:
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

@app.get("/reports/{report_name}")
def get_report(
    report_name: str,
    role: str = Depends(require_role)
):
    try:
        rows = run_report(role, report_name)

        return {
            "report": report_name,
            "role": role,
            "rows": [list(row) for row in rows]
        }

    except ValueError:
        raise HTTPException(
            status_code=404,
            detail="Unknown report."
        )

    except PermissionError:
        raise HTTPException(
            status_code=403,
            detail="Not authorized to access this report."
        )



@app.post("/chat")
def chat(
    data: ChatRequest,
    user: str = Depends(require_login),
    role: str = Depends(require_role)
):
    try:
        answer = generate_response(
            data.message,
            user,
            role
        )

        return {"response": answer}

    except RuntimeError:
        raise HTTPException(
            status_code=502,
            detail="Unable to process the reporting request."
        )




from front_end.chatbot.app import demo


def authenticated_user(request: Request):
    return request.session.get("user")


app = gr.mount_gradio_app(
    app,
    demo,
    path="/chatbot",
    auth_dependency=authenticated_user
)
