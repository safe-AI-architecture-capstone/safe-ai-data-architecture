
from pathlib import Path
import gradio as gr
import requests

BASE_DIR = Path(__file__).resolve().parent

# FastAPI backend running locally
API_URL = "http://127.0.0.1:8000/chat"


def respond(message, history):
    try:
        # Send the user's message to FastAPI
        response = requests.post(
            API_URL,
            json={"message": message},
            timeout=60
        )

        # Raise an error for failed requests
        response.raise_for_status()

        # Get the AI-generated response
        data = response.json()

        return data["response"]

    except requests.exceptions.ConnectionError:
        return (
            "Unable to connect to the Mockbuster backend. "
            "Please make sure FastAPI is running."
        )

    except requests.exceptions.Timeout:
        return "The AI request timed out. Please try again."

    except requests.exceptions.RequestException as e:
        print(f"API error: {e}")
        return "An error occurred while contacting the AI."

    except (KeyError, ValueError):
        return "The backend returned an unexpected response."


with gr.Blocks(
    title="Mockbuster AI",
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


if __name__ == "__main__":
    demo.launch(
        server_name="127.0.0.1",
        server_port=7860,
        inbrowser=True,
        css_paths=str(BASE_DIR / "custom.css")
    )
