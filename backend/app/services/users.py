from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth import hash_password, password_hash, verify_password
from app.exceptions import EmailTaken, InvalidCredentials
from app.models import Document, User
from app.schemas import LoginRequest, RegisterRequest

# Checked against when the email is unknown, so a failed login takes the same time either way.
_DUMMY_HASH = password_hash.hash("not-a-real-password")


async def register(session: AsyncSession, request: RegisterRequest) -> User:
    user = User(name=request.name, email=request.email, password_hash=hash_password(request.password))
    session.add(user)
    try:
        await session.flush()
    except IntegrityError as exc:
        await session.rollback()
        raise EmailTaken() from exc

    # Documents uploaded before accounts existed belong to whoever signs up first.
    if await session.scalar(select(func.count()).select_from(User)) == 1:
        await session.execute(
            update(Document).where(Document.owner_id.is_(None)).values(owner_id=user.id)
        )

    await session.commit()
    return user


async def authenticate(session: AsyncSession, request: LoginRequest) -> User:
    user = await session.scalar(select(User).where(User.email == request.email))
    if user is None:
        verify_password(request.password, _DUMMY_HASH)
        raise InvalidCredentials()
    if not verify_password(request.password, user.password_hash):
        raise InvalidCredentials()
    return user
