# Mockbuster AI — Database Security Setup

This folder contains the PostgreSQL reporting-role and authentication setup for **Mockbuster AI**, the secure AI reporting application built on the **Pagila** sample database.

The goal is to give each teammate a repeatable way to configure database security and local demo logins without granting the chatbot unrestricted database access.

> **Scope:** These instructions configure PostgreSQL roles, table privileges, the authentication schema, and local application demo accounts. They do not import the Pagila dataset or replace the application's capability-level access controls.

## Folder layout
```text
safe-ai-data-architecture/
├── database_setup/
│   ├── README.md
│   ├── mockbuster_roles.sql
│   └── mockbuster_auth.sql
├── pagila/
│   └── ... (existing Docker Compose and Pagila initialization files)
├── backend/
│   ├── auth.py
│   ├── create_users.py
│   └── password_utils.py
└── chatbot/
```

Both SQL files must exist before running the setup commands below. `backend/create_users.py` is already part of the application and creates demo logins interactively.

## Prerequisites

- Docker Desktop running with Linux containers enabled.

- A running PostgreSQL container named `pagila` (adjust commands if your container uses another name).

- The `pagila` database already created and populated with its tables.

- Access to the PostgreSQL `postgres` administrator account.

- PostgreSQL **16 or newer** for the role-membership syntax used in the proposed script (`WITH INHERIT FALSE, SET TRUE`). Check the server version before running it.

From PowerShell, verify the container and PostgreSQL version:
```powershell
docker ps

docker exec -it pagila psql -U postgres -d pagila -c "SHOW server_version;"
```

If the database or tables do not exist, complete the existing Pagila Docker initialization instructions in the repository first.

## What the PostgreSQL role setup creates

| PostgreSQL role | Login? | Purpose | Baseline access |

| --- | --- | --- | --- |

| `reporting_agent` | Yes | Dedicated database connection used by FastAPI; switches explicitly into business roles | No automatic business-role privilege inheritance |

| `manager` | No | Manager reporting | `SELECT` on existing tables in `public` |

| `employee` | No | Employee reporting | `SELECT` on `film`, `category`, `film_category`, `actor` |

| `analyst` | No | Analyst reporting | `SELECT` on `film`, `category`, `film_category`, `actor` |

| `admin_role` | No | Administrator business role | No extra table privileges in the baseline script |

The script also grants schema usage to business roles and database connection permission to `reporting_agent`. It configures explicit role switching for `reporting_agent` on PostgreSQL 16+.

**Important limitations:** These baseline grants reproduce the specific film/category/actor searches tested so far, but do not necessarily cover every reporting function. For example, film-to-actor reporting may require `film_actor`, and inventory or financial reports may require additional tables or restricted views. Review `backend/reporting.py` and the approved role-access matrix before adding grants. The baseline script does not grant Employee or Analyst access to `payment` or `rental`.

## Setup on an existing Pagila database

1. Pull the latest repository changes and confirm that `database_setup/mockbuster_roles.sql` exists.

2. Open **PowerShell at the repository root**.

3. Run:
```powershell
Get-Content .\database_setup\mockbuster_roles.sql -Raw |

    docker exec -i pagila psql -v ON_ERROR_STOP=1 -U postgres -d pagila
```

`ON_ERROR_STOP=1` stops processing on a SQL error. The script's transaction protects its role and permission changes from partial application if an error occurs before `COMMIT`.

The script should create any missing roles, apply the baseline grants, and display verification results. It can be rerun without duplicate-role creation errors; however, it **does not reset or revoke previously granted privileges**.

## Configure the reporting-agent password

Do not commit database passwords to GitHub or hardcode them in the SQL script.

Open an interactive PostgreSQL session:
```powershell
docker exec -it pagila psql -U postgres -d pagila
```

Inside `psql`, set the password:
```text
\password reporting_agent
```

Enter and confirm a strong password, then exit:
```text
\q
```

Set the corresponding database credentials in the backend's local environment configuration. Use the environment variable names actually expected by your team's backend; consult the existing `.env.example`. Keep `.env` out of version control.

## Verify roles and permissions

Connect as `postgres`:
```powershell
docker exec -it pagila psql -U postgres -d pagila
```

