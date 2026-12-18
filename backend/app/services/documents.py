import asyncio
import logging
from pathlib import PurePath

from fastapi import UploadFile
from sqlalchemy import insert, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import SessionLocal
from app.exceptions import (
    DocumentNotFound,
    EmptyFile,
    ExtractionError,
    FileTooLarge,
    UnsupportedFileType,
)
from app.models import Document, DocumentStatus, Passage
from app.services.embeddings import embed_document
from app.services.extraction import SUPPORTED_EXTENSIONS, extract_pages
from app.services.text import split_passages

logger = logging.getLogger(__name__)

INSERT_BATCH = 500


async def read_upload(file: UploadFile) -> tuple[str, bytes]:
    """Check an upload and return its name and contents."""
    settings = get_settings()
    # Some clients send a full path.
    filename = PurePath((file.filename or "").replace("\\", "/")).name
    extension = PurePath(filename).suffix.lower()

    if extension not in SUPPORTED_EXTENSIONS:
        raise UnsupportedFileType(
            f"{extension or 'This file type'} is not supported. "
            f"Use one of: {', '.join(SUPPORTED_EXTENSIONS)}."
        )

    data = await file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise FileTooLarge(f"Files can be up to {settings.max_upload_mb} MB.")
    if not data:
        raise EmptyFile("This file is empty.")

    return _shorten(filename), data


def _shorten(filename: str, max_length: int = 255) -> str:
    path = PurePath(filename)
    return path.stem[: max_length - len(path.suffix)] + path.suffix


async def create_document(
    session: AsyncSession, owner_id: int, filename: str, size_bytes: int
) -> Document:
    document = Document(owner_id=owner_id, filename=filename, size_bytes=size_bytes)
    session.add(document)
    await session.commit()
    return document


async def list_documents(session: AsyncSession, owner_id: int) -> list[Document]:
    result = await session.scalars(
        select(Document).where(Document.owner_id == owner_id).order_by(Document.id.desc())
    )
    return list(result)


async def get_document(session: AsyncSession, owner_id: int, document_id: int) -> Document:
    document = await session.get(Document, document_id)
    # Someone else's document gets the same answer as a missing one, so ids reveal nothing.
    if document is None or document.owner_id != owner_id:
        raise DocumentNotFound(document_id)
    return document


async def delete_document(session: AsyncSession, owner_id: int, document_id: int) -> None:
    document = await get_document(session, owner_id, document_id)
    await session.delete(document)
    await session.commit()


async def process_document(document_id: int, filename: str, data: bytes) -> None:
    """Background task: extract the text, split it and store the passages, then embed them.

    The document is searchable by keyword as soon as its passages are stored. Embedding
    comes after, and if it fails the passages are picked up again at the next startup.
    """
    try:
        # Parsing is CPU-bound, so keep it off the event loop.
        rows = await asyncio.to_thread(_build_passages, document_id, filename, data)
        await _store_passages(document_id, rows)
    except ExtractionError as exc:
        await _mark_failed(document_id, str(exc))
        return
    except Exception:
        logger.exception("Could not process document %s", document_id)
        await _mark_failed(document_id, "Something went wrong while reading this file.")
        return

    try:
        await embed_document(document_id)
    except Exception:
        logger.exception("Could not embed document %s; it will be retried at startup", document_id)


def _build_passages(document_id: int, filename: str, data: bytes) -> list[dict]:
    passages = [
        (page.number, content)
        for page in extract_pages(filename, data)
        for content in split_passages(page.text)
    ]
    return [
        {"document_id": document_id, "position": position, "page": page, "content": content}
        for position, (page, content) in enumerate(passages)
    ]


async def _store_passages(document_id: int, rows: list[dict]) -> None:
    async with SessionLocal() as session, session.begin():
        # Lock the row so a delete cannot slip in halfway through.
        document = await session.get(Document, document_id, with_for_update=True)
        if document is None:
            return
        for start in range(0, len(rows), INSERT_BATCH):
            await session.execute(insert(Passage), rows[start : start + INSERT_BATCH])
        document.passage_count = len(rows)
        document.status = DocumentStatus.READY


async def _mark_failed(document_id: int, message: str) -> None:
    async with SessionLocal() as session, session.begin():
        await session.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(status=DocumentStatus.FAILED, error=message)
        )


async def fail_interrupted_documents() -> None:
    """Anything still processing at startup was cut off by a restart."""
    async with SessionLocal() as session, session.begin():
        await session.execute(
            update(Document)
            .where(Document.status == DocumentStatus.PROCESSING)
            .values(
                status=DocumentStatus.FAILED,
                error="The server restarted before this file was read. Upload it again.",
            )
        )
