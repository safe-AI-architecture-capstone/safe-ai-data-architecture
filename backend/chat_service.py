
import os
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq

from backend.reporting import run_report, REPORT_PERMISSIONS

load_dotenv(Path(__file__).with_name(".env"))

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

MODEL = "openai/gpt-oss-120b"

REPORT_DESCRIPTIONS = {
    "film_count": "Count the total number of films in the database.",
    "film_list": "List the first 10 films alphabetically, including their release years.",
}


def generate_response(message: str, user: str, role: str):
    if not user:
        raise ValueError("Authentication required.")

    if role not in {"manager", "employee", "analyst"}:
        raise PermissionError("Invalid role.")

    # Only offer reports authorized for this user.
    available_reports = {
        name: description
        for name, description in REPORT_DESCRIPTIONS.items()
        if role in REPORT_PERMISSIONS.get(name, set())
    }

    report_options = "\n".join(
        f"{name}: {description}"
        for name, description in available_reports.items()
    )

    try:
        # Ask Groq to select a predefined report.
        selection = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a reporting intent classifier. "
                        "Select the single predefined report that best "
                        "answers the user's question. "
                        "Return ONLY the exact report identifier. "
                        "If no report matches, return NONE. "
                        "Never generate SQL.\n\n"
                        f"Available reports:\n{report_options}"
                    )
                },
                {
                    "role": "user",
                    "content": message
                }
            ],
            temperature=0,
            max_completion_tokens=100
        )

        report_name = (
            selection.choices[0].message.content or ""
        ).strip()

        # Validate the AI's output against our allowlist.
        if report_name not in available_reports:
            return (
                "I can currently answer questions about the total "
                "number of films or list the first 10 films "
                "alphabetically."
            )

        # The backend chooses the SQL, not Groq.
        rows = run_report(role, report_name)

        # Groq formats the approved database results.
        explanation = client.chat.completions.create(
            model=MODEL,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are Mockbuster, a helpful reporting assistant. "
                        "Explain the supplied database results clearly. "
                        "Use only the supplied data for factual claims. "
                        "Do not invent records or statistics. "
                        "Do not generate SQL."
                    )
                },
                {
                    "role": "user",
                    "content": (
                        f"Original question: {message}\n"
                        f"Report: {report_name}\n"
                        f"Database results: {rows}"
                    )
                }
            ],
            temperature=0
        )

        return explanation.choices[0].message.content

    except (ValueError, PermissionError):
        raise

    except Exception as e:
        print(f"Reporting chatbot error: {type(e).__name__}")
        raise RuntimeError(
            "Unable to process the reporting request."
        ) from e
