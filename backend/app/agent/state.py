import operator
from typing import Annotated, Literal, TypedDict

from app.schemas import AnswerPart, Source
from app.services.retrieval import Retrieved

Route = Literal["documents", "research", "plan", "general", "clarify"]


class AgentState(TypedDict, total=False):
    # Input: who is asking, what, and what was said before.
    owner_id: int
    document_ids: list[int] | None
    question: str
    history: list[dict]  # {"role": "user" | "assistant", "content": str}, oldest first
    profile: dict  # What the user entered about themselves. Empty if nothing.

    # Decided by the router.
    route: Route
    has_documents: bool
    search_query: str
    clarifying_question: str

    retrieved: list[Retrieved]

    # Output.
    answer: list[AnswerPart]
    sources: list[Source]
    searches: list[str]  # Web search queries, shown with the answer.
    proposal: dict  # A plan waiting for the user's approval. Never saved by the agent.

    # Collected from every step. The reducers append instead of replacing.
    usage: Annotated[list[dict], operator.add]
    steps: Annotated[list[dict], operator.add]
    tool_calls: Annotated[list[dict], operator.add]
