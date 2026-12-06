from datetime import datetime
from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints


class ConversationCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    title: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)
    ] = "New conversation"


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    user_id: int
    title: str
    created_at: datetime


class ChatRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class LoanApproval(BaseModel):
    id: str
    action: Literal["borrow", "return"]
    book_id: int
    book_name: str
    author: str


class ApprovalRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    approval_id: str = Field(min_length=1, max_length=128)
    decision: Literal["approve", "reject"]


class LoanResult(BaseModel):
    success: bool
    message: str


class ChatResponse(BaseModel):
    conversation_id: UUID
    status: Literal["completed", "approval_required", "retry_available", "ready"]
    message: str | None = None
    selected_book_id: int | None = None
    approval: LoanApproval | None = None
    loan_result: LoanResult | None = None


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str
