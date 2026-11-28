
from pathlib import Path

import gradio as gr
import requests

BASE_DIR = Path(__file__).resolve().parent

API_URL = "http://127.0.0.1:8000/chat"


def respond(message, history, request: gr.Request):
    # Forward the browser's authenticated session cookie
    # to the existing FastAPI /chat endpoint.
    cookies = {}

    if request and request.cookies:
        cookies = dict(request.cookies)

    try:
        response = requests.post(
            API_URL,
            json={"message": message},
            cookies=cookies,
            timeout=60
        )

        if response.status_code == 401:
            return "Your session has expired. Please log in again."

        if response.status_code == 403:
            return "You are not authorized to access this report."

        if response.status_code == 429:
            retry_after = response.headers.get("Retry-After", "60")

            return (
                "You have exceeded the reporting request limit. "
                f"Please try again in {retry_after} seconds."
            )

        if response.status_code == 503:
            return (
                "The reporting system is currently busy. "
                "Please try again shortly."
            )

        response.raise_for_status()

        return response.json()["response"]

    except requests.RequestException as e:
        print(f"Chat API error: {type(e).__name__}")
        return "Unable to communicate with the Mockbuster backend."


with gr.Blocks(
    title="Mockbuster AI",
    css_paths=str(BASE_DIR / "custom.css")
) as demo:

    with gr.Row():
        with gr.Column(scale=5):
            gr.Markdown(
                """
                # 🎬 Mockbuster AI
                ### Secure Business Reporting Assistant

                Ask questions about rentals, films, customers,
                and business performance.
                """
            )

        with gr.Column(scale=1, min_width=120):
            logout_button = gr.Button(
                "Logout",
                variant="secondary"
            )

    gr.ChatInterface(
        fn=respond,
        chatbot=gr.Chatbot(height=450),
        textbox=gr.Textbox(
            placeholder="Ask Mockbuster a question..."
        ),
        examples=[
            "How many films are in our database?",
            "What are our most rented movies?",
            "Show total revenue by month."
        ]
    )

    logout_button.click(
        fn=None,
        js="""
        async () => {
            try {
                const response = await fetch("/logout", {
                    method: "POST",
                    credentials: "same-origin"
                });

                if (response.ok) {
                    window.location.replace("/");
                } else {
                    alert("Logout failed. Please try again.");
                }
            } catch (error) {
                alert("Unable to contact the server.");
            }
        }
        """
    )