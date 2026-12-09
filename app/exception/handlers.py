import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.exception.conversation_exceptions import (
    ConversationConflict,
    ConversationNotFound,
    ConversationServiceError,
)
from app.exception.exceptions import (
    AuthenticationUnavailable,
    DatabaseUnavailable,
    InvalidCredentials,
    UsernameAlreadyRegistered,
)

logger = logging.getLogger(__name__)


def register_exception_handlers(app: FastAPI) -> None:
    def handler(status: int, detail: str | None = None, headers: dict[str, str] | None = None):
        async def respond(request: Request, exc: Exception) -> JSONResponse:
            if status >= 500:
                logger.error(
                    "Request failed: %s %s", request.method, request.url.path, exc_info=exc
                )
            return JSONResponse({"detail": detail or str(exc)}, status_code=status, headers=headers)

        return respond

    app.add_exception_handler(ConversationNotFound, handler(404))
    app.add_exception_handler(ConversationConflict, handler(409))
    app.add_exception_handler(UsernameAlreadyRegistered, handler(409))
    app.add_exception_handler(
        InvalidCredentials,
        handler(401, "Invalid or expired credentials.", {"WWW-Authenticate": "Bearer"}),
    )
    app.add_exception_handler(
        AuthenticationUnavailable, handler(503, "Authentication service unavailable.")
    )
    app.add_exception_handler(
        ConversationServiceError, handler(503, "Conversation service unavailable.")
    )
    app.add_exception_handler(DatabaseUnavailable, handler(503, "Database unavailable."))
