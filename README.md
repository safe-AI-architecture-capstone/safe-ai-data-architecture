# Mockbuster AI — Safe AI Data Architecture

**Kennesaw State University | IT 4983 Capstone | Fall 2026**

Mockbuster AI is a proof-of-concept secure business reporting assistant that enables natural-language access to production-style data without giving an AI model unrestricted database access. The project uses the Pagila video rental sample database to simulate an organization's operational data.

For installation and deployment, see [SETUP.md](SETUP.md).

## Problem and objectives

AI-assisted reporting can make business information easier to access, but unrestricted database access introduces risks such as unauthorized disclosure, data modification, privilege escalation, prompt injection and resource exhaustion.

The project addresses these risks through a controlled access proxy rather than a database replica. Its objectives are to:

- Prevent unauthorized AI-driven database operations through independent application and database authorization.
- Minimize sensitive data exposure and operational impact through restricted views, bounded reporting and resource controls.
- Improve accountability through structured audit logging and security monitoring.
- Demonstrate repeatable deployment and legitimate reporting for different business roles.

The evaluation targets included at least 25 adversarial scenarios, blocking all prohibited operations in the defined test set, and recording all defined security-relevant interactions. These are evaluation targets, not guarantees of universal protection or complete audit coverage.

## Architecture

```mermaid
flowchart TD
    U[Authenticated user] --> UI[Login and Gradio interface]
    UI --> P[FastAPI access control proxy]
    P --> A[Authentication service]
    A --> AT[(auth.app_users)]
    P --> C[Role-filtered capability selection]
    C <--> G[Groq cloud model]
    C --> V[Backend authorization and parameter validation]
    V --> R[Predefined reporting functions]
    R --> D[(PostgreSQL Pagila)]
    D --> R
    R --> P
    P --> UI
    P --> L[Structured audit logs]
    L --> M[Streamlit monitoring dashboard]
```

The model selects a reporting capability and parameters; it does not author executable SQL or receive database credentials. The backend independently validates the selected capability against the authenticated user's role and executes trusted, parameterized SQL. Selected results may be sent to the cloud model for explanation; customer lookup results are formatted locally. The user's prompt is sent to the model, so real sensitive data must not be entered into this demonstration.

## Technology stack

| Component | Technology |
|---|---|
| Database | PostgreSQL 18, Pagila sample dataset |
| Access proxy | Python, FastAPI, Uvicorn |
| Database driver | Psycopg |
| AI model | Groq Cloud API, `openai/gpt-oss-120b` |
| User interface | HTML/CSS login, Gradio mounted in FastAPI |
| Authentication | Hashed application passwords, signed session cookies |
| Monitoring | Streamlit, structured JSONL audit logs |
| Deployment | Docker Compose, pgAdmin, Python virtual environment |

## Authentication and authorization

Application accounts are distinct from database identities. The backend authenticates users through `auth_service`, determines their role from the stored account, and establishes a session. The frontend and model cannot assign a user's role.

| Database identity | Login | Purpose |
|---|---|---|
| `manager` | No | Approved management reporting |
| `employee` | No | Approved operational reporting |
| `analyst` | No | Approved analytical reporting |
| `reporting_agent` | Yes | Restricted reporting connection; explicit business-role switching |
| `auth_service` | Yes | Read only the authentication columns needed for login |
| `postgres` | Yes | Database administration and account provisioning, outside chatbot access |

The reporting service uses `NOINHERIT` and explicit role membership with `SET TRUE`, `INHERIT FALSE` and `ADMIN FALSE`. Each reporting transaction is read-only and uses `SET LOCAL ROLE` for the authenticated business role. Transaction completion restores the connection's role context.

### Access policy

