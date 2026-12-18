"""Application errors, and the handlers that turn every failure into the same JSON shape."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import InterfaceError, OperationalError
from starlette.exceptions import HTTPException

from app.schemas import ErrorBody, ErrorDetail, ErrorResponse

logger = logging.getLogger(__name__)


class AppError(Exception):
    status_code = 400
    code = "bad_request"

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class DocumentNotFound(AppError):
    status_code = 404
    code = "document_not_found"

    def __init__(self, document_id: int) -> None:
        super().__init__(f"Document {document_id} does not exist.")


class ConversationNotFound(AppError):
    status_code = 404
    code = "conversation_not_found"

    def __init__(self, conversation_id: int) -> None:
        super().__init__(f"Conversation {conversation_id} does not exist.")


class PlanNotFound(AppError):
    status_code = 404
    code = "plan_not_found"

    def __init__(self, plan_id: int) -> None:
        super().__init__(f"Plan {plan_id} does not exist.")


class TaskNotFound(AppError):
    status_code = 404
    code = "task_not_found"

    def __init__(self, task_id: int) -> None:
        super().__init__(f"Task {task_id} does not exist.")


class ApprovalNotFound(AppError):
    status_code = 404
    code = "approval_not_found"

    def __init__(self, approval_id: int) -> None:
        super().__init__(f"Approval {approval_id} does not exist.")


class ApprovalAlreadyDecided(AppError):
    status_code = 409
    code = "approval_already_decided"

    def __init__(self, status: str) -> None:
        super().__init__(f"This proposal was already {status}.")


class AILimitReached(AppError):
    status_code = 429
    code = "ai_limit_reached"


class TooManyAttempts(AppError):
    status_code = 429
    code = "too_many_attempts"


class UnsupportedFileType(AppError):
    status_code = 415
    code = "unsupported_file_type"


class FileTooLarge(AppError):
    status_code = 413
    code = "file_too_large"


class EmptyFile(AppError):
    status_code = 422
    code = "empty_file"


class NotAuthenticated(AppError):
    status_code = 401
    code = "not_authenticated"

    def __init__(self, message: str = "Sign in to continue.") -> None:
        super().__init__(message)


class InvalidCredentials(AppError):
    status_code = 401
    code = "invalid_credentials"

    def __init__(self) -> None:
        # The same message for an unknown email and a wrong password, so neither leaks.
        super().__init__("The email or password is incorrect.")


class EmailTaken(AppError):
    status_code = 409
    code = "email_taken"

    def __init__(self) -> None:
        super().__init__("An account with this email already exists.")


class AIUnavailable(AppError):
    status_code = 503
    code = "ai_unavailable"


class AIRequestFailed(AppError):
    status_code = 502
    code = "ai_request_failed"


class ExtractionError(Exception):
    """No text could be read from a file. The message is shown to the user."""


def error_response(
    status_code: int, code: str, message: str, details: list[ErrorDetail] | None = None
) -> JSONResponse:
    body = ErrorResponse(error=ErrorBody(code=code, message=message, details=details or []))
    return JSONResponse(status_code=status_code, content=body.model_dump())


async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
    response = error_response(exc.status_code, exc.code, exc.message)
    if exc.status_code == 401:
        response.headers["WWW-Authenticate"] = "Bearer"
    return response


async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
    details = [
        ErrorDetail(
            # loc starts with where the value came from ("body", "path"), which callers know.
            field=".".join(str(part) for part in err["loc"][1:]) or str(err["loc"][0]),
            message=err["msg"],
        )
        for err in exc.errors()
    ]
    return error_response(422, "validation_error", "The request is not valid.", details)


async def handle_http_exception(_: Request, exc: HTTPException) -> JSONResponse:
    response = error_response(exc.status_code, "http_error", str(exc.detail))
    response.headers.update(exc.headers or {})
    return response


async def handle_database_error(_: Request, exc: Exception) -> JSONResponse:
    logger.error("Database error: %s", exc)
    return error_response(503, "database_unavailable", "The database is not available right now.")


async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    # Starlette re-raises after this, so the traceback still reaches the server log.
    return error_response(500, "internal_error", "Something went wrong on the server.")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppError, handle_app_error)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(HTTPException, handle_http_exception)
    app.add_exception_handler(OperationalError, handle_database_error)
    app.add_exception_handler(InterfaceError, handle_database_error)
    app.add_exception_handler(Exception, handle_unexpected_error)
