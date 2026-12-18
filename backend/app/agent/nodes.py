"""The agent's steps. Each one reads the state and returns only what it changes."""

import json
import time
from collections.abc import Awaitable, Callable
from functools import wraps

from langgraph.config import get_stream_writer
from sqlalchemy import select

from app.agent import prompts
from app.agent.state import AgentState
from app.config import get_settings
from app.database import SessionLocal
from app.exceptions import AIRequestFailed
from pydantic import ValidationError

from app.models import Document, DocumentStatus
from app.schemas import MAX_PLAN_STEPS, MAX_PLAN_WEEKS, AnswerPart, PlanProposal
from app.services.answers import PASSAGES_PER_ANSWER, build_answer, write_grounded_answer
from app.services.llm import create_message, text_of, usage_of
from app.services.retrieval import retrieve

# Shown to the user while each step runs.
STEP_LABELS = {
    "route": "Understanding your question",
    "retrieve": "Searching your documents",
    "answer_from_documents": "Writing an answer from your documents",
    "research": "Searching the web",
    "draft_plan": "Drafting your action plan",
    "answer_generally": "Writing an answer",
    "clarify": "Asking a follow-up question",
}

Node = Callable[[AgentState], Awaitable[dict]]


def step(name: str) -> Callable[[Node], Node]:
    """Announce the step as it starts, and record how long it took."""

    def decorate(node: Node) -> Node:
        @wraps(node)
        async def run(state: AgentState) -> dict:
            get_stream_writer()({"step": name, "label": STEP_LABELS[name]})
            started = time.perf_counter()
            update = await node(state)
            elapsed = round((time.perf_counter() - started) * 1000)
            return {**update, "steps": [{"name": name, "ms": elapsed}]}

        return run

    return decorate


async def _searchable_documents(state: AgentState) -> list[str]:
    statement = select(Document.filename).where(
        Document.owner_id == state["owner_id"], Document.status == DocumentStatus.READY
    )
    if state.get("document_ids") is not None:
        statement = statement.where(Document.id.in_(state["document_ids"]))
    async with SessionLocal() as session:
        return list(await session.scalars(statement.limit(50)))


@step("route")
async def route(state: AgentState) -> dict:
    documents = await _searchable_documents(state)
    listing = "\n".join(f"- {name}" for name in documents) or "(none)"
    response = await create_message(
        system=f"{prompts.ROUTER}\n\nThe user's searchable documents:\n{listing}",
        messages=[*state["history"], {"role": "user", "content": state["question"]}],
        effort="low",
        output_schema=prompts.ROUTER_SCHEMA,
    )
    decision = json.loads(text_of(response))

    chosen = decision["route"]
    if chosen == "documents" and not documents:
        chosen = "general"
    return {
        "route": chosen,
        "has_documents": bool(documents),
        "search_query": decision["search_query"].strip() or state["question"],
        "clarifying_question": decision["clarifying_question"].strip(),
        "usage": [usage_of(response)],
    }


@step("retrieve")
async def retrieve_passages(state: AgentState) -> dict:
    async with SessionLocal() as session:
        found = await retrieve(
            session,
            state["owner_id"],
            state["search_query"],
            state.get("document_ids"),
            PASSAGES_PER_ANSWER,
        )
    return {
        "retrieved": found,
        "tool_calls": [
            {
                "tool": "document_search",
                "input": {"query": state["search_query"]},
                "status": "ok",
                "result_count": len(found),
                "error": None,
            }
        ],
    }


@step("answer_from_documents")
async def answer_from_documents(state: AgentState) -> dict:
    if not state["retrieved"]:
        return {"answer": [AnswerPart(text=prompts.NO_RELEVANT_PASSAGES, sources=[])], "sources": []}
    parts, sources, usage = await write_grounded_answer(
        state["question"], state["retrieved"], state["history"]
    )
    return {"answer": parts, "sources": sources, "usage": [usage]}


@step("answer_generally")
async def answer_generally(state: AgentState) -> dict:
    response = await create_message(
        system=prompts.GENERAL + prompts.profile_block(state.get("profile")),
        messages=[*state["history"], {"role": "user", "content": state["question"]}],
    )
    return {
        "answer": [AnswerPart(text=text_of(response), sources=[])],
        "sources": [],
        "usage": [usage_of(response)],
    }


PLAN_DOCUMENT_CHARS = 6000


def _documents_context(retrieved) -> str:
    """Retrieved passages as plain text for the plan prompt, with a cap on how much."""
    chunks, used = [], 0
    for item in retrieved:
        if used + len(item.passage.content) > PLAN_DOCUMENT_CHARS:
            break
        # Angle brackets are removed so a passage cannot close the tag around it.
        text = item.passage.content.replace("<", "(").replace(">", ")")
        name = item.filename.replace('"', "'")
        chunks.append(f'<passage file="{name}">\n{text}\n</passage>')
        used += len(item.passage.content)
    return "\n".join(chunks)