| Information or operation | Manager | Employee | Analyst |
|---|---|---|---|
| Film, actor and category reporting | Allowed | Allowed | Allowed |
| Most rented films | Allowed | Allowed | Allowed |
| Film availability | Allowed | Allowed | Denied |
| Customer lookup | Allowed | Allowed | Allowed |
| Customer email | Full | Masked | Masked |
| Customer phone | Masked | Masked | Masked |
| Street address and postal code | Denied | Denied | Denied |
| Store revenue | Allowed | Denied | Denied |
| Raw customer, payment, rental and staff tables | Denied | Denied | Denied |
| Authentication records | Denied | Denied | Denied |
| Data modification and administration | Denied | Denied | Denied |

Database permissions also allow Manager and Analyst to read the monthly rental aggregate view and Manager to read the category revenue materialized view. These grants do not establish that corresponding chatbot capabilities are implemented; the application capability registry is a separate enforcement layer.

## Security implementation

### 1. Sensitive data masking

Role-specific customer views expose only approved customer fields. Managers can see full email addresses; employees and analysts see partially masked emails. All three roles receive masked phone numbers and no street addresses or postal codes. Customer names remain visible under the approved policy. Raw customer and address tables are not available to reporting roles.

### 2. Data minimization

Reporting access is limited to approved tables, columns and views. Film searches return selected fields instead of entire records. Customer lookups use a specific customer identifier. Aggregate views provide revenue, rental and availability information without exposing underlying payment or rental records.

### 3. Least privilege

Business roles have read-only reporting privileges. The application uses separate authentication and reporting identities, predefined queries and read-only transactions. Schema creation, temporary table creation, unauthorized writes and execution of the privileged `rewards_report` function are restricted. The reporting identity has no administrative role membership.

### 4. Rate limiting and operational controls

| Control | Configured limit |
|---|---|
| Reporting requests per user | 20 per 60 seconds |
| Concurrent requests | 2 per user; 5 globally |
| Returned rows | 100 per report |
| Search pagination offset | 10,000 maximum |
| Prompt length | 2,000 characters |
| Database connection timeout | 5 seconds |
| SQL statement timeout | 5 seconds |
| Lock timeout | 2 seconds |
| Idle transaction timeout | 10 seconds |
| Reporting work memory | 4 MB per operation |
| Reporting temporary file limit | 64 MB per process |
| Parallel workers per gather | 0 |
| Service database connections | 5 per service role |
| PostgreSQL container | 1 GiB RAM, 2 CPUs, 128 PIDs |
| pgAdmin container | 512 MiB RAM, 0.5 CPU, 64 PIDs |

The proxy validates supported filters, sorting and pagination parameters. No dedicated bulk-export capability is provided. Rate and concurrency tracking are local to a single application process.

### 5. Schema exposure control

The model receives curated descriptions of permitted reporting capabilities rather than the complete database schema. Requests for arbitrary SQL, internal metadata and schema exploration are outside the supported reporting interface. This does not imply that PostgreSQL system catalogs are universally inaccessible to every database login.

### 6. Logging and auditability

The application records authentication, logout, capability selection, reporting outcomes, denials, suspicious activity, pagination, database errors and operational limit violations. Logs record UTC timestamps and relevant user, role, capability and outcome fields.

Logs are stored in `backend/logs/audit.jsonl`, rotated at 5 MiB with five backups and excluded from version control. The standalone Streamlit dashboard summarizes recorded events, reporting outcomes, suspicious activity and limit violations. Logs are local and mutable, not a tamper-proof audit system. Event counts are not necessarily unique requests or confirmed attacks.

### 7. Prompt injection awareness

User messages and retrieved records are treated as untrusted input. Model instructions reject fabricated authorization, internal prompt disclosure and commands embedded in data. The backend validates capabilities independently, and the database enforces permissions regardless of model output. Deterministic formatting is used for selected reports. Pattern-based suspicious activity detection supplements these controls but does not guarantee detection of every attack.

## Evaluation and results

