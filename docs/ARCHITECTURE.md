# Architecture

Document Query started as keyword search over uploaded files. It is now a small assistant that
answers from your documents and the web, cites its sources, drafts plans, and tracks the tasks
you approve.

## Overview

```mermaid
flowchart LR
  UI[React app] -->|cookie session, JSON, SSE| API[FastAPI]
  API --> DB[(MySQL 8.4)]
  API --> Emb[fastembed<br/>local embeddings]
  API --> Claude[Claude API<br/>answers, citations, web search]
  API --> Graph[LangGraph agent]
  Graph --> Emb
  Graph --> Claude
```

| Part | Responsibility |
| --- | --- |
| `routers/` | HTTP only: validate input with Pydantic, call a service, shape the response |
| `services/` | Business logic: uploads, extraction, search, retrieval, answers, plans, usage limits |
| `agent/` | The LangGraph graph: router, retrieval, research, planning |
| `models.py`, `migrations/` | Tables, changed only through Alembic |
| `exceptions.py` | One error shape for every failure |

## Documents to answers

1. **Ingest.** An upload is validated and answered with `202`. A background task extracts text
   (PDF, Word, text, Markdown), splits it into passages of about 700 characters, stores them,
   then embeds them with a local model.
2. **Retrieve.** MySQL has no vector type in the Community edition, so embeddings are stored as
   binary columns and compared in Python. Keyword search (full-text index) and semantic search are
   merged with reciprocal rank fusion. Every query is scoped to the owner.
3. **Answer.** The top passages go to Claude as documents with citations turned on. The API maps
   each citation back to its passage, so sources cannot be invented.

## The agent

```mermaid
flowchart TD
  S([message]) --> R[route]
  R -->|documents| Ret[retrieve] --> A[answer_from_documents]
  R -->|plan| P{documents?}
  P -->|yes| Ret2[retrieve] --> D[draft_plan]
  P -->|no| D
  R -->|research| W[research: web search]
  R -->|general| G[answer_generally]
  R -->|unclear| C[clarify]
```

One agent makes one pass per message. The router returns its decision in a fixed JSON schema.
Each step streams to the browser as it starts. Every run is logged (`agent_runs`, `tool_calls`)
with route, tools, tokens and timing, and billed to the user's daily budget.

## Plans need approval

The agent has no tool that writes data. A drafted plan is stored as a pending **approval**
attached to the chat message. `POST /approvals/{id}/approve` is the only code path that creates
the plan and its tasks, in one locked transaction, so a double click cannot create it twice.

## Decisions

- **MySQL for vectors:** at personal scale, scoring vectors in Python is fast, needs nothing new
  to run, and `retrieval.py` is the one place to swap in a dedicated index later.
- **Local embeddings:** documents never leave the machine to be embedded, and there is no per-use cost.
- **Anthropic SDK inside LangGraph:** LangGraph controls the steps; each step calls the SDK
  directly, so there is no LangChain wrapper to learn or debug.
- **Plan steps are tasks:** a step is a task with a `plan_id`, so progress lives in one table.
- **Alembic only:** the API refuses to start if the schema is behind the code.

## Known limits

- Rate limits are per process. Several servers need a shared store.
- Search compares words and meaning, but scanned PDFs need OCR first.
- A plan can use your profile and documents but not live web facts.
- Dates are UTC.
