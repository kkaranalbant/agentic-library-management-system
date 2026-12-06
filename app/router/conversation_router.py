import logging
from uuid import UUID

from fastapi import APIRouter, HTTPException, Request

from app.core.auth_dependencies import AuthenticatedUser
from app.exception.conversation_exceptions import (
    ConversationConflict,
    ConversationNotFound,
    ConversationServiceError,
)
from app.schema.conversation_schemas import (
    ApprovalRequest,
    ChatMessage,
    ChatRequest,
    ChatResponse,
    ConversationCreate,
    ConversationResponse,
)
from app.service import agent_service, conversation_service

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/conversations", tags=["Conversations"])


def service_error(ex: Exception) -> HTTPException:
    if isinstance(ex, ConversationNotFound):
        return HTTPException(status_code=404, detail=str(ex))
    if isinstance(ex, ConversationConflict):
        return HTTPException(status_code=409, detail=str(ex))
    logger.exception("Conversation request failed")
    return HTTPException(status_code=503, detail="Conversation service unavailable.")


@router.post("", response_model=ConversationResponse, status_code=201)
def create_conversation(body: ConversationCreate, user: AuthenticatedUser) -> ConversationResponse:
    try:
        return conversation_service.create_conversation(user.id, body.title)
    except ConversationServiceError as ex:
        raise service_error(ex) from ex


@router.get("", response_model=list[ConversationResponse])
def list_conversations(user: AuthenticatedUser) -> list[ConversationResponse]:
    try:
        return conversation_service.get_user_conversations(user.id)
    except ConversationServiceError as ex:
        raise service_error(ex) from ex


@router.post("/{conversation_id}/messages", response_model=ChatResponse)
def send_message(
    conversation_id: UUID, body: ChatRequest, user: AuthenticatedUser, request: Request
) -> ChatResponse:
    try:
        return agent_service.run_turn(
            request.app.state.library_agent, user.id, conversation_id, message=body.message
        )
    except Exception as ex:
        raise service_error(ex) from ex


@router.post("/{conversation_id}/approval", response_model=ChatResponse)
def decide_approval(
    conversation_id: UUID, body: ApprovalRequest, user: AuthenticatedUser, request: Request
) -> ChatResponse:
    try:
        return agent_service.run_turn(
            request.app.state.library_agent, user.id, conversation_id, approval=body
        )
    except Exception as ex:
        raise service_error(ex) from ex


@router.post("/{conversation_id}/retry", response_model=ChatResponse)
def retry_turn(conversation_id: UUID, user: AuthenticatedUser, request: Request) -> ChatResponse:
    try:
        return agent_service.run_turn(request.app.state.library_agent, user.id, conversation_id)
    except Exception as ex:
        raise service_error(ex) from ex


@router.get("/{conversation_id}/status", response_model=ChatResponse)
def get_status(conversation_id: UUID, user: AuthenticatedUser, request: Request) -> ChatResponse:
    try:
        return agent_service.get_status(request.app.state.library_agent, user.id, conversation_id)
    except Exception as ex:
        raise service_error(ex) from ex


@router.get("/{conversation_id}/messages", response_model=list[ChatMessage])
def get_messages(
    conversation_id: UUID, user: AuthenticatedUser, request: Request
) -> list[ChatMessage]:
    try:
        return agent_service.get_history(request.app.state.library_agent, user.id, conversation_id)
    except Exception as ex:
        raise service_error(ex) from ex
