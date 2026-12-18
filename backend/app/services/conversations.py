"""Conversations with the assistant: saving each turn, running the agent, logging the run."""

import asyncio
import json
import logging
import time
from collections.abc import AsyncIterator

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agent.graph import build_graph
from app.database import SessionLocal
from app.exceptions import AppError, ConversationNotFound
from app.models import (
    AgentRun,
    Approval,
    Conversation,
    Message,
    MessageRole,
    Profile,
    RunStatus,
    ToolCall,
    utc_now,
)
from app.schemas import ActivityRun, Answer, ChatRequest, MessageOut, ToolCallOut
from app.services.planning import CREATE_PLAN
from app.services.usage import begin_request, current_user_id
from app.services.profiles import as_dict

logger = logging.getLogger(__name__)

# Earlier messages sent with each turn. Enough for follow-ups, small enough to stay cheap.
HISTORY_MESSAGES = 10
HISTORY_CHARS = 4000
TITLE_LENGTH = 80


async def list_conversations(session: AsyncSession, owner_id: int) -> list[Conversation]:
    result = await session.scalars(
        select(Conversation)
        .where(Conversation.owner_id == owner_id)
        .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
        .limit(100)
    )
    return list(result)


async def get_conversation(
    session: AsyncSession, owner_id: int, conversation_id: int, *, with_messages: bool = False
) -> Conversation:
    statement = select(Conversation).where(Conversation.id == conversation_id)
    if with_messages:
        statement = statement.options(selectinload(Conversation.messages))
    conversation = await session.scalar(statement)
    if conversation is None or conversation.owner_id != owner_id:
        raise ConversationNotFound(conversation_id)
    return conversation


async def delete_conversation(session: AsyncSession, owner_id: int, conversation_id: int) -> None:
    conversation = await get_conversation(session, owner_id, conversation_id)
    await session.delete(conversation)
    await session.commit()


async def list_activity(session: AsyncSession, owner_id: int, limit: int) -> list[ActivityRun]:
    """The user's latest agent runs, newest first, with the tools each one used."""
    rows = await session.execute(
        select(AgentRun, Conversation.title)
        .join(Conversation, Conversation.id == AgentRun.conversation_id)
        .where(Conversation.owner_id == owner_id)
        .options(selectinload(AgentRun.tool_calls))
        .order_by(AgentRun.id.desc())
        .limit(limit)
    )
    return [
        ActivityRun(
            id=run.id,
            conversation_id=run.conversation_id,
            conversation_title=title,
            status=run.status,
            route=run.route,
            steps=run.steps,
            tool_calls=[ToolCallOut.model_validate(call) for call in run.tool_calls],
            input_tokens=run.input_tokens,
            output_tokens=run.output_tokens,
            duration_ms=run.duration_ms,
            error=run.error,
            created_at=run.created_at,
        )
        for run, title in rows
    ]


def _title(message: str) -> str:
    line = " ".join(message.split())
    return line if len(line) <= TITLE_LENGTH else line[: TITLE_LENGTH - 1].rstrip() + "…"


async def start_turn(session: AsyncSession, owner_id: int, request: ChatRequest) -> dict:
    """Save the user's message and open a run. Errors here become normal HTTP errors."""
    await begin_request(session, owner_id)
    if request.conversation_id is None:
        conversation = Conversation(owner_id=owner_id, title=_title(request.message))
        session.add(conversation)
        await session.flush()
    else:
        conversation = await get_conversation(session, owner_id, request.conversation_id)

    earlier = list(
        await session.scalars(
            select(Message)
            .where(Message.conversation_id == conversation.id)
            .order_by(Message.id.desc())
            .limit(HISTORY_MESSAGES)
        )
    )
    history = [
        {"role": message.role, "content": message.content[:HISTORY_CHARS]}
        for message in reversed(earlier)
    ]

    user_message = Message(
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=request.message,
        approval=None,
    )
    session.add(user_message)
    await session.flush()
    run = AgentRun(conversation_id=conversation.id, user_message_id=user_message.id, steps=[])
    session.add(run)
    conversation.updated_at = utc_now()
    await session.commit()

    return {
        "conversation": {"id": conversation.id, "title": conversation.title},
        "user_message": MessageOut.model_validate(user_message).model_dump(mode="json"),
        "run_id": run.id,
        "state": {
            "owner_id": owner_id,
            "document_ids": request.document_ids,
            "question": request.message,
            "history": history,
            "profile": as_dict(await session.get(Profile, owner_id)),
            "usage": [],
            "steps": [],
            "tool_calls": [],
        },
    }


def sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


async def _finish_run(run_id: int, tool_calls: list[dict], **values) -> None:
    async with SessionLocal() as session, session.begin():
        await session.execute(update(AgentRun).where(AgentRun.id == run_id).values(**values))
        session.add_all(ToolCall(run_id=run_id, **call) for call in tool_calls)


async def stream_turn(turn: dict) -> AsyncIterator[str]:
    """Run the agent and stream server-sent events: conversation, step..., message, done.

    On failure the stream ends with an `error` event instead of `message`.
    """
    run_id = turn["run_id"]
    conversation_id = turn["conversation"]["id"]
    started = time.perf_counter()
    current_user_id.set(turn["state"]["owner_id"])
    result: dict = {"usage": [], "steps": [], "tool_calls": []}

    def elapsed() -> int:
        return round((time.perf_counter() - started) * 1000)

    def totals() -> dict:
        return {
            "route": result.get("route"),
            "steps": result["steps"],
            "input_tokens": sum(u["input_tokens"] for u in result["usage"]),
            "output_tokens": sum(u["output_tokens"] for u in result["usage"]),
            "duration_ms": elapsed(),
        }

    yield sse("conversation", turn["conversation"])
    yield sse("user_message", turn["user_message"])

    try:
        async for mode, chunk in build_graph().astream(
            turn["state"], stream_mode=["custom", "updates"]
        ):
            if mode == "custom":
                yield sse("step", chunk)
                continue
            for changes in chunk.values():
                for key, value in changes.items():
                    if key in ("usage", "steps", "tool_calls"):
                        result[key] += value
                    else:
                        result[key] = value

        answer = Answer(
            parts=result["answer"], sources=result["sources"], searches=result.get("searches", [])
        )
        async with SessionLocal() as session, session.begin():
            # A plan is only a proposal here. The user decides whether it is ever saved.
            proposal = result.get("proposal")
            message = Message(
                conversation_id=conversation_id,
                role=MessageRole.ASSISTANT,
                content="".join(part.text for part in answer.parts),
                answer=answer.model_dump(mode="json"),
                approval=(
                    Approval(owner_id=turn["state"]["owner_id"], kind=CREATE_PLAN, payload=proposal)
                    if proposal
                    else None
                ),
            )
            session.add(message)
            await session.flush()
            await session.execute(
                update(Conversation)
                .where(Conversation.id == conversation_id)
                .values(updated_at=utc_now())
            )
            payload = MessageOut.model_validate(message).model_dump(mode="json")
        await _finish_run(
            run_id,
            result["tool_calls"],
            status=RunStatus.COMPLETED,
            assistant_message_id=message.id,
            **totals(),
        )
        yield sse("message", payload)
        yield sse("done", {"run_id": run_id})

    except asyncio.CancelledError:
        # The client went away. Record it, then let the cancellation continue.
        await asyncio.shield(
            _finish_run(run_id, result["tool_calls"], status=RunStatus.CANCELLED, **totals())
        )
        raise
    except AppError as exc:
        await _finish_run(
            run_id, result["tool_calls"], status=RunStatus.FAILED, error=exc.code, **totals()
        )
        yield sse("error", {"code": exc.code, "message": exc.message})
    except Exception:
        logger.exception("Agent run %s failed", run_id)
        await _finish_run(
            run_id,
            result["tool_calls"],
            status=RunStatus.FAILED,
            error="internal_error",
            **totals(),
        )
        yield sse(
            "error", {"code": "internal_error", "message": "Something went wrong on the server."}
        )
