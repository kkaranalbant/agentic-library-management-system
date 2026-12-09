from contextlib import contextmanager
from uuid import UUID

from sqlalchemy.exc import SQLAlchemyError

from app.core.database import get_db
from app.exception.conversation_exceptions import (
    ConversationConflict,
    ConversationNotFound,
    ConversationServiceError,
)
from app.model.models import Conversation
from app.repo import conversation_repo
from app.schema.conversation_schemas import (
    ApprovalRequest,
    ChatMessage,
    ChatResponse,
    ConversationResponse,
)
from app.service import agent_service


def create_conversation(user_id: int, title: str = "New conversation") -> ConversationResponse:
    try:
        with get_db() as db:
            conversation = Conversation(user_id=user_id, title=title)
            conversation_repo.add_conversation(db, conversation)
            db.flush()
            db.refresh(conversation)
            response = ConversationResponse.model_validate(conversation)
            db.commit()
            return response
    except SQLAlchemyError as ex:
        raise ConversationServiceError("Unable to create conversation.") from ex


def get_user_conversation(user_id: int, conversation_id: UUID) -> ConversationResponse:
    try:
        with get_db() as db:
            conversation = conversation_repo.get_user_conversation(db, user_id, conversation_id)
            if conversation is None:
                raise ConversationNotFound("Conversation not found.")
            return ConversationResponse.model_validate(conversation)
    except SQLAlchemyError as ex:
        raise ConversationServiceError("Unable to load conversation.") from ex


def get_user_conversations(user_id: int) -> list[ConversationResponse]:
    try:
        with get_db() as db:
            return [
                ConversationResponse.model_validate(c)
                for c in conversation_repo.get_user_conversations(db, user_id)
            ]
    except SQLAlchemyError as ex:
        raise ConversationServiceError("Unable to list conversations.") from ex


@contextmanager
def lock_conversation(user_id: int, conversation_id: UUID):
    with get_db() as db, db.begin():
        try:
            conversation = conversation_repo.get_user_conversation(
                db, user_id, conversation_id, lock=True
            )
        except SQLAlchemyError as ex:
            if getattr(getattr(ex, "orig", None), "sqlstate", None) == "55P03":
                raise ConversationConflict(
                    "Another request is running in this conversation."
                ) from ex
            raise
        if conversation is None:
            raise ConversationNotFound("Conversation not found.")
        yield


@contextmanager
def agent_operation():
    try:
        yield
    except ConversationServiceError:
        raise
    except Exception as ex:
        raise ConversationServiceError("Conversation agent operation failed.") from ex


def run_turn(
    agent,
    user_id: int,
    conversation_id: UUID,
    *,
    message: str | None = None,
    approval: ApprovalRequest | None = None,
) -> ChatResponse:
    with agent_operation(), lock_conversation(user_id, conversation_id):
        return agent_service.run_turn(
            agent, user_id, conversation_id, message=message, approval=approval
        )


def get_status(agent, user_id: int, conversation_id: UUID) -> ChatResponse:
    get_user_conversation(user_id, conversation_id)
    with agent_operation():
        return agent_service.get_status(agent, conversation_id)


def get_history(agent, user_id: int, conversation_id: UUID) -> list[ChatMessage]:
    get_user_conversation(user_id, conversation_id)
    with agent_operation():
        return agent_service.get_history(agent, conversation_id)