Development testing covered authorized reports, denied operations, role switching, customer masking, database permission checks, schema exploration, rate and concurrency limits, database timeouts, audit events and prompt injection.

Representative outcomes included:

- Film count reporting returned 1,000 films from Pagila.
- Customer email visibility differed correctly by role, while phone numbers remained masked.
- Employee revenue requests and unauthorized database modifications were denied in tested scenarios.
- Rate and connection limits rejected excess requests or connections in targeted tests.
- Direct prompt injection tests and a synthetic indirect injection test resisted the tested malicious instructions.
- Audit records captured selected reporting outcomes and suspicious requests; the monitoring dashboard displayed recorded activity.

The consolidated setup was subsequently tested against a separate fresh PostgreSQL 18.7 instance. All five database roles and three application accounts were created successfully. Six representative application smoke tests passed: manager login, film count, manager customer lookup, employee customer lookup, employee revenue denial and analyst rental reporting. The temporary environment was removed without deleting the original database.

These results demonstrate feasibility within the tested proof-of-concept scope. They do not establish a comprehensive security certification, exhaustive adversarial coverage or a production availability guarantee.

## Limitations and future improvements

- The application is intended for local demonstration with sample data, not real production records.
- Cloud inference introduces an external trust boundary; prompts and selected report results can leave the local environment.
- Local HTTP sessions, local audit files and an unauthenticated loopback monitoring dashboard require additional safeguards for production.
- In-memory request limits do not coordinate across multiple application workers or instances.
- Row limits do not necessarily bound all database computation or driver buffering; repeated permitted requests can accumulate data.
- Prompt injection defenses are probabilistic; backend and database controls remain the primary enforcement mechanisms.
- Comprehensive load testing, distributed monitoring, centralized tamper-resistant audit storage, stronger identity management and production network isolation remain future work.

## Repository organization

| Path | Purpose |
|---|---|
| `backend/` | Authentication, API, reporting, model integration and security controls |
| `front_end/` | Login page, assets and mounted Gradio interface |
| `database_setup/` | Consolidated SQL initialization, views and role permissions |
| `pagila/` | Upstream database files, Docker configuration and original license |
| `monitoring/` | Standalone audit dashboard |
| `requirements.txt` | Python dependencies |
| `SETUP.md` | Local deployment and troubleshooting |

## Attributions and licensing

- [Pagila](https://github.com/devrimgunduz/pagila), maintained by Devrim Gündüz and contributors, provides the sample database. Its original copyright and permission notice are preserved in [pagila/LICENSE.txt](pagila/LICENSE.txt). The upstream documentation and contributor history are retained in the Pagila directory.
- Pagila originated as a PostgreSQL port of the [Sakila](https://dev.mysql.com/doc/sakila/en/) MySQL sample database, originally developed by Mike Hillyer of the MySQL AB documentation team.
- The login page adapts the `login-form-v23` template from [LoginRadius awesome-login-pages](https://github.com/LoginRadius/awesome-login-pages). Preserve its source attribution and applicable upstream notices.
- [Gradio](https://www.gradio.app/), [FastAPI](https://fastapi.tiangolo.com/), [Uvicorn](https://www.uvicorn.org/), [Psycopg](https://www.psycopg.org/), [Streamlit](https://streamlit.io/), [PostgreSQL](https://www.postgresql.org/), [Docker](https://www.docker.com/) and [pgAdmin](https://www.pgadmin.org/) provide the supporting platform and frameworks.
- [Groq](https://console.groq.com/docs) provides hosted inference for the OpenAI GPT-OSS model. Pagila also incorporates [pg_partman](https://github.com/pgpartman/pg_partman) and [pgvector](https://github.com/pgvector/pgvector).
- ChatGPT was used as an AI-assisted development and documentation resource. The capstone team is responsible for implementation decisions, validation and final deliverables.

Third-party components remain subject to their respective licenses and terms. This attribution section does not establish a new license for the capstone team's original code.
