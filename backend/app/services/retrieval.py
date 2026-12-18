"""Hybrid retrieval: keyword search and semantic search, merged into one ranking.

Keywords catch exact names, codes and acronyms. Embeddings catch meaning when the
words differ ("holiday" finds "paid leave"). Reciprocal rank fusion combines the two
rankings without having to compare their very different scores.
"""

import asyncio
from collections import defaultdict
from dataclasses import dataclass

import numpy as np
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.models import Document, DocumentStatus, Passage, PassageEmbedding
from app.services.embeddings import embed_query, from_bytes
from app.services.search import candidates_statement, rank
from app.services.text import search_terms

# The usual constant for reciprocal rank fusion. Larger values flatten the ranking.
RRF_K = 60
CANDIDATES_PER_METHOD = 30


@dataclass
class Retrieved:
    passage: Passage
    filename: str
    score: float


def fuse(*rankings: list[int]) -> list[tuple[int, float]]:
    """Merge ranked lists of ids. An id near the top of either list scores well."""
    scores: dict[int, float] = defaultdict(float)
    for ranking in rankings:
        for position, item in enumerate(ranking):
            scores[item] += 1 / (RRF_K + position + 1)
    return sorted(scores.items(), key=lambda pair: pair[1], reverse=True)


async def _keyword_ranking(
    session: AsyncSession, owner_id: int, question: str, document_ids: list[int] | None
) -> list[int]:
    terms = search_terms(question)
    if not terms:
        return []
    rows = await session.execute(candidates_statement(terms, owner_id, document_ids))
    ranked = rank([(passage, filename) for passage, filename in rows], terms)
    return [item.passage.id for item in ranked[:CANDIDATES_PER_METHOD]]


async def _semantic_ranking(
    session: AsyncSession, owner_id: int, question: str, document_ids: list[int] | None
) -> list[int]:
    statement = (
        select(PassageEmbedding.passage_id, PassageEmbedding.vector)
        .join(Passage, Passage.id == PassageEmbedding.passage_id)
        .join(Document, Document.id == Passage.document_id)
        .where(
            Document.owner_id == owner_id,
            Document.status == DocumentStatus.READY,
            PassageEmbedding.model == get_settings().embedding_model,
        )
    )
    if document_ids is not None:
        statement = statement.where(Document.id.in_(document_ids))

    rows = (await session.execute(statement)).all()
    if not rows:
        return []

    query = await asyncio.to_thread(embed_query, question)
    matrix = np.stack([from_bytes(row.vector) for row in rows])
    similarities = matrix @ query
    best = np.argsort(-similarities)[:CANDIDATES_PER_METHOD]
    return [rows[index].passage_id for index in best]


async def retrieve(
    session: AsyncSession,
    owner_id: int,
    question: str,
    document_ids: list[int] | None = None,
    limit: int = 8,
) -> list[Retrieved]:
    # Both queries scope by owner, so nothing from another account can be returned.
    keyword = await _keyword_ranking(session, owner_id, question, document_ids)
    semantic = await _semantic_ranking(session, owner_id, question, document_ids)
    fused = fuse(semantic, keyword)[:limit]
    if not fused:
        return []

    rows = await session.execute(
        select(Passage, Document.filename)
        .join(Document, Document.id == Passage.document_id)
        .where(Passage.id.in_([passage_id for passage_id, _ in fused]), Document.owner_id == owner_id)
    )
    found = {passage.id: (passage, filename) for passage, filename in rows}
    return [
        Retrieved(*found[passage_id], score)
        for passage_id, score in fused
        if passage_id in found
    ]
