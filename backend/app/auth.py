"""Passwords, login tokens and the dependency that identifies the caller."""

from datetime import UTC, datetime, timedelta
from typing import Annotated

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pwdlib import PasswordHash

from app.config import get_settings
from app.database import SessionDep
from app.exceptions import NotAuthenticated
from app.models import User

ALGORITHM = "HS256"

# Argon2, with parameters the library keeps up to date.
password_hash = PasswordHash.recommended()

# auto_error=False so a missing token gets our error shape, not FastAPI's.
bearer = HTTPBearer(auto_error=False, description="The access_token from /api/auth/login.")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed: str) -> bool:
    return password_hash.verify(password, hashed)


def create_access_token(user_id: int) -> tuple[str, int]:
    """Return a signed token for the user and how many seconds it lasts."""
    settings = get_settings()
    lifetime = timedelta(minutes=settings.access_token_minutes)
    now = datetime.now(UTC)
    claims = {"sub": str(user_id), "iat": now, "exp": now + lifetime}
    return jwt.encode(claims, settings.jwt_secret, algorithm=ALGORITHM), int(
        lifetime.total_seconds()
    )


def read_user_id(token: str) -> int:
    try:
        claims = jwt.decode(
            token,
            get_settings().jwt_secret,
            algorithms=[ALGORITHM],
            options={"require": ["sub", "exp"]},
        )
        return int(claims["sub"])
    except jwt.ExpiredSignatureError as exc:
        raise NotAuthenticated("Your session has expired. Sign in again.") from exc
    except (jwt.InvalidTokenError, ValueError) as exc:
        raise NotAuthenticated() from exc


SESSION_COOKIE = "session"


async def get_current_user(
    request: Request,
    session: SessionDep,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> User:
    # The browser app signs in with an HttpOnly cookie; scripts and Postman send a Bearer token.
    token = credentials.credentials if credentials else request.cookies.get(SESSION_COOKIE)
    if token is None:
        raise NotAuthenticated()
    user = await session.get(User, read_user_id(token))
    if user is None:
        # The account was deleted after the token was issued.
        raise NotAuthenticated()
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
