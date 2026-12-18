import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from app.database import check_schema_is_current, create_database_if_missing, engine
from app.exceptions import register_exception_handlers
from app.routers import ask, auth, chat, documents, health, planning, query
from app.services.documents import fail_interrupted_documents
from app.services.embeddings import embed_missing_passages

logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    await create_database_if_missing()
    await check_schema_is_current()
    await fail_interrupted_documents()
    # Runs alongside requests: keyword search works while older passages are embedded.
    embedding = asyncio.create_task(embed_missing_passages())
    yield
    embedding.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await embedding
    await engine.dispose()


app = FastAPI(
    title="Document Query API",
    description="Upload documents, search them and ask questions answered from them.",
    version="2.0.0",
    lifespan=lifespan,
)

register_exception_handlers(app)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    # API responses are data, never pages, so nothing on them should load or run.
    if request.url.path.startswith("/api"):
        response.headers.setdefault("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        response.headers.setdefault("Cache-Control", "no-store")
    return response

app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(query.router, prefix="/api")
app.include_router(ask.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(planning.router, prefix="/api")