Check role login settings:
```sql
SELECT rolname, rolcanlogin, rolinherit

FROM pg_roles

WHERE rolname IN (

    'manager', 'employee', 'analyst', 'admin_role', 'reporting_agent'

)

ORDER BY rolname;
```

Expected for newly created roles: only `reporting_agent` can log in; `reporting_agent` has `rolinherit = false`.

Check the specific reporting-table grants:
```sql
SELECT

    role_name,

    has_table_privilege(role_name, 'public.film', 'SELECT') AS film,

    has_table_privilege(role_name, 'public.category', 'SELECT') AS category,

    has_table_privilege(role_name, 'public.film_category', 'SELECT') AS film_category,

    has_table_privilege(role_name, 'public.actor', 'SELECT') AS actor,

    has_table_privilege(role_name, 'public.payment', 'SELECT') AS payment,

    has_table_privilege(role_name, 'public.rental', 'SELECT') AS rental

FROM (VALUES ('manager'), ('employee'), ('analyst'), ('admin_role')) AS roles(role_name);
```

For a fresh setup, Employee and Analyst should have `true` for the four reporting tables and ordinarily `false` for `payment` and `rental`. Manager should have SELECT on the existing public tables. Administrator privileges depend on your team's approved policy. Unexpected `true` values may indicate pre-existing grants or membership; investigate rather than assuming the script removed them.

## Test explicit role switching

To check the actual application database role, connect using the `reporting_agent` credentials. For example, use a TCP connection from the host with `psql` or your PostgreSQL client. A local connection inside the container may use different authentication rules and may not verify the password.

Run:
```sql
SELECT current_user, session_user;

SET ROLE employee;

SELECT current_user, session_user;

SELECT COUNT(*) FROM public.film;

RESET ROLE;

SET ROLE analyst;

SELECT COUNT(*) FROM public.category;

RESET ROLE;
```

Each permitted report should succeed. `current_user` should change to the selected business role after `SET ROLE`, while `session_user` remains `reporting_agent`.

For a negative authorization test, run the following in a separate transaction/session or after confirming the role switch:
```sql
SET ROLE employee;

SELECT COUNT(*) FROM public.payment;

RESET ROLE;
```

The `payment` query should fail **if** no other grants or inherited permissions allow access. In an interactive `psql` session, `RESET ROLE` can still be issued after the error. This is a database-permission test, not an application login test.

## Initialize the authentication database

Mockbuster uses **two separate database connections**:

- `reporting_agent` executes approved reporting queries after explicit role switching.
- `auth_service` reads application accounts from `auth.app_users` during login.

The authentication setup is separate from `mockbuster_roles.sql`. It creates the `auth` schema, `auth.app_users` table, and restricted `auth_service` login role. **It does not create the three demo accounts or set database passwords.**

### Run `mockbuster_auth.sql`

From the repository root in PowerShell, after Pagila has been initialized:
```powershell
Get-Content .\database_setup\mockbuster_auth.sql -Raw |
    docker exec -i pagila psql -v ON_ERROR_STOP=1 -U postgres -d pagila
```

The script should create the following table structure (matching the existing Mockbuster installation):

| Column | PostgreSQL type | Constraints/default |
| --- | --- | --- |
| `user_id` | `BIGINT` | Primary key; generated always as identity |
| `username` | `VARCHAR(100)` | Not null; unique |
| `password_hash` | `TEXT` | Not null |
| `app_role` | `VARCHAR(20)` | `manager`, `employee`, or `analyst` only |
| `is_active` | `BOOLEAN` | Not null; defaults to `TRUE` |
| `created_at` | `TIMESTAMPTZ` | Not null; defaults to current timestamp |

The script should also create `auth_service` as a login role, grant it database connection and `USAGE` on the `auth` schema, and grant SELECT only on the columns needed by `backend/auth.py`: `user_id`, `username`, `password_hash`, `app_role`, and `is_active`.

**Security:** Do not grant `reporting_agent` access to `auth.app_users`. Do not grant `auth_service` access to reporting tables. This setup is additive; it does not revoke existing excessive grants. `CREATE TABLE IF NOT EXISTS` does not reconcile a pre-existing incompatible table.

