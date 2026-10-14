# safe-ai-data-architecture
Capstone focusing on creating safe data architecture for controlled access from AI. Includes reporting, monitoring, auditing, governance and testing of unsafe AI behaviors

Windows Setup Instructions: 
    1. Install and start Docker Desktop
        Install Docker Desktop and GitHub Desktop, then open Docker Desktop and wait until its engine is running. Use Linux containers for this project.
    2. Clone the team repository
        1. In Github Desktop:
            Sign in with the Github account that has access to the private repository 
        2. Select File -> Clone repository -> URL
        3. Enter:
            https://github.com/safe-AI-architecture-capstone/safe-ai-data-architecture
        4. Chooose a local folder and click Clone
        5. Select Repository -> Show in Explorer
        6. Open the pagila folder
    3. Create .env
        Open Notepad and enter:
            POSTGRES_PASSWORD=YOUR_DATABASE_PASSWORD
            PGADMIN_DEFAULT_PASSWORD=YOUR_PGADMIN_PASSWORD
        Replace the placeholders with passwords you choose. These are two separate accounts.
        Choose File -> Save As:
            Location: the pagila folder, beside docker-compose.yml
            Save as type: All Files (.)
            Filename: .env
            Make sure .env, not .env.txt
    4. Create the pgAdmin database password file
        Open another notepad window and enter:
            pagila:5432:postgres:postgres:YOUR_DATABASE_PASSWORD
        Replacing YOUR_DATABASE_PASSWORD with the password you entered in .env
        Save it with:
            Location: pagila/pgadmin
            Save as type: All Files (.)
            Filename: pgadmin_pass
        Keep .env and pgadmin_pass local. Do not commit them to GitHub.
    5. Open Powershell in the Pagila folder
            Search for powershell on Windows and run as Administrator
            Change directory (cd) to the address of the pagila folder in your local repository (The address should be take you to the actual pagila folder)
            Check the configuration:
                docker compose config --quiet
                If you only see a warning that version is obsolete, you can continue
    6. Build and start the containers
        Run:
            docker compose up -d --build
        Then run:
            docker compose ps
            docker compose logs --tail 50 pagila 
        Both containers should be running, wait for PostgreSQL's log to report "database system is ready to accept connections"
    7. Verify the sample database
        Run:
            docker compose exec -T pagila psql -U postgres -d pagila -c "SELECT COUNT(*) AS film_count FROM public.film;"
        Then list the tables:
            docker compose exec -T pagila psql -U postgres -d pagila -c "\dt public.*"
    8. Open pgAdmin
        Visit http://localhost:5050
        Log in with:
            Email: admin@admin.com
            Password: the PGADMIN_DEFAULT_PASSWORD you chose
        Expand Servers → pagila → Databases → pagila → Schemas → public → Tables. If prompted for the database password, enter your POSTGRES_PASSWORD.
    9. Stop and restart later
        Stop the containers:
            docker compose stop
        Start the containers: 
            docker compose start
        DO NOT RUN docker compose down -v UNLESS YOU INTEND TO DELETE YOUR LOCAL DATABASE 
    
    Each teammate has an independent local database. Roles and permissions created manually on your computer will need separate SQL setup instructions before teammates can reproduce them.