def _normalise_plan(data: dict) -> dict:
    """Trim whatever the model returned to the limits a saved plan has."""
    return {
        "title": str(data.get("title", ""))[:200],
        "summary": str(data.get("summary", ""))[:2000],
        "steps": [
            {
                "title": str(step.get("title", ""))[:200],
                "details": str(step.get("details", ""))[:1000],
                "target_week": min(max(int(step.get("target_week", 1)), 1), MAX_PLAN_WEEKS),
            }
            for step in (data.get("steps") or [])[:MAX_PLAN_STEPS]
        ],
    }


@step("draft_plan")
async def draft_plan(state: AgentState) -> dict:
    """Draft a plan for the user to review. It only proposes: saving needs their approval."""
    request = state["question"]
    context = _documents_context(state.get("retrieved", []))
    if context:
        request = f"<documents>\n{context}\n</documents>\n\nRequest: {request}"

    response = await create_message(
        system=prompts.PLAN + prompts.profile_block(state.get("profile")),
        messages=[*state["history"], {"role": "user", "content": request}],
        output_schema=prompts.PLAN_SCHEMA,
    )
    if response.stop_reason == "refusal":
        raise AIRequestFailed("The AI service declined to draft this plan.")
    try:
        proposal = PlanProposal.model_validate(_normalise_plan(json.loads(text_of(response))))
    except (ValueError, TypeError, AttributeError, ValidationError) as exc:
        raise AIRequestFailed("The plan could not be drafted. Try again.") from exc

    text = prompts.PLAN_DRAFTED.format(title=proposal.title, summary=proposal.summary)
    return {
        "answer": [AnswerPart(text=text, sources=[])],
        "sources": [],
        "proposal": proposal.model_dump(),
        "usage": [usage_of(response)],
    }


@step("clarify")
async def clarify(state: AgentState) -> dict:
    question = state["clarifying_question"] or "Could you tell me a bit more about what you need?"
    return {"answer": [AnswerPart(text=question, sources=[])], "sources": []}


# The server pauses long searches; each resume continues the same turn.
MAX_RESUMES = 3
TOOL_RESULT_TYPES = ("web_search_tool_result",)


def web_search_tool() -> dict:
    """The only tool the research step may use: Claude's own web search, with limits."""
    settings = get_settings()
    tool = {
        "type": "web_search_20260318",
        "name": "web_search",
        "max_uses": settings.research_max_searches,
    }
    if settings.allowed_research_domains:
        tool["allowed_domains"] = settings.allowed_research_domains
    return tool


def web_search_calls(blocks) -> list[dict]:
    """Pair each search Claude ran with its result, for the activity log."""
    results = {
        block.tool_use_id: block.content
        for block in blocks
        if block.type == "web_search_tool_result"
    }
    calls = []
    for block in blocks:
        if block.type != "server_tool_use" or block.name != "web_search":
            continue
        content = results.get(block.id)
        failed = content is not None and not isinstance(content, list)
        calls.append(
            {
                "tool": "web_search",
                "input": {"query": str((block.input or {}).get("query", ""))[:500]},
                "status": "error" if failed else "ok",
                "result_count": None if failed or content is None else len(content),
                "error": getattr(content, "error_code", None) if failed else None,
            }
        )
    return calls


def final_text(blocks) -> list:
    """The answer is the text after the last search result; earlier text is narration."""
    last_result = max(
        (index for index, block in enumerate(blocks) if block.type in TOOL_RESULT_TYPES),
        default=-1,
    )
    return blocks[last_result + 1 :]


@step("research")
async def research(state: AgentState) -> dict:
    messages = [*state["history"], {"role": "user", "content": state["question"]}]
    blocks, usage, container = [], [], None

    for _ in range(MAX_RESUMES + 1):
        response = await create_message(
            system=prompts.RESEARCH + prompts.profile_block(state.get("profile")),
            messages=messages,
            tools=[web_search_tool()],
            **({"container": container} if container else {}),
        )
        usage.append(usage_of(response))
        blocks += response.content
        if response.container:
            container = response.container.id
        if response.stop_reason != "pause_turn":
            break
        # Send the paused turn back unchanged and the server carries on where it stopped.
        messages = [*messages, {"role": "assistant", "content": response.content}]
    else:
        raise AIRequestFailed("The web research took too long. Try a narrower question.")

    if response.stop_reason == "refusal":
        raise AIRequestFailed("The AI service declined to research this question.")

    parts, sources = build_answer(final_text(blocks))
    calls = web_search_calls(blocks)
    if not parts:
        raise AIRequestFailed("The research did not produce an answer. Try again.")
    return {
        "answer": parts,
        "sources": sources,
        "searches": [call["input"]["query"] for call in calls if call["input"]["query"]],
        "usage": usage,
        "tool_calls": calls,
    }