### Set the authentication service password

Open PostgreSQL as the administrator:
```powershell
docker exec -it pagila psql -U postgres -d pagila
```

Inside `psql`:
```text
\password auth_service
\q
```

Enter and confirm a strong password. Then set the following variables in the **local** `backend/.env` (alongside the reporting connection settings required by the application):
```dotenv
AUTH_DB_USER=auth_service
AUTH_DB_PASSWORD=YOUR_LOCAL_AUTH_SERVICE_PASSWORD
```

`backend/auth.py` also requires `DB_HOST`, `DB_PORT`, and `DB_NAME`. Ensure those match the local PostgreSQL connection. For example, if Docker maps host port `5432` to container port `5432`, set `DB_PORT=5432`. Do not commit `.env` files or actual passwords.

### Verify authentication setup

Connect as `postgres` and run:
```sql
SELECT to_regclass('auth.app_users') AS authentication_table;

SELECT rolname, rolcanlogin
FROM pg_roles
WHERE rolname = 'auth_service';

SELECT has_schema_privilege('auth_service', 'auth', 'USAGE') AS schema_access,
       has_column_privilege('auth_service', 'auth.app_users', 'username', 'SELECT') AS username_access,
       has_column_privilege('auth_service', 'auth.app_users', 'password_hash', 'SELECT') AS password_hash_access;
```

Expected: `auth.app_users` exists, `auth_service` can log in, and the displayed access checks return `true`. Test an actual authentication-service connection separately to confirm the password works.

## Create application demo accounts

**Database roles and application accounts are different.** The SQL scripts create PostgreSQL security roles and the authentication table; `backend/create_users.py` inserts application login records.

The existing script provisions:

| Username | Application role |
| --- | --- |
| `manager_demo` | `manager` |
| `employee_demo` | `employee` |
| `analyst_demo` | `analyst` |

There is **no administrator demo account** in the current script, and `backend/auth.py` accepts only the three application roles above.

### Run the account-creation script

After both SQL scripts have completed and the Python dependencies are installed, open PowerShell at the repository root with the project's virtual environment activated:
```powershell
python backend/create_users.py
```

The script prompts for the PostgreSQL administrator username (default `postgres`) and password, then asks you to choose and confirm a password for each demo account. Passwords are hashed by `hash_password()` before insertion into `auth.app_users`; the script does not print the passwords.

`backend/create_users.py` loads `backend/.env` and defaults to `DB_HOST=127.0.0.1`, `DB_PORT=5433`, and `DB_NAME=pagila` when these values are absent. **Check your Docker host port mapping**; a `5432:5432` mapping requires `DB_PORT=5432`.

The script uses `ON CONFLICT (username) DO NOTHING`. Existing accounts are not overwritten, and rerunning the script **does not reset their passwords**. Each teammate with a separate local database should run it once unless the demo accounts are already present.

### Verify the application accounts

As `postgres`, run:
```sql
SELECT username, app_role, is_active
FROM auth.app_users
WHERE username IN ('manager_demo', 'employee_demo', 'analyst_demo')
ORDER BY username;
```

You should see three active accounts. Do not print or share the `password_hash` column. Start FastAPI and the chatbot, then sign in as each demo user to confirm the login path and reporting permissions work.

### Troubleshooting application authentication

| Symptom | Check |
| --- | --- |
| `relation "auth.app_users" does not exist` | Run `mockbuster_auth.sql` after the Pagila database is ready. |
| `role "auth_service" does not exist` | Confirm the authentication SQL script completed. |
| `permission denied for schema auth` or `app_users` | Verify `auth_service` schema usage and column SELECT grants. |
| `password authentication failed for user "auth_service"` | Check the password set with `\password auth_service` and `AUTH_DB_PASSWORD`. |
| `password authentication failed for user "postgres"` | Check the administrator credentials used by `create_users.py`. |
| `connection refused` | Verify Docker is running and `DB_PORT` matches the host port mapping. |
| `ModuleNotFoundError` for `password_utils` or `psycopg` | Run with the project virtual environment and install its requirements. |
| Account already exists | Expected: the script skips duplicates rather than changing passwords. |
| Demo login fails | Inspect FastAPI logs, `AUTH_DB_*` settings, and account `is_active` values. |

