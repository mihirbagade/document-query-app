from datetime import UTC, date, datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from app.models import ApprovalStatus, DocumentStatus, MessageRole, TaskStatus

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


Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True, to_lower=True, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    ),
]
Password = Annotated[str, StringConstraints(min_length=8, max_length=128)]


class RegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
    email: Email
    password: Password


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: Email
    # Not checked against the password rules, so older passwords can still sign in.
    password: Annotated[str, StringConstraints(min_length=1, max_length=128)]


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserOut


DocumentIds = Annotated[
    list[Annotated[int, Field(gt=0)]] | None,
    Field(
        min_length=1,
        description="Only search these documents. Leave out to search all of them.",
    ),
]


class QueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=2, max_length=300)
    ]
    document_ids: DocumentIds = None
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


class AskRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=3, max_length=500)
    ]
    document_ids: DocumentIds = None


class Source(BaseModel):
    """Something the answer was based on: a passage of a document, or a web page.

    `number` is what the answer's citations refer to.
    """

    number: int
    kind: Literal["document", "web"] = "document"
    # For documents.
    passage_id: int | None = None
    document_id: int | None = None
    filename: str | None = None
    page: int | None = None
    # For web pages.
    url: str | None = None
    title: str | None = None
    # The passage, or the part of the page that was quoted.
    text: str


class AnswerPart(BaseModel):
    """A stretch of the answer and the sources that back it up, if any."""

    text: str
    sources: list[int]


class AskResponse(BaseModel):
    question: str
    answer: list[AnswerPart]
    # Only the sources the answer actually cites, numbered in the order they first appear.
    sources: list[Source]
    grounded: bool = Field(description="False when no passage was relevant enough to answer from.")


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
    conversation_id: Annotated[int, Field(gt=0)] | None = Field(
        default=None, description="Leave out to start a new conversation."
    )
    # Unlike search, an empty list is allowed here: it means every document is switched off.
    document_ids: list[Annotated[int, Field(gt=0)]] | None = Field(
        default=None,
        max_length=500,
        description="Documents the assistant may use. Leave out for all; [] for none.",
    )


class Answer(BaseModel):
    parts: list[AnswerPart]
    sources: list[Source]
    # Web searches run for this answer, so the user can see what was looked up.
    searches: list[str] = []


Level = Literal["student", "graduate", "early_career", "experienced", "career_change"]

MAX_PLAN_STEPS = 12
MAX_PLAN_WEEKS = 104


class PlanStepProposal(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    details: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] = ""
    # When the step should be done, counted in weeks from the day the plan is saved.
    target_week: Annotated[int, Field(ge=1, le=MAX_PLAN_WEEKS)]


class PlanProposal(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    summary: Annotated[str, StringConstraints(strip_whitespace=True, max_length=2000)]
    steps: Annotated[list[PlanStepProposal], Field(min_length=1, max_length=MAX_PLAN_STEPS)]


class ApprovalOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    kind: str
    status: ApprovalStatus
    payload: PlanProposal
    plan_id: int | None
    created_at: UtcDatetime
    decided_at: UtcDatetime | None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: MessageRole
    content: str
    answer: Answer | None
    approval: ApprovalOut | None = None
    created_at: UtcDatetime


class ProfileIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    goal: Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None = None
    field: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None
    level: Level | None = None
    location: Annotated[str, StringConstraints(strip_whitespace=True, max_length=100)] | None = None
    weekly_hours: Annotated[int, Field(ge=1, le=80)] | None = None


class ProfileOut(ProfileIn):
    model_config = ConfigDict(from_attributes=True, extra="ignore")


class TaskCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
    details: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] | None = None
    plan_id: Annotated[int, Field(gt=0)] | None = None
    due_date: date | None = None


class TaskUpdate(BaseModel):
    """Only the fields sent are changed. `due_date: null` clears the date."""

    model_config = ConfigDict(extra="forbid")

    title: (
        Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)] | None
    ) = None
    details: Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)] | None = None
    status: TaskStatus | None = None
    due_date: date | None = None


class TaskOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    plan_id: int | None
    position: int
    title: str
    details: str | None
    status: TaskStatus
    due_date: date | None
    completed_at: UtcDatetime | None
    created_at: UtcDatetime


class PlanOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    summary: str
    created_at: UtcDatetime
    total_tasks: int = 0
    done_tasks: int = 0


class ConversationSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    updated_at: UtcDatetime


class ConversationOut(ConversationSummary):
    created_at: UtcDatetime
    messages: list[MessageOut]


class ToolCallOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    tool: str
    input: dict
    status: str
    result_count: int | None
    error: str | None


class ActivityRun(BaseModel):
    id: int
    conversation_id: int
    conversation_title: str
    status: str
    route: str | None
    steps: list[dict]
    tool_calls: list[ToolCallOut]
    input_tokens: int
    output_tokens: int
    duration_ms: int | None
    error: str | None
    created_at: UtcDatetime


class UsageOut(BaseModel):
    """Today's AI use against the daily limits."""

    requests: int
    tokens: int
    web_searches: int
    request_limit: int
    token_limit: int
    web_search_limit: int


class ErrorDetail(BaseModel):
    field: str
    message: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] = []


class ErrorResponse(BaseModel):
    error: ErrorBody
