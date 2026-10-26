from pathlib import Path
import gradio as gr

BASE_DIR = Path(__file__).resolve().parent

def respond(message, history):
    return (
        f"You asked: {message}\n\n"
        "Welcome to Mockbuster AI! "
        "The Azure OpenAI connection will be added later."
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

if __name__ == "__main__":
    demo.launch(
        server_name="127.0.0.1",
        server_port=7860,
        inbrowser=True
    )