from uuid import UUID

from fastapi import APIRouter, Request

from app.core.auth_dependencies import AuthenticatedUser
from app.schema.conversation_schemas import (
    ApprovalRequest,
    ChatMessage,
    ChatRequest,
    ChatResponse,
    ConversationCreate,
    ConversationResponse,
)
from app.service import conversation_service

router = APIRouter(prefix="/conversations", tags=["Conversations"])


@router.post("", response_model=ConversationResponse, status_code=201)
def create_conversation(body: ConversationCreate, user: AuthenticatedUser) -> ConversationResponse:
    return conversation_service.create_conversation(user.id, body.title)


@router.get("", response_model=list[ConversationResponse])
def list_conversations(user: AuthenticatedUser) -> list[ConversationResponse]:
    return conversation_service.get_user_conversations(user.id)


@router.post("/{conversation_id}/messages", response_model=ChatResponse)
def send_message(
    conversation_id: UUID, body: ChatRequest, user: AuthenticatedUser, request: Request
) -> ChatResponse:
    return conversation_service.run_turn(
        request.app.state.library_agent, user.id, conversation_id, message=body.message
    )


@router.post("/{conversation_id}/approval", response_model=ChatResponse)
def decide_approval(
    conversation_id: UUID, body: ApprovalRequest, user: AuthenticatedUser, request: Request
) -> ChatResponse:
    return conversation_service.run_turn(
        request.app.state.library_agent, user.id, conversation_id, approval=body
    )


@router.post("/{conversation_id}/retry", response_model=ChatResponse)
def retry_turn(conversation_id: UUID, user: AuthenticatedUser, request: Request) -> ChatResponse:
    return conversation_service.run_turn(request.app.state.library_agent, user.id, conversation_id)


@router.get("/{conversation_id}/status", response_model=ChatResponse)
def get_status(conversation_id: UUID, user: AuthenticatedUser, request: Request) -> ChatResponse:
    return conversation_service.get_status(
        request.app.state.library_agent, user.id, conversation_id
    )


@router.get("/{conversation_id}/messages", response_model=list[ChatMessage])
def get_messages(
    conversation_id: UUID, user: AuthenticatedUser, request: Request
) -> list[ChatMessage]:
    return conversation_service.get_history(
        request.app.state.library_agent, user.id, conversation_id
    )
