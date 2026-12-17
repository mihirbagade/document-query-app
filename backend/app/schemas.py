from datetime import UTC, datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.models import DocumentStatus

UtcDatetime = Annotated[datetime, AfterValidator(lambda value: value.replace(tzinfo=UTC))]


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    filename: str
    size_bytes: int
    status: DocumentStatus
    error: str | None
    passage_count: int
    created_at: UtcDatetime


class QueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=2, max_length=300)
    ]
    document_ids: list[Annotated[int, Field(gt=0)]] | None = Field(
        default=None,
        min_length=1,
        description="Only search these documents. Leave out to search all of them.",
    )
    limit: int = Field(default=10, ge=1, le=50)


class Segment(BaseModel):
    """A slice of text, flagged when it matched a search term."""

    text: str
    match: bool


class QueryResult(BaseModel):
    passage_id: int
    document_id: int
    filename: str
    page: int | None
    answer: list[Segment]
    context: list[Segment]
    matched_terms: list[str]


class QueryResponse(BaseModel):
    question: str
    terms: list[str]
    results: list[QueryResult]


class ErrorDetail(BaseModel):
    field: str
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] = []


class ErrorResponse(BaseModel):
    error: ErrorBody
