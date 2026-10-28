
## Mockbuster AI Chatbot Setup Instructions (Windows)

The Mockbuster AI chatbot provides a web-based interface for interacting with an AI reporting assistant. The chatbot uses the Groq Cloud API to generate AI responses without requiring a large language model to run locally.

The application consists of two components:

- **FastAPI Backend:** Communicates with the Groq API using an individual API key.
- **Gradio Frontend:** Provides the chatbot interface and sends user messages to the FastAPI backend.

### Application Architecture

The chatbot follows this communication flow:

1. The user enters a message in the Gradio chatbot.
2. Gradio sends the message to the local FastAPI backend.
3. FastAPI forwards the request to the Groq Cloud API.
4. Groq processes the request using a cloud-hosted language model.
5. FastAPI receives the generated response.
6. Gradio displays the response to the user.

**Gradio (Port 7860) → FastAPI (Port 8000) → Groq Cloud API**

Each team member runs their own local instance of the application and uses their own Groq API key.

**Current Development Status:** The chatbot can generate AI responses through Groq. PostgreSQL reporting, role-based authentication, and database access controls have not yet been integrated.

---

### 1. Install Python and Visual Studio Code

Install the following software if it is not already available:

- [Python](https://www.python.org/downloads/)
- [Visual Studio Code](https://code.visualstudio.com/)
- [GitHub Desktop](https://desktop.github.com/)

During Python installation, enable **Add Python to PATH** if the option is available.

Open PowerShell and verify Python is installed:

```powershell
py --version
```

Python 3.13.2 was used during initial development.

### 2. Get the Latest Repository Changes

In GitHub Desktop:

1. Open the `safe-ai-data-architecture` repository.
2. Select **Fetch origin**.
3. If new changes are available, select **Pull origin**.
4. Select **Repository → Open in Visual Studio Code**.

If the repository has not been cloned, follow the instructions in **Windows Setup Instructions → 2. Clone the team repository**.

### 3. Create a Groq Account and API Key

Each team member must create their own Groq API key.

1. Visit [Groq Console](https://console.groq.com/).
2. Create an account or sign in using Google.
3. Navigate to **API Keys**.
4. Select **Create API Key**.
5. Give the key a descriptive name, such as `mockbuster-dev`.
6. Copy the generated API key.

Groq offers a free API tier with usage limits suitable for initial chatbot testing.

**Important:** API keys are private credentials. Do not share API keys with other team members or commit them to GitHub.

### 4. Configure the Groq Environment File

Inside the repository, navigate to the `backend` folder.

Create a file named `.env` if one does not already exist.

Add the following line:

```dotenv
GROQ_API_KEY=YOUR_PERSONAL_GROQ_API_KEY
```

Replace `YOUR_PERSONAL_GROQ_API_KEY` with the key generated in the Groq Console.

Save the file.

The environment file should be located at:

```text
safe-ai-data-architecture/
├── backend/
│   ├── main.py
│   └── .env
├── front_end/
│   └── chatbot/
│       ├── app.py
│       └── custom.css
├── pagila/
├── requirements.txt
└── .gitignore
```

Make sure the filename is `.env`, not `.env.txt`.

The repository's `.gitignore` excludes `.env` files from Git tracking.

**Do not commit the `.env` file or expose the API key in screenshots, logs, or source code.**

### 5. Create a Python Virtual Environment

Open the repository in VS Code.

Select **Terminal → New Terminal**.

Ensure the terminal is open in the root `safe-ai-data-architecture` folder, where `requirements.txt` is located.

Create a virtual environment:

```powershell
py -m venv .venv
```

This creates a local Python virtual environment in the `.venv` folder.

Each team member must create their own virtual environment. The `.venv` folder is excluded from GitHub.

**Note:** Activating the virtual environment is optional. The following commands use its Python executable directly to avoid Windows PowerShell execution-policy restrictions.

### 6. Install the Required Python Packages

From the repository root, run:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

This installs the Python packages required for the chatbot, including:

- Gradio — chatbot interface
- FastAPI — backend API
- Uvicorn — FastAPI server
- Groq — cloud AI API integration
- python-dotenv — environment variable management
- Requests — communication between Gradio and FastAPI

The first installation may take several minutes.

Verify the Groq library is installed:

```powershell
.\.venv\Scripts\python.exe -m pip show groq
```

Verify Gradio is installed:

```powershell
.\.venv\Scripts\python.exe -m pip show gradio
```

Both commands should display package information.

### 7. Start the FastAPI Backend

Open a terminal in VS Code.

From the repository root, navigate to the backend directory:

```powershell
cd backend
```

Start the FastAPI server:

```powershell
..\.venv\Scripts\python.exe -m uvicorn main:app
```

A successful startup should display:

```text
INFO: Application startup complete.
INFO: Uvicorn running on http://127.0.0.1:8000
```

Leave this terminal running.

The FastAPI backend handles communication with the Groq API.

### 8. Test the Groq API Connection

Before launching the Gradio chatbot, verify that FastAPI can communicate with Groq.

Open a browser and navigate to:

http://127.0.0.1:8000/docs

This opens FastAPI's interactive API documentation.

1. Find the `POST /chat` endpoint.
2. Expand the endpoint.
3. Select **Try it out**.
4. Enter the following JSON:

```json
{
  "message": "Hello! Can you introduce yourself?"
}
```

5. Select **Execute**.

A successful request should return HTTP status `200` and a JSON response containing an AI-generated message.

Example:

```json
{
  "response": "Hello! I'm Mockbuster, your AI assistant."
}
```

The exact response will vary.

If the request succeeds, the FastAPI backend is successfully communicating with Groq.

**Note:** Opening `http://127.0.0.1:8000/` may return `404 Not Found`. This is normal because the application does not currently define a root endpoint. Use `/docs` to test the API.

### 9. Start the Gradio Chatbot

Keep the FastAPI backend running.

Open a **second terminal** in VS Code.

Ensure this terminal is in the repository root directory.

Run:

```powershell
.\.venv\Scripts\python.exe front_end/chatbot/app.py
```

Wait for the following message:

```text
Running on local URL: http://127.0.0.1:7860
```

The chatbot may automatically open in the default browser.

If it does not, manually navigate to:

http://127.0.0.1:7860

The **Mockbuster AI — Secure Business Reporting Assistant** interface should appear.

### 10. Test the Complete Chatbot

With both FastAPI and Gradio running, enter a message in the chatbot.

Example test messages:

- "Hello! What can you do?"
- "Explain what a database is."
- "What is role-based access control?"
- "What is the purpose of a secure AI proxy?"
- "How can organizations protect sensitive data?"

The chatbot should return a response generated by the Groq-hosted AI model.

This confirms that the complete communication flow is working:

**User → Gradio → FastAPI → Groq → FastAPI → Gradio → User**

**Current Limitation:** The AI does not yet have access to the Pagila PostgreSQL database. Questions about film rentals, revenue, or customer records will not return actual database information. The model may generate inaccurate answers if asked about data it cannot access.

Database reporting and security enforcement will be implemented in later development stages.

### 11. Stop and Restart the Application

Both the FastAPI backend and Gradio frontend must remain running while using the chatbot.

To stop the application:

1. Return to the FastAPI terminal and press **Ctrl + C**.
2. Return to the Gradio terminal and press **Ctrl + C**.

Closing the browser does not automatically stop either server.

To restart the application, open two terminals.

**Terminal 1 — FastAPI Backend**

From the repository root:

```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn main:app
```

**Terminal 2 — Gradio Chatbot**

From the repository root:

```powershell
.\.venv\Scripts\python.exe front_end/chatbot/app.py
```

Once both servers are running, open:

http://127.0.0.1:7860

### 12. Troubleshooting

| Problem | Possible Solution |
|---|---|
| `GROQ_API_KEY` missing | Verify that `backend/.env` contains the correct variable and API key. |
| `401 Unauthorized` from Groq | Verify the API key is valid. |
| `429 Too Many Requests` | Groq's API rate limit may have been reached. Wait before retrying. |
| `404 Not Found` on port 8000 | Open `/docs` rather than the root URL. |
| Gradio cannot connect to FastAPI | Verify the FastAPI server is running on port 8000. |
| `ModuleNotFoundError` | Verify the virtual environment and reinstall dependencies from `requirements.txt`. |
| Port already in use | Stop the previous server before starting another instance. |
| Chatbot does not respond | Check both terminal windows for errors. |

### 13. Security and Collaboration Guidelines

- Each team member should use their own Groq API key.
- Never commit `.env` files, passwords, or API keys to GitHub.
- Keep API keys in the FastAPI backend rather than frontend JavaScript.
- Review changes in GitHub Desktop before committing.
- Do not send sensitive production information to Groq.
- Do not give the AI direct PostgreSQL credentials.
- Authentication and database authorization must be enforced by the backend.
- All database reporting functions must eventually pass through the security proxy.

### 14. Current Development Status

**Implemented:**

- Gradio chatbot interface
- FastAPI backend
- Groq Cloud API integration
- AI-generated chatbot responses
- Communication between Gradio and FastAPI
- Environment-based API key configuration

**Future Development:**

- Integration with the Mockbuster login page
- User authentication
- Role-based access control (RBAC)
- Predefined PostgreSQL reporting functions
- AI report selection
- Query validation and filtering
- Audit logging and monitoring
- Rate limiting and adversarial security testing

The current implementation establishes the AI communication component required for future secure database reporting.

---

## Gradio and Groq Attribution

The chatbot interface is developed using [Gradio](https://www.gradio.app/), an open-source Python framework for building machine learning and AI applications.

The backend uses [FastAPI](https://fastapi.tiangolo.com/) for API communication.

AI responses are generated using the [Groq Cloud API](https://console.groq.com/).

For additional information:

- [Gradio Documentation](https://www.gradio.app/docs)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Groq Documentation](https://console.groq.com/docs)
```
