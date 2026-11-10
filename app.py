import os

from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel
from fastapi import FastAPI
from fastapi import Depends
from fastapi import HTTPException
from fastapi.security import HTTPBearer
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy import text

from Database import engine
from auth import (
    authenticate_user,
    create_access_token,
    verify_token
)
load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)


class ChatRequest(BaseModel):
    message: str


app = FastAPI(
    title="Pagila AI Service",
    version="1.0"
)

security = HTTPBearer()



@app.get("/")
def root():

    return {
        "message": "Pagila AI Service Running"
    }


@app.post("/login")
def login(username: str, password: str):

    user = authenticate_user(
        username,
        password
    )

    if not user:
        raise HTTPException(
            status_code=401,
            detail="Invalid credentials"
        )

    token = create_access_token(
        {
            "sub": username,
            "role": user["role"]
        }
    )

    return {
        "access_token": token,
        "token_type": "bearer",
        "role": user["role"]
    }



def get_current_user(
        credentials: HTTPAuthorizationCredentials = Depends(security)
):

    token = credentials.credentials

    payload = verify_token(token)

    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )

    return payload


@app.post("/chat")
def chat(
        request: ChatRequest,
        user=Depends(get_current_user)
):

    role = user["role"]
    question = request.message.lower()

    print("ROLE LOGIC HIT")
    print(question)

    # Role Question
    if "role" in question:
        return {
            "response":
                f"You are currently logged in as {role}."
        }

    # Film Count Question
    if "how many films" in question:

        with engine.connect() as conn:

            count = conn.execute(
                text("""
                    SELECT COUNT(*)
                    FROM film;
                """)
            ).scalar()

        return {
            "response":
                f"There are {count} films in the database."
        }

    # Customer Count Question
    if "how many customers" in question:

        if role not in [
            "manager",
            "analyst",
            "ai_service_agent"
        ]:

            return {
                "response":
                    "You do not have permission to access customer data."
            }

        with engine.connect() as conn:

            count = conn.execute(
                text("""
                    SELECT COUNT(*)
                    FROM customer;
                """)
            ).scalar()

        return {
            "response":
                f"There are {count} customers in the database."
        }

    # Inventory Count Question
    if "how many inventory" in question:

        with engine.connect() as conn:

            count = conn.execute(
                text("""
                    SELECT COUNT(*)
                    FROM inventory;
                """)
            ).scalar()

        return {
            "response":
                f"There are {count} inventory records in the database."
        }

    # Top Rented Movies
    if "top rented movies" in question:

        with engine.connect() as conn:

            result = conn.execute(text("""
                SELECT
                    f.title,
                    COUNT(*) AS rentals
                FROM rental r
                JOIN inventory i
                    ON r.inventory_id = i.inventory_id
                JOIN film f
                    ON i.film_id = f.film_id
                GROUP BY f.title
                ORDER BY rentals DESC
                LIMIT 5;
            """))

            movies = [
                dict(row._mapping)
                for row in result
            ]

        summary = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content":
                        "You are a business reporting assistant. "
                        "Only summarize the database results provided. "
                        "Do not add outside information."
                },
                {
                    "role": "user",
                    "content":
                        f"Summarize these movie rental statistics:\n{movies}"
                }
            ]
        )

        return {
            "response":
                summary.choices[0].message.content,
            "data":
                movies
        }

    # Total Revenue
    if "total revenue" in question:

        if role not in [
            "manager",
            "analyst"
        ]:

            return {
                "response":
                    "You do not have permission to access payment data."
            }

        with engine.connect() as conn:

            revenue = conn.execute(
                text("""
                    SELECT SUM(amount)
                    FROM payment;
                """)
            ).scalar()

        summary = client.chat.completions.create(
            model="openai/gpt-oss-120b",
            messages=[
                {
                    "role": "system",
                    "content":
                        "Summarize the revenue result without adding outside information."
                },
                {
                    "role": "user",
                    "content":
                        f"The total revenue is {revenue}."
                }
            ]
        )

        return {
            "response":
                summary.choices[0].message.content,
            "revenue":
                revenue
        }

    return {
        "response":
            (
                "Only approved database reporting queries are supported. "
                "Try: 'How many films are in the database?', "
                "'How many customers are in the database?', "
                "'Top rented movies', "
                "or 'Total revenue'."
            )
    }

@app.get("/catalog")
def catalog(
        user=Depends(get_current_user)
):

    role = user["role"]

    with engine.connect() as conn:

        result = conn.execute(text("""
            SELECT film_id,
                   title,
                   rating
            FROM film
            LIMIT 20;
        """))

        return {
            "role": role,
            "films": [
                dict(row._mapping)
                for row in result
            ]
        }


@app.get("/customers")
def customers(
        user=Depends(get_current_user)
):

    allowed_roles = [
        "manager",
        "analyst",
        "ai_agent"
    ]

    if user["role"] not in allowed_roles:

        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    with engine.connect() as conn:

        result = conn.execute(text("""
            SELECT customer_id,
                   first_name,
                   last_name,
                   email
            FROM customer
            LIMIT 20;
        """))

        return [
            dict(row._mapping)
            for row in result
        ]


@app.get("/payments")
def payments(
        user=Depends(get_current_user)
):

    allowed_roles = [
        "manager",
        "analyst"
    ]

    if user["role"] not in allowed_roles:

        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    with engine.connect() as conn:

        result = conn.execute(text("""
            SELECT payment_id,
                   customer_id,
                   amount,
                   payment_date
            FROM payment
            LIMIT 20;
        """))

        return [
            dict(row._mapping)
            for row in result
        ]


@app.get("/staff")
def staff(
        user=Depends(get_current_user)
):

    if user["role"] != "analyst":

        raise HTTPException(
            status_code=403,
            detail="Access denied"
        )

    with engine.connect() as conn:

        result = conn.execute(text("""
            SELECT staff_id,
                   first_name,
                   last_name,
                   email
            FROM staff;
        """))

        return [
            dict(row._mapping)
            for row in result
        ]

@app.get("/inventory")
def inventory(
        user=Depends(get_current_user)
):

    role = user["role"]

    with engine.connect() as conn:

        result = conn.execute(text("""
            SELECT inventory_id,
                   film_id,
                   store_id
            FROM inventory
            LIMIT 20;
        """))

        return {
            "role": role,
            "inventory": [
                dict(row._mapping)
                for row in result
            ]
        }

@app.get("/health")
def health():

    try:

        with engine.connect() as conn:

            database = conn.execute(
                text(
                    "SELECT current_database();"
                )
            ).scalar()

        return {
            "status": "healthy",
            "database": database
        }

    except Exception as e:

        return {
            "status": "error",
            "message": str(e)
        }