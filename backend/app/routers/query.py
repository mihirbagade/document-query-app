from fastapi import APIRouter

from app.database import SessionDep
from app.schemas import QueryRequest, QueryResponse
from app.services.search import search

router = APIRouter(tags=["query"])


@router.post("/query", response_model=QueryResponse)
async def query_documents(payload: QueryRequest, session: SessionDep) -> QueryResponse:
    """Find the passages that best match a question, strongest match first."""
    return await search(session, payload)
