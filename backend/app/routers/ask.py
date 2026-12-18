from fastapi import APIRouter

from app.auth import CurrentUser
from app.database import SessionDep
from app.schemas import AskRequest, AskResponse, ErrorResponse
from app.services.answers import answer
from app.services.usage import begin_request, current_user_id

router = APIRouter(tags=["ask"])


@router.post(
    "/ask",
    response_model=AskResponse,
    responses={code: {"model": ErrorResponse} for code in (401, 429, 502, 503)},
)
async def ask(payload: AskRequest, session: SessionDep, user: CurrentUser) -> AskResponse:
    """Answer a question from your documents, with each claim linked to its source passage.

    Uses keyword and semantic search together, then Claude with citations. Returns
    `grounded: false` when the documents do not contain an answer.
    """
    await begin_request(session, user.id)
    current_user_id.set(user.id)
    return await answer(session, user.id, payload)
