"""Search in two steps: MySQL finds candidate passages, then we rank them.

MySQL's FULLTEXT score rewards repeating one word. For questions it matters more how many
of the words appear close together, so candidates are re-ranked on that.
"""

import math
from dataclasses import dataclass

from sqlalchemy import Select, or_, select
from sqlalchemy.dialects.mysql import match
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Document, DocumentStatus, Passage
from app.schemas import QueryRequest, QueryResponse, QueryResult, Segment
from app.services.text import WORD, fold, search_terms

MAX_CANDIDATES = 200

# InnoDB does not index words shorter than this (innodb_ft_min_token_size).
MIN_INDEXED_LENGTH = 3


@dataclass
class RankedPassage:
    passage: Passage
    filename: str
    answer: str
    matched: set[str]
    score: float


async def search(session: AsyncSession, owner_id: int, request: QueryRequest) -> QueryResponse:
    terms = search_terms(request.question)
    if not terms:
        return QueryResponse(question=request.question, terms=[], results=[])

    rows = await session.execute(candidates_statement(terms, owner_id, request.document_ids))
    ranked = rank([(passage, filename) for passage, filename in rows], terms)

    return QueryResponse(
        question=request.question,
        terms=terms,
        results=[
            QueryResult(
                passage_id=item.passage.id,
                document_id=item.passage.document_id,
                filename=item.filename,
                page=item.passage.page,
                answer=highlight(item.answer, terms),
                context=highlight(item.passage.content, terms),
                matched_terms=[term for term in terms if term in item.matched],
            )
            for item in ranked[: request.limit]
        ],
    )


def candidates_statement(
    terms: list[str], owner_id: int, document_ids: list[int] | None = None
) -> Select:
    long_terms = [term for term in terms if len(term) >= MIN_INDEXED_LENGTH]
    short_terms = [term for term in terms if len(term) < MIN_INDEXED_LENGTH]

    statement = (
        select(Passage, Document.filename)
        .join(Document, Document.id == Passage.document_id)
        .where(Document.owner_id == owner_id, Document.status == DocumentStatus.READY)
        .limit(MAX_CANDIDATES)
    )
    if document_ids is not None:
        statement = statement.where(Passage.document_id.in_(document_ids))

    # Terms only contain word characters, so neither the boolean-mode query nor the
    # regular expression can be broken by what the user types.
    conditions = [Passage.content.regexp_match(rf"\b{term}\b") for term in short_terms]
    if long_terms:
        relevance = match(
            Passage.content, against=" ".join(f"{term}*" for term in long_terms)
        ).in_boolean_mode()
        conditions.append(relevance)
        statement = statement.order_by(relevance.desc())

    return statement.where(or_(*conditions))


def rank(candidates: list[tuple[Passage, str]], terms: list[str]) -> list[RankedPassage]:
    matches = [
        (passage, filename, matched)
        for passage, filename in candidates
        if (matched := matched_terms(passage.content, terms))
    ]

    # A word found in nearly every candidate says little about which one is right.
    weights = {
        term: math.log(1 + len(matches) / max(1, sum(term in found for *_, found in matches)))
        for term in terms
    }

    def weigh(found: set[str]) -> float:
        return sum(weights[term] for term in found)

    ranked = []
    for passage, filename, matched in matches:
        # max() keeps the first of equals, which is the earliest sentence.
        answer = max(
            passage.content.split("\n"), key=lambda line: weigh(matched_terms(line, terms))
        )
        score = weigh(matched) + weigh(matched_terms(answer, terms))
        ranked.append(RankedPassage(passage, filename, answer, matched, score))

    ranked.sort(key=lambda item: (-item.score, item.passage.document_id, item.passage.position))
    return ranked


def matched_terms(value: str, terms: list[str]) -> set[str]:
    words = {fold(word) for word in WORD.findall(value)}
    return {term for term in terms if any(_matches(word, term) for word in words)}


def highlight(value: str, terms: list[str]) -> list[Segment]:
    segments: list[Segment] = []
    end = 0
    for word in WORD.finditer(value):
        folded = fold(word.group())
        if any(_matches(folded, term) for term in terms):
            if word.start() > end:
                segments.append(Segment(text=value[end : word.start()], match=False))
            segments.append(Segment(text=word.group(), match=True))
            end = word.end()
    if end < len(value):
        segments.append(Segment(text=value[end:], match=False))
    return segments


def _matches(word: str, term: str) -> bool:
    # Prefix-matching two letters would make "ai" match "aid" and "aim".
    return word.startswith(term) if len(term) >= MIN_INDEXED_LENGTH else word == term
