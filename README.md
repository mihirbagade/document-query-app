# Document Query

**Ask your documents a question and get an answer that shows where it came from. Then research what
your documents don't cover, turn it into a plan, and track it to done.**

![React](https://img.shields.io/badge/React-19-61dafb?logo=react&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-async-009688?logo=fastapi&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-8.4-4479a1?logo=mysql&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-agent-1c3c3c)
![Claude](https://img.shields.io/badge/Claude-citations%20%2B%20web%20search-d97757)

![Dashboard](docs/screenshots/web-dashboard.png)

## Why it is useful

Finding one answer in a long document usually means reading all of it, and answers from a chatbot
are hard to trust when you cannot see their source. Document Query keeps every answer tied to the
exact passage or web page it came from, and turns advice into steps you can track.

```mermaid
flowchart LR
  A["📄 Upload<br/>PDF, Word, text"] --> B["🔎 Ask<br/>in plain words"]
  B --> C["✅ Answer with sources<br/>every claim cited"]
  B --> D["🌐 Research<br/>current facts from the web"]
  C --> E["🗺️ Plan<br/>drafted for you"]
  D --> E
  E --> F["👍 You approve"]
  F --> G["📈 Track tasks<br/>to done"]
```

| Who | Real situation | What the app does |
| --- | --- | --- |
| **Students** | Course handbooks, syllabi and admission rules spread over many PDFs | Answers "What do I need to pass this module?" with the page it came from, and drafts a study plan sized to their free hours |
| **Job seekers** | A CV, job descriptions and unclear next steps | Researches which certifications or skills are worth it, citing official pages, and turns that into a week-by-week plan |
| **Employees** | HR policies, contracts and handbooks nobody reads end to end | "How much notice do I need to give?" answered in seconds, with the clause to check |
| **Career changers** | Too much advice and no order to follow it in | A short, approved plan with due dates and a progress bar, instead of a list of bookmarks |

What makes it different from a general chatbot:

- **Answers you can check.** Citations come from the AI service itself and point at real passages, so
  sources cannot be made up. If your documents don't say, it says so.
- **Your files stay yours.** Documents are embedded on your own machine, and each account sees only its
  own data.
- **Nothing happens without you.** The assistant can only *propose* a plan. It is saved only when you
  press **Approve**.
- **Costs stay in check.** Each user has a daily budget for AI requests, tokens and web searches.

## Screenshots

> These use a demo account with sample documents, and the AI answers shown are scripted demo answers.

| Search with an AI answer and sources | Assistant researching the web |
| --- | --- |
| ![Search](docs/screenshots/web-search.png) | ![Research](docs/screenshots/web-assistant-research.png) |
| **A plan waiting for approval** | **Plans and progress** |
| ![Plan proposal](docs/screenshots/web-assistant-plan.png) | ![Plans](docs/screenshots/web-plans.png) |

**On a phone** (dashboard, assistant, plans):

![Mobile](docs/screenshots/mobile.png)

<details>
<summary>Sign-in screen</summary>

![Sign in](docs/screenshots/web-sign-in.png)

</details>

## Features

- **Search as you type** across PDF, Word, text and Markdown files, with matching words highlighted.
- **Ask AI:** a written answer where every claim links to its passage.
- **Assistant** that decides by itself whether to use your documents, search the web, draft a plan,
  answer generally, or ask you a clarifying question, and remembers the conversation.
- **Web research** limited to a few searches per question, citing the pages it used.
- **Profile** (goal, field, stage, location, hours a week) so advice and plans fit you.
- **Plans and tasks** with due dates, progress and a dashboard of what is next.
- **Activity log** of what the assistant did, which tools it used and the tokens it spent.
- Works on phones and tablets as well as desktops.

| Layer | Used for |
| --- | --- |
| React | The interface: upload, search, chat, plans, dashboard |
| FastAPI | Async API, background file processing, streaming replies |
| Pydantic | Validating every request and response |
| MySQL | Documents, passages, vectors, conversations, plans |
| fastembed | Local embeddings for search by meaning |
| Claude | Answers with citations, web research, plan drafts |
| LangGraph | The assistant's steps: route, retrieve or research, answer |

## Set it up on your machine

### 1. Install the tools

| Tool | Version | Windows | macOS |
| --- | --- | --- | --- |
| Python | 3.12 or newer | `winget install Python.Python.3.13` | `brew install python` |
| Node.js | 22.12 or newer | `winget install OpenJS.NodeJS.LTS` | `brew install node` |
| MySQL Server | 8.0 or newer | `winget install Oracle.MySQL` | `brew install mysql` |
| Git | any | `winget install Git.Git` | `brew install git` |

After installing MySQL on Windows, run the **MySQL Configurator** it opens (or
`"C:\Program Files\MySQL\MySQL Server 8.4\bin\mysql_configurator.exe"`): keep port 3306, choose a
root password and keep it as a Windows service.

### 2. Get the code

```powershell
git clone https://github.com/mihirbagade/document-query-app.git
cd document-query-app
```

### 3. Set up the backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate            # macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
copy .env.example .env            # macOS/Linux: cp .env.example .env
```

Open `backend/.env` and fill in:

| Setting | What to put |
| --- | --- |
| `DB_PASSWORD` | Your MySQL root password |
| `JWT_SECRET` | A long random value: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ANTHROPIC_API_KEY` | *Optional.* A key from the [Claude Console](https://platform.claude.com) for AI answers. Billed per use |

### 4. Create the database

```powershell
alembic upgrade head
```

This creates the `document_query` database and all tables. Run it again after every update; back up
first if you have data (`mysqldump -u root -p --result-file=backup.sql document_query`).

### 5. Start the app (two terminals)

```powershell
# Terminal 1, in backend/
uvicorn app.main:app --reload

# Terminal 2, in frontend/
npm install          # first time only
npm run dev          # PowerShell blocks npm? use npm.cmd run dev
```

Open **http://localhost:5173** and create an account. The first start downloads the embedding model
(about 130 MB). API documentation is at http://127.0.0.1:8000/docs.

To try it on a phone on the same Wi-Fi, run `npm run dev:mobile` instead and open the **Network**
address it prints. Anyone on that network can open the app while it runs.

### Without an AI key

Upload, search, plans, tasks and the dashboard all work. **Ask AI** and the **Assistant** explain that
AI is not set up until you add `ANTHROPIC_API_KEY` and restart the backend.

### Troubleshooting

| You see | Fix |
| --- | --- |
| Backend stops with "schema is at … but the code needs …" | Run `alembic upgrade head` in `backend/` |
| `Can't connect to MySQL server` | Start the MySQL service |
| `Access denied for user 'root'` | Check `DB_PASSWORD` in `backend/.env` |
| "Can't reach the server" in the browser | The backend is not running |
| `npm` is blocked by PowerShell | Use `npm.cmd` |
| "Too many attempts" when signing in | Five wrong passwords lock the account for 15 minutes |

## How it works

```mermaid
flowchart LR
  UI[React app] -->|cookie session, JSON, live updates| API[FastAPI]
  API --> DB[(MySQL)]
  API --> Emb[Local embeddings]
  API --> Agent[LangGraph assistant]
  Agent --> Claude[Claude: answers, citations, web search]
  Agent --> Emb
```

1. **Upload.** Files are checked, read in the background, split into short passages and embedded locally.
2. **Search.** Keyword search (MySQL full-text) and search by meaning (embeddings) are merged, so
   "holiday" also finds "paid leave".
3. **Answer.** The best passages go to Claude with citations turned on; the app maps each citation
   back to its passage.
4. **Assistant.** A LangGraph graph routes each message to your documents, the web, a plan draft, a
   general answer or a clarifying question, and streams each step to the browser.
5. **Plans.** A drafted plan waits as a proposal. Only your approval creates the plan and its tasks.

More detail, diagrams and design decisions: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Security

- **Sessions** are an HttpOnly, SameSite=Strict cookie, so page scripts cannot read them and other
  sites cannot use them. API clients can send `Authorization: Bearer <token>` instead. Set
  `COOKIE_SECURE=true` when serving over https.
- **Passwords** are hashed with Argon2. Five wrong passwords for one account from one address block it
  for 15 minutes, and sign-ups are limited to 10 an hour per address. These limits live in one
  process; several servers would need a shared store such as Redis.
- **AI budget:** each user has a daily limit of requests, tokens and web searches (`AI_DAILY_*` in
  `.env`, resets at midnight UTC). Requests over the limit get `429` before any paid call.
- **Isolation:** every document, search, conversation, plan, task, approval and usage query is scoped
  to the signed-in user, and other people's ids answer `404`.
- **Untrusted text:** documents, web pages, file names and profile fields are sent as data, never as
  instructions. The assistant's only tool is web search (capped, optionally limited to listed sites).
  It cannot run SQL, code or shell commands, and it cannot write data on its own.
- API responses carry `nosniff`, `X-Frame-Options`, a locked-down CSP and `no-store`.
- Dependencies checked with `pip-audit` and `npm audit`: no known vulnerabilities.

## Project structure

```
backend/
  app/
    main.py          App setup, startup, security headers
    config.py        Settings from .env
    database.py      Engine, sessions, schema version check
    models.py        Tables (changed only through migrations)
    auth.py          Passwords, tokens, cookie or Bearer sign-in
    schemas.py       Request and response models
    exceptions.py    Error types and handlers
    routers/         HTTP endpoints
    services/        Extraction, search, retrieval, answers, plans, usage limits
    agent/           The LangGraph assistant: graph, steps, prompts, state
  migrations/        Alembic migrations
  tests/             Unit tests
frontend/
  src/
    api.js           Calls to the backend
    hooks/           Sign-in, documents, search, chat, plans, activity
    components/      UI
docs/                Architecture notes and screenshots
postman/             Endpoint tests and a sample document
```

## API

| Method | Path | Description |
| --- | --- | --- |
| GET | `/api/health` | Check the API and database |
| POST | `/api/auth/register`, `/api/auth/login` | Create an account or sign in |
| POST | `/api/auth/logout` | Sign out |
| GET | `/api/auth/me` | The signed-in user |
| POST, GET | `/api/documents` | Upload a file (form field `file`), list documents |
| GET, DELETE | `/api/documents/{id}` | One document and its status, or delete it |
| POST | `/api/query` | Keyword search as you type |
| POST | `/api/ask` | AI answer with sources |
| POST | `/api/chat` | Message the assistant; streams server-sent events |
| GET, DELETE | `/api/conversations`, `/api/conversations/{id}` | Conversation history |
| GET | `/api/activity`, `/api/usage` | Assistant runs, and today's AI use |
| GET, PUT | `/api/profile` | Your goal, field, stage, location and weekly hours |
| POST | `/api/approvals/{id}/approve`, `/reject` | Decide on a proposed plan |
| GET, DELETE | `/api/plans`, `/api/plans/{id}` | Plans with progress |
| GET, POST, PATCH, DELETE | `/api/tasks`, `/api/tasks/{id}` | Tasks |

Everything except health and sign-in needs a session. Every error has the same shape:

```json
{ "error": { "code": "document_not_found", "message": "Document 12 does not exist.", "details": [] } }
```

## Testing

```powershell
cd backend
pytest                              # unit tests
pip-audit -r requirements.txt       # known vulnerabilities
```

Endpoints: import `postman/document-query.postman_collection.json` into Postman, choose
`postman/sample-handbook.txt` as the file in **Upload document**, and run the collection, or run
`npx newman run document-query.postman_collection.json` in `postman/` with the API running. Each run
creates two throwaway accounts; sign-ups are limited to 10 an hour, so restart the API if you run it
many times.

---

Created by **Mihir Rajesh Bagade** · © 2026 Mihir Rajesh Bagade. All rights reserved.
