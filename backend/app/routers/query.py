from fastapi import APIRouter

from app.auth import CurrentUser
from app.database import SessionDep
from app.schemas import QueryRequest, QueryResponse
from app.services.search import search

router = APIRouter(tags=["query"])


@router.post("/query", response_model=QueryResponse)
async def query_documents(
    payload: QueryRequest, session: SessionDep, user: CurrentUser
) -> QueryResponse:
    """Find the passages that best match a question's words, strongest match first.

    Fast keyword search for results as you type. `POST /ask` answers in prose instead.
    """
    return await search(session, user.id, payload)
