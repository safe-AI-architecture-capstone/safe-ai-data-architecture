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





@app.post("/chat")
def chat(
    data: ChatRequest,
    user: str = Depends(require_login)
):
    try:
        answer = generate_response(data.message, user)
        return {"response": answer}

    except RuntimeError:
        raise HTTPException(
            status_code=502,
            detail="Unable to get a response from Groq."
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
