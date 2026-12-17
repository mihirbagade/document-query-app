# Document Query Application

Finding one answer in a document usually means reading through all of it. This app lets you
upload documents, ask a question, and see the closest passages update as you type.

| Layer      | Used for                                              |
| ---------- | ----------------------------------------------------- |
| React      | Uploading documents, sending queries, showing results |
| FastAPI    | Async request handling, background file processing    |
| Pydantic   | Validating requests, shaping responses                |
| MySQL      | Storing documents and full-text search                |

Supported files: PDF, DOCX, TXT and Markdown, up to 10 MB.

## Setup

You need Python 3.12+, Node 22.12+ and MySQL 8.0+.

### Backend

```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
copy .env.example .env
```

Set `DB_USER` and `DB_PASSWORD` in `.env`, then start the API:

```powershell
uvicorn app.main:app --reload
```

The database and tables are created on first start. API docs are at
http://127.0.0.1:8000/docs.

### Frontend

In a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Vite forwards `/api` to port 8000; set `API_URL` to change that.

To try it on a phone, run `npm run dev:mobile` instead and open the **Network** address it prints.
The phone must be on the same Wi-Fi. Anyone on that network can open the app while it runs.

## Project structure

```
backend/
  app/
    main.py          App setup and startup
    config.py        Settings from .env
    database.py      Engine, sessions, first-run setup
    models.py        Tables
    schemas.py       Request and response models
    exceptions.py    Error types and handlers
    routers/         HTTP endpoints
    services/        Upload, text extraction and search logic
  tests/             Unit tests
frontend/
  src/
    api.js           Calls to the backend
    hooks/           Document and query state
    components/      UI
postman/             Endpoint tests and a sample document
```

## API

| Method | Path                  | Description                                 |
| ------ | --------------------- | ------------------------------------------- |
| GET    | `/api/health`         | Check the API and database                  |
| POST   | `/api/documents`      | Upload a file (form field `file`)           |
| GET    | `/api/documents`      | List documents                              |
| GET    | `/api/documents/{id}` | Get one document and its processing status  |
| DELETE | `/api/documents/{id}` | Delete a document                           |
| POST   | `/api/query`          | Search: `question`, `document_ids`, `limit` |

Every error has the same shape:

```json
{
  "error": {
    "code": "document_not_found",
    "message": "Document 12 does not exist.",
    "details": []
  }
}
```

## How it works

1. An upload is checked, saved as `processing` and answered with `202` straight away.
2. A background task extracts the text in a worker thread, splits it into short passages and
   stores them. The document becomes `ready`, or `failed` with a reason.
3. A query is reduced to its meaningful words. MySQL's full-text index finds candidate passages,
   and the API ranks them by how many of those words they contain, giving rarer words more weight.
4. The best sentence of each passage is returned with the matching words marked.

Search matches words, not meaning: "holiday" will not find a passage that only says "leave".
Scanned PDFs need OCR first. There are no user accounts, so add authentication before putting
this on a public server.

## Testing

Unit tests:

```powershell
cd backend
pytest
```

Endpoints: import `postman/document-query.postman_collection.json` into Postman, choose
`postman/sample-handbook.txt` as the file in **Upload document**, and run the collection. Or from
the command line, with the API running:

```powershell
cd postman
npx newman run document-query.postman_collection.json
```
