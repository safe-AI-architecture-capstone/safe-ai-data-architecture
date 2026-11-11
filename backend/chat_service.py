
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

# Load environment variables
load_dotenv(Path(__file__).with_name(".env"))

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


def generate_response(message: str, user: str):
    if not user:
        raise ValueError("Authentication required.")

    try:
        response = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Mockbuster, a helpful "
                        "AI chatbot assistant."
                    )
                },
                {
                    "role": "user",
                    "content": message
                }
            ]
        )

        return response.choices[0].message.content

    except Exception as e:
        print(f"Groq error: {e}")
        raise RuntimeError(
            "Unable to get a response from Groq."
        ) from e
