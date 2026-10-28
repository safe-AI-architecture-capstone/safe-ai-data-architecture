
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from groq import Groq

# Load API key from .env
load_dotenv(Path(__file__).with_name(".env"))

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

app = FastAPI()


class ChatRequest(BaseModel):
    message: str


@app.post("/chat")
def chat(request: ChatRequest):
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
                    "content": request.message
                }
            ]
        )

        return {
            "response": (
                response.choices[0].message.content
            )
        }

    except Exception as e:
        print(f"Groq error: {e}")
        raise HTTPException(
            status_code=502,
            detail="Unable to get a response from Groq."
        )
