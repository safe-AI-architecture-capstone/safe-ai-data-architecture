from pathlib import Path
import gradio as gr
import requests

BASE_DIR = Path(__file__).resolve().parent

# FastAPI backend
API_URL = "http://127.0.0.1:8000/chat"

# Temporary token for testing
TOKEN = "PASTE_YOUR_JWT_TOKEN_HERE"


def respond(message, history):

    try:

        response = requests.post(
            API_URL,
            json={"message": message},
            headers={
                "Authorization": f"Bearer {TOKEN}"
            },
            timeout=60
        )

        response.raise_for_status()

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
    title="Mockbuster AI"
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
            "How many customers are in the database?",
            "Top rented movies",
            "Total revenue"
        ]
    )


if __name__ == "__main__":

    demo.launch(
        server_name="127.0.0.1",
        server_port=7860,
        inbrowser=True,
        css_paths=str(BASE_DIR / "custom.css")
    )