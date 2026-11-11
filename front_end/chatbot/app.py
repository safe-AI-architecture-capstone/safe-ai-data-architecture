
from pathlib import Path
import gradio as gr

from backend.chat_service import generate_response

BASE_DIR = Path(__file__).resolve().parent


def respond(message, history, request: gr.Request):
    # Get the authenticated user from Gradio
    user = request.username if request else None

    if not user:
        return "Authentication required. Please log in."

    try:
        # Call the shared Groq service directly
        return generate_response(message, user)

    except RuntimeError as e:
        print(f"Chat error: {e}")
        return (
            "An error occurred while contacting the AI. "
            "Please try again."
        )


with gr.Blocks(
    title="Mockbuster AI",
    css_paths=str(BASE_DIR / "custom.css")
) as demo:

    gr.Markdown(
        """
        # 🎬 Mockbuster AI
        ### Secure Business Reporting Assistant

        Ask questions about rentals, films, customers,
        and business performance.
        """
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
