from collections.abc import AsyncIterator
from typing import Annotated

from alembic.config import Config
from alembic.script import ScriptDirectory
from fastapi import Depends
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.config import BACKEND_DIR, get_settings

settings = get_settings()

engine = create_async_engine(settings.database_url(), pool_pre_ping=True, pool_recycle=1800)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


SessionDep = Annotated[AsyncSession, Depends(get_session)]


async def create_database_if_missing() -> None:
    server = create_async_engine(settings.database_url(include_database=False))
    name = server.dialect.identifier_preparer.quote_identifier(settings.db_name)
    try:
        async with server.begin() as conn:
            exists = await conn.scalar(
                text("SELECT 1 FROM information_schema.schemata WHERE schema_name = :name"),
                {"name": settings.db_name},
            )
            if not exists:
                await conn.execute(text(f"CREATE DATABASE {name} CHARACTER SET utf8mb4"))
    finally:
        await server.dispose()


async def check_schema_is_current() -> None:
    """Refuse to start on a database that has not had the latest migrations applied.

    Tables are created and changed by Alembic only, so the code and the schema never drift.
    """
    head = ScriptDirectory.from_config(Config(BACKEND_DIR / "alembic.ini")).get_current_head()

    async with engine.connect() as conn:
        has_table = await conn.run_sync(lambda sync: inspect(sync).has_table("alembic_version"))
        current = (
            await conn.scalar(text("SELECT version_num FROM alembic_version"))
            if has_table
            else None
        )

    if current != head:
        raise RuntimeError(
            f"The database schema is at {current or 'no version'} but the code needs {head}. "
            "Back up the database, then run `alembic upgrade head` in the backend folder."
        )
