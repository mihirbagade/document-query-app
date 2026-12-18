"""Daily AI limits per user. Claude costs money per request, so each account has a budget."""

import logging
from contextvars import ContextVar

from sqlalchemy.dialects.mysql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import SessionLocal
from app.exceptions import AILimitReached
from app.models import AIUsage, utc_now

logger = logging.getLogger(__name__)

# Whose request is being served, so every Claude call made for it is billed to them.
current_user_id: ContextVar[int | None] = ContextVar("current_user_id", default=None)


def limit_reached(used: AIUsage | None) -> str | None:
    """Why the user may not start another request today, or None if they may."""
    if used is None:
        return None
    settings = get_settings()
    if used.requests >= settings.ai_daily_requests:
        return f"You have used today's {settings.ai_daily_requests} AI requests."
    if used.input_tokens + used.output_tokens >= settings.ai_daily_tokens:
        return "You have used today's AI token allowance."
    if used.web_searches >= settings.ai_daily_web_searches:
        return f"You have used today's {settings.ai_daily_web_searches} web searches."
    return None


async def begin_request(session: AsyncSession, owner_id: int) -> None:
    """Count a new AI request, or refuse it if today's budget is spent."""
    today = utc_now().date()
    if reason := limit_reached(await session.get(AIUsage, (owner_id, today))):
        raise AILimitReached(f"{reason} It resets at midnight UTC.")
    await session.execute(
        insert(AIUsage)
        .values(owner_id=owner_id, day=today, requests=1, input_tokens=0, output_tokens=0, web_searches=0)
        .on_duplicate_key_update(requests=AIUsage.requests + 1)
    )
    await session.commit()


async def record_usage(owner_id: int, usage: dict) -> None:
    """Add what one Claude call used to today's totals."""
    async with SessionLocal() as session, session.begin():
        await session.execute(
            insert(AIUsage)
            .values(
                owner_id=owner_id,
                day=utc_now().date(),
                requests=0,
                input_tokens=usage["input_tokens"],
                output_tokens=usage["output_tokens"],
                web_searches=usage["web_searches"],
            )
            .on_duplicate_key_update(
                input_tokens=AIUsage.input_tokens + usage["input_tokens"],
                output_tokens=AIUsage.output_tokens + usage["output_tokens"],
                web_searches=AIUsage.web_searches + usage["web_searches"],
            )
        )


async def usage_today(session: AsyncSession, owner_id: int) -> dict:
    row = await session.get(AIUsage, (owner_id, utc_now().date()))
    settings = get_settings()
    return {
        "requests": row.requests if row else 0,
        "tokens": (row.input_tokens + row.output_tokens) if row else 0,
        "web_searches": row.web_searches if row else 0,
        "request_limit": settings.ai_daily_requests,
        "token_limit": settings.ai_daily_tokens,
        "web_search_limit": settings.ai_daily_web_searches,
    }
