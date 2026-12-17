import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import engine, init_database
from app.exceptions import register_exception_handlers
from app.routers import documents, health, query
from app.services.documents import fail_interrupted_documents

logging.basicConfig(level=logging.INFO, format="%(levelname)s [%(name)s] %(message)s")


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    await init_database()
    await fail_interrupted_documents()
    yield
    await engine.dispose()


app = FastAPI(
    title="Document Query API",
    description="Upload documents and search their contents.",
    version="1.0.0",
    lifespan=lifespan,
)

register_exception_handlers(app)

app.include_router(health.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(query.router, prefix="/api")
