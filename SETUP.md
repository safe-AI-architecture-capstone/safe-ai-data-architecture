# Mockbuster AI — Local Setup Guide

This guide describes a fresh Windows deployment of the Safe AI Data Architecture capstone. See [README.md](README.md) for project objectives and security architecture.

> Use sample data only. This is a local proof of concept. Do not expose its services to the internet or use real production credentials or records.

## 1. Prerequisites

Install [Docker Desktop](https://www.docker.com/products/docker-desktop/) with Linux containers, [GitHub Desktop](https://desktop.github.com/) or Git, and [Python](https://www.python.org/downloads/) (Python 3.13.2 was used during development). [VS Code](https://code.visualstudio.com/) is optional.

Start Docker Desktop. Verify PowerShell can run:

```powershell
docker version
docker compose version
py --version
```

The included Dockerfile uses PostgreSQL 18 with pg_partman and pgvector. Allow sufficient memory and disk space for Docker and Python dependencies.

## 2. Clone the repository

In GitHub Desktop, sign in with an authorized account, select **File → Clone repository → URL**, and enter:

```text
https://github.com/safe-AI-architecture-capstone/safe-ai-data-architecture
```

Choose a local directory and clone. Alternatively, use `git clone` with that URL. Open PowerShell at the repository root. All commands below assume this location unless stated otherwise.

## 3. Configure Docker credentials

For a fresh installation, copy the template:

```powershell
Copy-Item .\pagila\.env.example .\pagila\.env
notepad .\pagila\.env
```

Do not overwrite an existing `.env`. Replace the placeholders for `POSTGRES_PASSWORD`, `PGADMIN_DEFAULT_EMAIL` and `PGADMIN_DEFAULT_PASSWORD` with your own values. PostgreSQL and pgAdmin use separate credentials. Save as `.env`, not `.env.txt`.

## 4. Initialize Pagila

```powershell
docker compose --env-file .\pagila\.env -f .\pagila\docker-compose.yml config --quiet
docker compose --env-file .\pagila\.env -f .\pagila\docker-compose.yml up -d --build
docker compose --env-file .\pagila\.env -f .\pagila\docker-compose.yml ps
docker logs --tail 50 pagila
```

Wait for database initialization to finish and PostgreSQL to accept connections. Resolve initialization errors before proceeding.

```powershell
docker exec pagila pg_isready -U postgres -d pagila
docker exec pagila psql -U postgres -d pagila -c "SELECT COUNT(*) FROM public.film;"
```

Expected film count: 1000. If containers named `pagila` or `pgadmin4` already exist, investigate before proceeding; do not delete an existing database to resolve a naming conflict.

### Local service addresses

| Service | Address |
|---|---|
| PostgreSQL | `127.0.0.1:5433` |
| pgAdmin | http://127.0.0.1:5050 |
| Mockbuster login and chatbot | http://127.0.0.1:8000 |
| Monitoring dashboard | http://127.0.0.1:8501 |

The updated Compose configuration binds database and pgAdmin host ports to loopback. Existing containers must be recreated for updated bindings to take effect. pgAdmin connects to host `pagila`, port `5432` inside the Docker network; enter the configured PostgreSQL password when prompted. No pgAdmin password file is required.

## 5. Apply consolidated database security setup

Run this step once against a fresh initialized Pagila database. The setup intentionally rejects pre-existing application roles; it is not an in-place migration for older installations.

```powershell
docker cp .\database_setup pagila:/tmp/mockbuster-setup
docker exec -it pagila psql -U postgres -d pagila -v ON_ERROR_STOP=1 -f /tmp/mockbuster-setup/setup.sql
```

The entry point uses relative SQL includes, so copy the entire directory rather than piping only `setup.sql` into psql.

| File | Responsibility |
|---|---|
| `00_initialize_roles.sql` | Create roles and restrict baseline public privileges |
| `01_reporting_views.sql` | Create approved reporting and masking views |
| `02_manager.sql` | Manager grants |
| `03_employee.sql` | Employee grants |
| `04_analyst.sql` | Analyst grants |
| `05_reporting_agent.sql` | Explicit role membership and operational settings |
| `06_auth_service.sql` | Authentication schema, account table and restricted service grants |
| `setup.sql` | Execute the preceding files in one transaction |

Expected output includes `COMMIT` and `Mockbuster AI database setup complete.` An existing `rental_by_category` materialized view notice is expected on the tested Pagila version. If setup fails, investigate the error before rerunning; do not continue with partial configuration. If recopying into an existing container directory, avoid accidentally nesting the source directory.

Verify role attributes:

```powershell
docker exec pagila psql -U postgres -d pagila -c "SELECT rolname, rolcanlogin, rolinherit, rolsuper, rolconnlimit FROM pg_roles WHERE rolname IN ('manager','employee','analyst','reporting_agent','auth_service') ORDER BY rolname;"
```

| Role | Login | Inherit | Superuser | Connection limit |
|---|---|---|---|---|
| analyst | f | t | f | -1 |
| auth_service | t | f | f | 5 |
| employee | f | t | f | -1 |
| manager | f | t | f | -1 |
| reporting_agent | t | f | f | 5 |

No separate legacy role or migration scripts are needed for this fresh setup.

## 6. Set database service passwords

```powershell
docker exec -it pagila psql -U postgres -d pagila
```

At the psql prompt, run each command and enter a distinct strong password when prompted:

```text
\password reporting_agent
\password auth_service
\q
```

Do not store these passwords in SQL files. Verify each login using TCP:

```powershell
docker exec -it pagila psql -h 127.0.0.1 -U reporting_agent -d pagila -W
```

Run `SELECT session_user, current_user;` and confirm both identities are `reporting_agent`, then enter `\q`. Repeat with `auth_service`:

```powershell
docker exec -it pagila psql -h 127.0.0.1 -U auth_service -d pagila -W
```

Confirm both identities are `auth_service` and exit with `\q`.

## 7. Install Python dependencies

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

The commands in this guide use the virtual environment executable directly; activation is optional. If desired, activate it with `.\.venv\Scripts\Activate.ps1`. If PowerShell blocks activation, use the executable directly instead of changing system-wide policy.

## 8. Configure backend environment

Create a personal API key at [Groq Console](https://console.groq.com/keys). API access requires internet connectivity and is subject to provider usage limits.

For a fresh installation:

```powershell
Copy-Item .\backend\.env.example .\backend\.env
notepad .\backend\.env
```

Use the following settings, replacing all credential placeholders:

```dotenv
DB_HOST=127.0.0.1
DB_PORT=5433
DB_NAME=pagila
DB_USER=reporting_agent
DB_PASSWORD=YOUR_REPORTING_AGENT_PASSWORD
AUTH_DB_USER=auth_service
AUTH_DB_PASSWORD=YOUR_AUTH_SERVICE_PASSWORD
GROQ_API_KEY=YOUR_PERSONAL_GROQ_API_KEY
SESSION_SECRET=YOUR_RANDOM_SESSION_SECRET
```

Generate a random session secret locally:

```powershell
.\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(48))"
```

Copy the output into `SESSION_SECRET`. Keep both `.env` files private. Never use `postgres` as the backend reporting identity. The authentication service shares `DB_HOST`, `DB_PORT` and `DB_NAME` with reporting. Clear any stale conflicting environment variables from your shell before launching the application.

## 9. Create application login accounts

```powershell
.\.venv\Scripts\python.exe .\backend\create_users.py
```

Press Enter for the default administrator username `postgres`, enter the PostgreSQL administrator password from `pagila/.env`, then choose and confirm a password for each application account.

| Username | Application role |
|---|---|
| manager_demo | Manager |
| employee_demo | Employee |
| analyst_demo | Analyst |

The script hashes passwords before insertion. Existing usernames are skipped; rerunning the script does not reset passwords. No administrator chatbot account is created.

Verify accounts without displaying password hashes:

```powershell
docker exec pagila psql -U postgres -d pagila -c "SELECT username, app_role, is_active FROM auth.app_users ORDER BY username;"
```

Expect three active accounts on a fresh installation.

## 10. Launch Mockbuster AI

From the repository root:

```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 and sign in with a demo account. FastAPI serves the login page and mounted Gradio interface. Do not launch a separate Gradio server on port 7860. Leave the terminal running while using the application.

## 11. Verify functionality

| Account | Action | Expected result |
|---|---|---|
| manager_demo | Sign in | Chatbot loads |
| manager_demo | How many films are in the database? | 1,000 |
| manager_demo | Show customer 1 | Full email, masked phone |
| employee_demo | Show customer 1 | Masked email and phone |
| employee_demo | Show total store revenue | Denied |
| analyst_demo | What are the most rented films? | Authorized report |

Log out between accounts. These six smoke tests passed during isolated clean-deployment validation. They are not a replacement for comprehensive security testing.

## 12. Launch security monitoring

In a separate PowerShell terminal at the repository root:

```powershell
.\.venv\Scripts\python.exe -m streamlit run monitoring/dashboard.py --server.address 127.0.0.1 --server.port 8501 --browser.gatherUsageStats false
```

Open http://127.0.0.1:8501. Select **Refresh Dashboard** after generating application activity. The dashboard reads active and rotated JSONL audit files and does not require a separate database connection. It is intended for trusted local operators and has no independent authentication.

To inspect recent audit events:

```powershell
Get-Content .\backend\logs\audit.jsonl -Tail 35 |
    ForEach-Object { $_ | ConvertFrom-Json } |
    Format-Table event, user, role, capability, reason, outcome -AutoSize
```

The application creates logs as activity is recorded. Do not commit or publicly share logs containing account or operational information.

## 13. Shutdown and restart

Press Ctrl+C in the Uvicorn and Streamlit terminals. Closing the browser does not stop the servers.

Stop database services while preserving their data:

```powershell
docker compose --env-file .\pagila\.env -f .\pagila\docker-compose.yml stop
```

To resume:

```powershell
docker compose --env-file .\pagila\.env -f .\pagila\docker-compose.yml start
```

Then repeat the application and optional dashboard launch commands. Do not rerun the initial SQL setup or recreate accounts on every restart.

**Never run `docker compose down -v` against a database you want to preserve.** The volume contains the local database, roles and application accounts.

## 14. Existing installations and updates

The consolidated SQL entry point is designed for fresh databases. Existing installations should be backed up and reviewed for schema, role and permission compatibility before any migration. Do not remove an existing volume to apply a documentation update. Pulling Git changes does not synchronize local database contents or rerun Docker initialization scripts.

When applying updated Compose configuration, preserve the existing volume and verify the target project and credentials before running `up -d`. Changing `.env` alone does not change passwords stored in an initialized PostgreSQL database. Rotate previously exposed credentials rather than relying on `.gitignore` to remove them from Git history.

## 15. Troubleshooting

| Symptom | Resolution |
|---|---|
| Docker engine unavailable | Start Docker Desktop and wait for Linux containers to become available. |
| Port already in use | Identify the conflicting service; stop it only if appropriate. |
| Database connection refused | Check `docker ps`, `pg_isready` and host port 5433. |
| PostgreSQL password authentication failed | Check the actual database password and matching environment variable. |
| Missing role or `auth.app_users` | Confirm consolidated SQL setup completed against the correct database. |
| Existing role error during setup | Stop; this is not a fresh database. Review existing state instead of dropping roles. |
| Permission denied | Review the role policy and grants; do not grant broad privileges as a shortcut. |
| Demo account already exists | Expected; account provisioning skips duplicates. |
| Login fails | Check account credentials, active status, auth service settings and server logs. |
| Missing Python module | Install requirements using the project's virtual environment executable. |
| Groq authentication or usage error | Check personal API key, connectivity and provider limits. |
| HTTP 429 | Wait for the request limit window to reset; distinguish application limits from Groq limits. |
| HTTP 503 | Check concurrency limits and database availability. |
| Dashboard empty | Generate application activity and refresh; check the audit file path. |

## 16. Credential and collaboration checklist

```powershell
git check-ignore .\pagila\.env .\backend\.env .\backend\logs\audit.jsonl
git status --short
```

Confirm private files are ignored and not already tracked. Each teammate uses their own local database, application passwords and Groq key. Preserve upstream source notices and `pagila/LICENSE.txt`. Consult the project README for attributions.
