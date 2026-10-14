# Safe AI Data Architecture

Capstone project focused on creating safe data architecture for controlled AI access. The project includes reporting, monitoring, auditing, governance, and testing of unsafe AI behaviors.

## Windows Setup Instructions

### 1. Install and start Docker Desktop

Install **Docker Desktop** and **GitHub Desktop**.

Open Docker Desktop and wait until its engine is running. Use **Linux containers** for this project.

### 2. Clone the team repository

In GitHub Desktop:

1. Sign in with the GitHub account that has access to the private repository.
2. Select **File → Clone repository → URL**.
3. Enter the repository URL:

   ```text
   https://github.com/safe-AI-architecture-capstone/safe-ai-data-architecture
   ```

4. Choose a local folder and click **Clone**.
5. Select **Repository → Show in Explorer**.
6. Open the `pagila` folder.

### 3. Create your local `.env` file

Open Notepad and enter:

```dotenv
POSTGRES_PASSWORD=YOUR_DATABASE_PASSWORD
PGADMIN_DEFAULT_PASSWORD=YOUR_PGADMIN_PASSWORD
```

Replace the placeholders with passwords you choose. PostgreSQL and pgAdmin use separate accounts.

Select **File → Save As** and use these settings:

| Setting | Value |
|---|---|
| Location | The `pagila` folder, beside `docker-compose.yml` |
| Save as type | All Files (*.*) |
| Filename | `.env` |

Make sure the filename is `.env`, not `.env.txt`.

### 4. Create the pgAdmin database password file

Open another Notepad window and enter:

```text
pagila:5432:postgres:postgres:YOUR_DATABASE_PASSWORD
```

Replace `YOUR_DATABASE_PASSWORD` with the same value used for `POSTGRES_PASSWORD` in `.env`.

Select **File → Save As** and use these settings:

| Setting | Value |
|---|---|
| Location | The `pagila/pgadmin` folder |
| Save as type | All Files (*.*) |
| Filename | `pgadmin_pass` |

Make sure the filename is `pgadmin_pass`, not `pgadmin_pass.txt`.

> **Keep `.env` and `pgadmin_pass` local. Do not commit either file to GitHub.**

### 5. Open PowerShell in the Pagila folder

In File Explorer, open the `pagila` folder. Click the address bar, type `powershell`, and press **Enter**.

Administrator mode is normally unnecessary.

Check the configuration:

```powershell
docker compose config --quiet
```

If you only see a warning that `version` is obsolete, you can continue. If you receive an error, resolve it before starting the containers.

### 6. Build and start the containers

Run:

```powershell
docker compose up -d --build
```

The first build may take several minutes.

Check the container status and database logs:

```powershell
docker compose ps
docker compose logs --tail 50 pagila
```

Both containers should be running. Wait for PostgreSQL to report:

```text
database system is ready to accept connections
```

If the logs show initialization errors, resolve them before continuing.

### 7. Verify the sample database

Check that the film table contains sample data:

```powershell
docker compose exec -T pagila psql -U postgres -d pagila -c "SELECT COUNT(*) AS film_count FROM public.film;"
```

List the tables:

```powershell
docker compose exec -T pagila psql -U postgres -d pagila -c "\dt public.*"
```

A film count and table listing confirm that the database is accessible and contains sample data.

### 8. Open pgAdmin

Visit [http://localhost:5050](http://localhost:5050).

Log in using:

| Field | Value |
|---|---|
| Email | `admin@admin.com` |
| Password | The `PGADMIN_DEFAULT_PASSWORD` from your `.env` file |

Expand:

**Servers → pagila → Databases → pagila → Schemas → public → Tables**

If prompted for the database password, enter your `POSTGRES_PASSWORD`.

### 9. Stop and restart the containers

Run these commands from the `pagila` folder.

To stop:

```powershell
docker compose stop
```

To restart the existing containers:

```powershell
docker compose start
```

Ensure Docker Desktop is running before restarting the containers.

## Important Notes

- Each teammate runs an independent local database. Database changes do not automatically synchronize through GitHub.
- Roles and permissions created manually require separate SQL setup scripts so teammates can reproduce them.
- Initialization scripts run only when PostgreSQL starts with an empty database volume. Restarting an existing database does not rerun them.
- Changing passwords in `.env` does not automatically change passwords in an existing database.
- Keep `.env` and `pgadmin/pgadmin_pass` out of GitHub.
- If you already have containers named `pagila` or `pgadmin4` from another setup, resolve the naming conflict before starting this setup.

> **Do not run `docker compose down -v` unless you intend to delete your local database volume.**

## Attribution

This database setup uses [Pagila by devrimgunduz](https://github.com/devrimgunduz/pagila).

The original license is included in [`pagila/LICENSE.txt`](pagila/LICENSE.txt).
