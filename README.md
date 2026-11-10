# Secure AI Data Architecture Platform

## Overview

This project implements a secure AI-powered reporting platform built on the PostgreSQL Pagila database.

The platform combines:

- PostgreSQL (Pagila)
- FastAPI
- JWT Authentication
- Role-Based Access Control (RBAC)
- SQLAlchemy
- Groq AI
- Gradio Chat Interface

Users authenticate through JWT credentials and interact with a chatbot capable of retrieving approved business intelligence reports from the database.

The AI does not generate business data. All business information comes from approved SQL queries executed against PostgreSQL and summarized for the user.

---

# System Architecture

```text
User
 ↓
JWT Authentication
 ↓
FastAPI Backend
 ↓
RBAC Validation
 ↓
Approved SQL Queries
 ↓
Pagila PostgreSQL Database
 ↓
Database Results
 ↓
Groq AI Summarization
 ↓
User Response
```

---

# Technologies Used

## Backend

- Python
- FastAPI
- SQLAlchemy
- PostgreSQL
- JWT Authentication
- Groq AI

## Frontend

- Gradio
- HTML/CSS Login Interface

## Database

- PostgreSQL
- Pagila Sample Database

---

# Role-Based Access Control

The application uses four roles.

## Employee

Access:

```text
film
inventory
actor
category
```

Denied:

```text
customer
payment
staff
```

---

## Analyst

Access:

```text
film
inventory
customer
payment
staff
```

---

## Manager

Access:

```text
film
inventory
customer
payment
```

Denied:

```text
staff
```

---

## AI Agent

Role Name:

```text
ai_agent
```

Access:

```text
film
inventory
customer
```

Denied:

```text
payment
staff
```

---

# Default Test Accounts

Credentials are configured in:

```text
auth.py
```

Example accounts:

```text
employee
employee123
```

```text
analyst
analyst123
```

```text
manager
manager123
```

```text
ai_agent
agent123
```

Update these values if your local auth.py differs.

---

# Initial Setup

## Step 1 - Clone Repository

```bash
git clone <repository-url>
cd ITCapstone
```

---

## Step 2 - Install Docker

Verify Docker installation:

```bash
docker --version
```

---

## Step 3 - Download Sponsor PostgreSQL/Pagila Container

Download and run the PostgreSQL container provided by the project sponsor.

Verify the container is running:

```bash
docker ps
```

---

## Step 4 - Install pgAdmin

Download:

https://www.pgadmin.org/download/

Connect to the PostgreSQL instance.

---

## Step 5 - Verify Pagila Database

Open Query Tool and run:

```sql
SELECT COUNT(*)
FROM film;
```

Expected:

*``text
1000
```

or a similar film*count.

*--

## Step 6 - Create PostgreSQL *oles

Although RBAC is enforced th*ough JWT and application logic, al* team members should create the sa*e PostgreSQL roles for consistency*

Run in pgAdmin:

```sql
CREATE R*LE employee;

CREATE ROLE analyst;*
CREATE ROLE manager;

CREATE ROLE*ai_agent;
```

If roles already ex*st:

```sql
DROP ROLE employee;
DR*P ROLE analyst;
DROP ROLE*manager;
DROP ROLE ai_agent;
```

*hen recreate them.

---

## Step 7*- Install Python

Verify installat*on:

```bash
python --version
```
*---

## Step 8 - Create Virtual En*ironment

Create:

```bash
python ** venv .venv
```

Activate:

*## Windows

```bash
.\.venv\Script*\activate
```

### Linux / Mac

``*bash
source .ven*/bin/activate
```

---

## Step 9 * Install Dependencies

If requirem*nts.txt exists:

```bash
pip insta*l -r requirements.txt
```

Otherwi*e install manually:

```bash
pip i*stall fastapi
pip install uvicorn
*ip install sqlalchemy*pip install psycopg2-binary
pip in*tall python-dotenv
pip install pyt*on-jose
pip install gradio
pip ins*all requests
pip install groq
```
*---

## Step 10 - Create Environme*t Variables

Create:

```text
.env*```

Example:

```env
GROQ_API_KEY*YOUR_GROQ_API_KEY
```

---

## Ste* 11 - Configure Database Connectio*

Open:

```text
Database.py
```

*erify connection information*

```python
DATABASE_URL = "postgr*sql://postgres:password@localhost/*agila"
```

Adjust to match your e*vironment.

---

# Running the App*ication

## Start FastAPI Backend
*From the project root:

```bash
uv*corn app:app --reload --*ort 8000
```

Swagger Documentatio*:

```text
http://127.0.0.1:8000/d*cs
```

---

## Test Authenticatio*

Navigate to:

```text
http://127.0.0.1:8000/docs
```

Run:

```*ext
POST /login
```

Submit:

```t*xt
employee
employee123
```

Copy *he returned JWT token.

---

## Co*figure Chatbot Token

Open:

```te*t
Front_end/chatbox*chatbot_ui.py
```

Locate:

```pyt*on
TOKEN = ""
*``

Replace with:

```python
TOKEN*= "PASTE_J*T_TOKEN_HERE"
```

---

## Start C*atbot

Run:

```bash
python Front_*nd/chatbox/chatbot_ui.py
```

*hatbot URL:

```text
http://127.0.0.1:7860
```

---

# Implemented Re*orts

## Current Role

Example:

`*`text
What role am I?
```

Returns*the authenticated user's role.

--*

## Film Count*
Example:

```text
How many films *re in the database?
```

Returns t*e total film count from PostgreSQL*

---

## Customer Count

Example:*
```text
How many customers are in*the database?
```

Protected throu*h RBAC.

Employees receive:

```te*t
You do not have permission to ac*ess customer data.
```

---

## In*entory Count

Example:

```text
Ho* many inventory records are in the*database?
```

Returns inventory t*tals from PostgreSQL.

---

## Top*Rented Movies

Example:

```text
T*p rented movies
```

Process:

```*ext
SQL Query
↓
Database Results
↓*Groq Summary
↓
User Response
```

*--

## Total Revenue

Example:

``*text
Total revenue
```

Only avail*ble to authorized roles.

---

# A*I Endpoints

## Authentication

``*http
POST /login
```

---

## Chat*
```http
POST /chat
```

---

## C*talog

```http
GET /catalog
```

-*-

## Customers

```http
GET /cust*mers
```

Protected by RBAC.

---
*## Payments

```http
GET /payments*```

Protected by RBAC.

---

## S*aff

```http
GET /staff
```

Prote*