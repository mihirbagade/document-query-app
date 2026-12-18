from typing import Annotated

from fastapi import APIRouter, Query, status
from fastapi.responses import StreamingResponse

from app.auth import CurrentUser
from app.database import SessionDep
from app.models import Conversation
from app.schemas import (
    ActivityRun,
    UsageOut,
    ChatRequest,
    ConversationOut,
    ConversationSummary,
    ErrorResponse,
)
from app.services import conversations as service
from app.services import usage

router = APIRouter(tags=["assistant"])

NOT_FOUND = {404: {"model": ErrorResponse}}


@router.post(
    "/chat",
    response_class=StreamingResponse,
    responses={
        200: {"content": {"text/event-stream": {}}, "description": "Server-sent events."},
        404: {"model": ErrorResponse},
        429: {"model": ErrorResponse},
    },
)
async def chat(payload: ChatRequest, session: SessionDep, user: CurrentUser) -> StreamingResponse:
    """Send a message to the assistant and stream its progress and reply.

    Events, in order: `conversation`, `user_message`, any number of `step`, then either
    `message` and `done`, or `error`. Leave out `conversation_id` to start a new conversation.
    """
    turn = await service.start_turn(session, user.id, payload)
    return StreamingResponse(
        service.stream_turn(turn),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/usage", response_model=UsageOut)
async def usage_today(session: SessionDep, user: CurrentUser) -> dict:
    """Today's AI requests, tokens and web searches, and the daily limits."""
    return await usage.usage_today(session, user.id)


@router.get("/activity", response_model=list[ActivityRun])
async def list_activity(
    session: SessionDep, user: CurrentUser, limit: Annotated[int, Query(ge=1, le=200)] = 50
) -> list[ActivityRun]:
    """The assistant's latest runs: route, steps, tools used, tokens and timing."""
    return await service.list_activity(session, user.id, limit)


@router.get("/conversations", response_model=list[ConversationSummary])
async def list_conversations(session: SessionDep, user: CurrentUser) -> list[Conversation]:
    return await service.list_conversations(session, user.id)


@router.get("/conversations/{conversation_id}", response_model=ConversationOut, responses=NOT_FOUND)
async def get_conversation(
    conversation_id: int, session: SessionDep, user: CurrentUser
) -> Conversation:
    return await service.get_conversation(session, user.id, conversation_id, with_messages=True)


@router.delete(
    "/conversations/{conversation_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=NOT_FOUND,
)
async def delete_conversation(conversation_id: int, session: SessionDep, user: CurrentUser) -> None:
    await service.delete_conversation(session, user.id, conversation_id)
