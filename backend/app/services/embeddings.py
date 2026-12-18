"""Turn passages and questions into vectors, using a small model that runs locally.

Nothing leaves the machine to be embedded. The model (about 130 MB) is downloaded on
first use into EMBEDDING_CACHE_DIR, then loaded once per process.
"""

import asyncio
import logging
import os
import threading

import numpy as np
from sqlalchemy import insert, select

from app.config import get_settings
from app.database import SessionLocal
from app.models import Passage, PassageEmbedding

logger = logging.getLogger(__name__)

BATCH_SIZE = 64

# nomic-embed-text is trained with these prefixes, and fastembed does not add them.
QUERY_PREFIX = "search_query: "
PASSAGE_PREFIX = "search_document: "

os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")

_model = None
_lock = threading.Lock()


def _get_model():
    global _model
    with _lock:
        if _model is None:
            from fastembed import TextEmbedding  # Imported late: it is slow to import.

            settings = get_settings()
            logger.info("Loading embedding model %s", settings.embedding_model)
            _model = TextEmbedding(
                settings.embedding_model, cache_dir=str(settings.embedding_cache_dir)
            )
        return _model


def _normalise(vectors: np.ndarray) -> np.ndarray:
    # With unit-length vectors, cosine similarity is a plain dot product.
    norms = np.linalg.norm(vectors, axis=1, keepdims=True)
    return (vectors / np.maximum(norms, 1e-12)).astype(np.float32)


def embed_passages(texts: list[str]) -> np.ndarray:
    model = _get_model()
    with _lock:
        vectors = np.array(list(model.passage_embed([PASSAGE_PREFIX + t for t in texts])))
    return _normalise(vectors)


def embed_query(text: str) -> np.ndarray:
    model = _get_model()
    with _lock:
        vectors = np.array(list(model.query_embed([QUERY_PREFIX + text])))
    return _normalise(vectors)[0]


def to_bytes(vector: np.ndarray) -> bytes:
    return vector.astype(np.float32).tobytes()


def from_bytes(data: bytes) -> np.ndarray:
    return np.frombuffer(data, dtype=np.float32)


async def _embed_and_store(passages: list[tuple[int, str]]) -> None:
    model = get_settings().embedding_model
    for start in range(0, len(passages), BATCH_SIZE):
        batch = passages[start : start + BATCH_SIZE]
        vectors = await asyncio.to_thread(embed_passages, [content for _, content in batch])
        rows = [
            {"passage_id": passage_id, "model": model, "vector": to_bytes(vector)}
            for (passage_id, _), vector in zip(batch, vectors, strict=True)
        ]
        async with SessionLocal() as session, session.begin():
            # Passages deleted in the meantime would break the foreign key, so skip them.
            existing = set(
                await session.scalars(
                    select(Passage.id).where(Passage.id.in_([r["passage_id"] for r in rows]))
                )
            )
            rows = [row for row in rows if row["passage_id"] in existing]
            if rows:
                await session.execute(insert(PassageEmbedding), rows)


async def embed_document(document_id: int) -> None:
    async with SessionLocal() as session:
        result = await session.execute(
            select(Passage.id, Passage.content)
            .where(Passage.document_id == document_id)
            .order_by(Passage.position)
        )
        passages = [(row.id, row.content) for row in result]
    await _embed_and_store(passages)


async def embed_missing_passages() -> None:
    """Embed passages stored before embeddings existed, or whose embedding failed."""
    model = get_settings().embedding_model
    try:
        while True:
            async with SessionLocal() as session:
                result = await session.execute(
                    select(Passage.id, Passage.content)
                    .outerjoin(PassageEmbedding, PassageEmbedding.passage_id == Passage.id)
                    .where(PassageEmbedding.passage_id.is_(None))
                    .limit(BATCH_SIZE * 4)
                )
                passages = [(row.id, row.content) for row in result]
            if not passages:
                break
            logger.info("Embedding %d passages that have no embedding yet", len(passages))
            await _embed_and_store(passages)
        # Loading the model now keeps the first question from waiting for it.
        await asyncio.to_thread(_get_model)
    except asyncio.CancelledError:
        raise
    except Exception:
        logger.exception("Embedding stored passages failed; semantic search will miss them")
    else:
        logger.info("All passages are embedded with %s", model)
