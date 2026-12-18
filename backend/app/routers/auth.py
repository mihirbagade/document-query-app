from fastapi import APIRouter, Request, Response, status

from app.auth import SESSION_COOKIE, CurrentUser, create_access_token
from app.config import get_settings
from app.database import SessionDep
from app.exceptions import InvalidCredentials
from app.models import User
from app.schemas import ErrorResponse, LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.services import users
from app.services.ratelimit import FailureLimiter

router = APIRouter(prefix="/auth", tags=["auth"])

_settings = get_settings()
# Wrong passwords per account and address, and new accounts per address.
login_limiter = FailureLimiter(_settings.login_max_failures, _settings.login_window_minutes * 60)
register_limiter = FailureLimiter(10, 60 * 60)


def _address(request: Request) -> str:
    # Behind a proxy this is the proxy's address, so configure it to pass the real one on.
    return request.client.host if request.client else "unknown"


def sign_in(response: Response, user: User) -> TokenResponse:
    """Start a session: an HttpOnly cookie for the browser, and the token for API clients."""
    token, expires_in = create_access_token(user.id)
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=expires_in,
        httponly=True,  # Page scripts cannot read it, so an injected script cannot steal it.
        samesite="strict",  # Other sites cannot make the browser send it.
        secure=get_settings().cookie_secure,
        path="/",
    )
    return TokenResponse(
        access_token=token, expires_in=expires_in, user=UserOut.model_validate(user)
    )


@router.post(
    "/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
    responses={code: {"model": ErrorResponse} for code in (409, 429)},
)
async def register(
    payload: RegisterRequest, request: Request, response: Response, session: SessionDep
) -> TokenResponse:
    """Create an account and sign in."""
    key = _address(request)
    register_limiter.check(key)
    register_limiter.fail(key)  # Every attempt counts, so accounts cannot be created in bulk.
    return sign_in(response, await users.register(session, payload))


@router.post(
    "/login",
    response_model=TokenResponse,
    responses={code: {"model": ErrorResponse} for code in (401, 429)},
)
async def login(
    payload: LoginRequest, request: Request, response: Response, session: SessionDep
) -> TokenResponse:
    key = f"{_address(request)}|{payload.email}"
    login_limiter.check(key)
    try:
        user = await users.authenticate(session, payload)
    except InvalidCredentials:
        login_limiter.fail(key)
        raise
    login_limiter.reset(key)
    return sign_in(response, user)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(response: Response) -> None:
    response.delete_cookie(SESSION_COOKIE, path="/", samesite="strict")


@router.get("/me", response_model=UserOut, responses={401: {"model": ErrorResponse}})
async def me(user: CurrentUser) -> User:
    return user