## Verify in Mockbuster AI

After starting the backend and chatbot using the repository's normal instructions, log in with each existing **application** test account and try:

| Account | Example prompt | Intended result |

| --- | --- | --- |

| Employee | `Show me Action movies` | Authorized film list |

| Employee | `Find actors named Johnny` | Authorized actor search |

| Employee | `Show total revenue by store` | Denied by current application policy |

| Analyst | `List all PG-13 Horror movies` | Authorized combined-filter search |

| Analyst | `Find actors named Johnny` | Authorized actor search |

| Analyst | `Show total revenue by store` | Denied by current application policy |

| Manager | `Show me Action movies` | Authorized film list |

These expectations reflect the capabilities tested in development. Confirm the final role policy in the backend's `REPORT_PERMISSIONS` mapping. The application must authenticate users and map them to the appropriate PostgreSQL business roles; use `backend/create_users.py` as described above.

## Fresh database installations

For a teammate starting from scratch, use this order:

1. Clone the repository and configure the existing Pagila Docker environment as documented in the main project README.
2. Start PostgreSQL and wait for the Pagila schema and data initialization to finish.
3. Run `database_setup/mockbuster_roles.sql` to create the reporting roles and baseline privileges.
4. Run `database_setup/mockbuster_auth.sql` to create the authentication schema, table, and `auth_service` role.
5. Set passwords for **both** `reporting_agent` and `auth_service` using `\password` in `psql`.
6. Configure `backend/.env` with the correct host, port, database, reporting connection credentials, and `AUTH_DB_USER` / `AUTH_DB_PASSWORD`.
7. Activate the Python environment, install dependencies, and run `python backend/create_users.py` to create the three demo application accounts.
8. Verify roles, table privileges, account records, and role switching; start FastAPI and Gradio and test logins.

**Docker initialization caveat:** Scripts mounted into `/docker-entrypoint-initdb.d/` run only when PostgreSQL initializes an **empty** data directory. Adding SQL files later does not execute them against an existing database volume. To automate fresh setup, integrate the scripts after Pagila tables are created and in dependency order. Do not delete existing volumes merely to rerun setup; doing so can destroy local data.

## Troubleshooting

| Symptom | Likely cause / next action |

| --- | --- |

| `role "employee" does not exist` | The setup script did not run or stopped early; check output and role list. |

| `permission denied for table category` | The active role lacks SELECT; verify grants with `has_table_privilege`. |

| `permission denied for table film_actor` | That report requires additional authorized table/view access; review the reporting SQL before granting. |

| `permission denied to set role` | Verify PostgreSQL version and `reporting_agent` membership / `SET TRUE` options. |

| `password authentication failed` | Check `reporting_agent` password and the backend's environment settings. |

| `Unable to communicate with the Mockbuster backend` | Check FastAPI logs for the underlying exception; the frontend message alone does not identify the cause. |

| A supposedly restricted table is readable | Inspect existing grants, `PUBLIC` privileges, and role memberships. Re-running this additive script will not revoke access. |

## Customer Data Masking Migration

After setting up the Pagila database and creating the required database roles, apply the customer data masking migration.

Ensure Docker Desktop is running and the Pagila container is started.

From the repository root, execute the following PowerShell command:

```powershell
Get-Content -Raw .\pagila\migrations\customer_data_masking.sql | docker exec -i pagila psql -U postgres -d pagila -v ON_ERROR_STOP=1
```

This migration implements:

- Role-specific customer reporting views.
- Partial email masking for employees and analysts.
- Full email visibility for managers.
- Partial phone number masking for all business roles.
- Exclusion of customer street addresses and postal codes.
- Restrictions on unauthorized access to raw customer information.

The migration can be applied to an existing Pagila database without deleting its data or rebuilding the Docker container.

After applying the migration, restart the application and verify customer reporting functionality for each business role.

## Database Security Migrations

The project implements sensitive data masking and data minimization through PostgreSQL views, role-based permissions, and column-level access restrictions.

After initializing the Pagila database and configuring the required database roles and existing reporting views, execute the following migrations in order from the repository root using PowerShell.

### 1. Sensitive Data Masking

```powershell
Get-Content -Raw .\pagila\migrations\customer_data_masking.sql |
    docker exec -i pagila psql -U postgres -d pagila -v ON_ERROR_STOP=1
```

### 2. Data Minimization

```powershell
Get-Content -Raw .\pagila\migrations\data_minimization.sql |
    docker exec -i pagila psql -U postgres -d pagila -v ON_ERROR_STOP=1
```

These migrations restrict access to sensitive information, remove unnecessary database permissions, and limit reporting access to approved tables, views, and columns.

Verify that each migration completes successfully before launching the application. Existing database volumes do not need to be deleted.

## Least Privilege

The application enforces the principle of least privilege through restricted PostgreSQL roles, explicit role switching, and read-only transactions.

### Security Controls

- Dedicated `reporting_agent` account with no automatic inheritance of business role privileges.
- Role-based access control for Manager, Employee, and Analyst.
- Read-only transactions and predefined, parameterized SQL queries.
- Restricted INSERT, UPDATE, DELETE, and TRUNCATE operations.
- Restricted schema modification and temporary table creation.
- Restricted execution of privileged functions, including `rewards_report`.
- Separation of authentication and reporting database permissions.
- Five-second database connection and SQL statement timeouts.

### Database Migration

After applying the sensitive data masking and data minimization migrations, execute the following from the repository root:

```powershell
Get-Content -Raw .\pagila\migrations\least_privilege.sql |
    docker exec -i pagila psql -U postgres -d pagila -v ON_ERROR_STOP=1
```

### Validation

Database permission audits, adversarial testing, and application regression testing confirmed that unauthorized operations were blocked in the tested scenarios while legitimate authentication and reporting functionality remained operational.

## Applying Operational Security Updates

Team members with an existing local Mockbuster installation must complete the following steps to apply the latest operational security controls.

### 1. Update the local repository

Stop the running FastAPI application.

Open GitHub Desktop, fetch the latest changes, and pull the updated project branch containing the operational security controls.

### 2. Start Docker Desktop

Ensure Docker Desktop is running and configured to use Linux containers.

### 3. Apply Docker resource restrictions

Open PowerShell from the repository root and execute:

```powershell
docker compose -f .\pagila\docker-compose.yml config --quiet
docker compose -f .\pagila\docker-compose.yml up -d
```

Do not delete the existing database volume.

### 4. Apply database migrations

The existing PostgreSQL database must contain the required application roles, schemas, and reporting views.

Execute the operational security migrations:

```powershell
Get-Content -Raw .\pagila\migrations\query_complexity.sql | docker exec -i pagila psql -U postgres -d pagila -v ON_ERROR_STOP=1
```

```powershell
Get-Content -Raw .\pagila\migrations\connection_limits.sql | docker exec -i pagila psql -U postgres -d pagila -v ON_ERROR_STOP=1
```

These migrations must be applied manually to existing database installations.

### 5. Verify Docker resource restrictions

```powershell
docker stats --no-stream
```

Expected memory limits:

- PostgreSQL: 1 GiB
- pgAdmin: 512 MiB

Verify database availability:

```powershell
docker exec pagila pg_isready -U postgres -d pagila
```

### 6. Update Python dependencies

Activate the project's virtual environment and execute:

```powershell
python -m pip install -r requirements.txt
```

Ensure the required database credentials, API credentials, and session secret are configured locally. Do not commit private credentials to GitHub.

### 7. Launch Mockbuster

From the repository root, execute:

```powershell
python -m uvicorn backend.main:app
```

Navigate to:

http://127.0.0.1:8000

Log in using an authorized application account and verify that normal reporting operations remain functional.

## Logging and Auditability

Mockbuster AI implements structured audit logging to monitor reporting activity, security violations, and operational failures.

### Logged Activity

- Successful and failed authentication attempts
- User logout
- Selected reporting capabilities
- Successful and denied reporting requests
- Suspicious user activity
- Pagination requests
- Database errors
- Rate limit violations
- Concurrency limit violations

### Suspicious Activity Monitoring

The application identifies potentially unsafe requests involving schema exploration, prompt injection, unauthorized database modification, credential discovery, and access control bypass.

Detection is pattern-based and supplements existing authorization controls.

### Audit Log Configuration

| Setting | Value |
|---|---|
| Location | `backend/logs/audit.jsonl` |
| Format | JSONL |
| Maximum file size | 5 MiB |
| Backup files | 5 |
| Timestamp | UTC |

Audit logs are automatically created by the application and excluded from Git version control.

### Viewing Audit Logs

From the repository root in PowerShell:

```powershell
Get-Content .\backend\logs\audit.jsonl -Tail 35 |
ForEach-Object { $_ | ConvertFrom-Json } |
Format-Table event, user, role, capability, reason, outcome -AutoSize
```

No additional dependencies or database migrations are required for the logging enhancements.

The current implementation uses local, rotating audit files and is intended for a single-instance proof-of-concept deployment.

## Prompt Injection Protection

Mockbuster AI implements layered protections against direct and indirect prompt injection.

### Direct Prompt Injection

- User messages are treated as untrusted input.
- Administrator impersonation and fabricated authorization are not accepted as permission changes.
- The AI agent is restricted to predefined reporting capabilities.
- Backend authorization independently validates reporting permissions.
- Arbitrary AI-generated SQL execution is prohibited.

### Indirect Prompt Injection

- Retrieved database records are treated as untrusted data.
- The explanation model is instructed to ignore commands embedded in database content.
- Retrieved content cannot grant additional permissions or reporting capabilities.
- Selected reporting operations use deterministic Python formatting.

### Security Monitoring

Potential prompt injection attempts are classified and recorded in structured audit logs.

### Validation

Targeted testing successfully demonstrated resistance to administrator impersonation, system prompt disclosure, and malicious instructions embedded in synthetic reporting results. Normal reporting functionality was also verified.

These protections reduce prompt injection risk but do not guarantee complete immunity. Backend authorization and database permissions remain the primary security enforcement mechanisms.

No additional dependencies or database migrations are required for these enhancements.

## Security Monitoring Dashboard

Mockbuster AI includes a standalone security monitoring dashboard built with Streamlit. The dashboard reads existing structured audit logs from `backend/logs/audit.jsonl` and its rotated log files.

### Features

- Total recorded audit events.
- Successful and denied reporting operations.
- Suspicious activity and threat categories.
- Rate limiting and concurrency violations.
- Activity visualization by event type, role, and date.
- Recent audit events with interactive filtering.

### Launch Instructions

Activate the project's virtual environment and install the required dependencies:

```powershell
python -m pip install -r requirements.txt
```

From the project root, launch the dashboard:

```powershell
python -m streamlit run monitoring/dashboard.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
```

Access the dashboard at http://127.0.0.1:8501.

Select **Refresh Dashboard** to display newly recorded audit events. Press `Ctrl+C` in the terminal to shut down the dashboard.

### Service Ports

| Service | Host Port |
|---|---|
| FastAPI and Gradio | 8000 |
| PostgreSQL | 5433 |
| pgAdmin | 5050 |
| Streamlit Monitoring | 8501 |

### Security and Operational Considerations

The dashboard operates independently of the main application and reads audit logs without modifying them. It does not require direct database access or an AI API connection.

The dashboard is intended for local administrative monitoring and proof-of-concept demonstrations. It uses manual refresh and does not implement separate authentication or automated security alerts.

## Security and maintenance notes

- The AI must select **predefined, parameterized reporting queries**; it must not generate or execute arbitrary SQL.

- Application RBAC (`REPORT_PERMISSIONS`) and PostgreSQL privileges are **independent layers**; both must be tested.

- `reporting_agent` must use explicit role switching and avoid automatic inheritance of business-role privileges.

- `GRANT SELECT` permits reads through that database role beyond the chatbot unless access is otherwise constrained. For stronger least privilege, use narrowly scoped reporting views and avoid granting unnecessary base-table access.

- The role setup is **additive**, not a complete migration of existing installations. Existing roles may have permissions that this script does not revoke.

- The baseline `admin_role` is a placeholder until your team defines and approves its actual database privileges.

- Keep SQL scripts, the backend's reporting functions, and the documented role-access matrix in sync. Commit changes to GitHub and have teammates pull them before applying database updates.
