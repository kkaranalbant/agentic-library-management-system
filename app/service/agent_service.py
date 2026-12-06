from uuid import UUID

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command

from app.agent.agent import public_answer
from app.agent.custom_context import UserContext
from app.exception.conversation_exceptions import ConversationConflict
from app.schema.conversation_schemas import ApprovalRequest, ChatMessage, ChatResponse, LoanApproval
from app.service import conversation_service


def thread_config(conversation_id: UUID) -> dict:
    return {"configurable": {"thread_id": str(conversation_id)}, "recursion_limit": 40}


def thread_response(snapshot, conversation_id: UUID) -> ChatResponse:
    common = {
        "conversation_id": conversation_id,
        "selected_book_id": snapshot.values.get("selected_book_id"),
    }
    if snapshot.interrupts:
        pending = snapshot.interrupts[0]
        return ChatResponse(
            **common,
            status="approval_required",
            approval=LoanApproval(id=pending.id, **pending.value),
        )
    if snapshot.next:
        return ChatResponse(**common, status="retry_available")
    messages = snapshot.values.get("messages", [])
    if messages and isinstance(messages[-1], AIMessage) and not messages[-1].tool_calls:
        return ChatResponse(
            **common,
            status="completed",
            message=public_answer(messages[-1]),
            loan_result=snapshot.values.get("loan_result"),
        )
    return ChatResponse(**common, status="ready")


def run_turn(
    agent,
    user_id: int,
    conversation_id: UUID,
    *,
    message: str | None = None,
    approval: ApprovalRequest | None = None,
) -> ChatResponse:
    with conversation_service.lock_conversation(user_id, conversation_id):
        config = thread_config(conversation_id)
        snapshot = agent.get_state(config)
        graph_input = None
        if approval is not None:
            if not snapshot.interrupts or snapshot.interrupts[0].id != approval.approval_id:
                raise ConversationConflict("This approval is no longer pending.")
            graph_input = Command(resume={approval.approval_id: approval.decision})
        elif message is not None:
            if snapshot.next or snapshot.interrupts:
                raise ConversationConflict("Resolve the pending turn before sending a new message.")
            graph_input = {"messages": [HumanMessage(content=message)]}
        elif not snapshot.next or snapshot.interrupts:
            raise ConversationConflict("There is no failed turn to retry.")

        agent.invoke(graph_input, config=config, context=UserContext(user_id), durability="sync")
        return thread_response(agent.get_state(config), conversation_id)


def get_status(agent, user_id: int, conversation_id: UUID) -> ChatResponse:
    conversation_service.get_user_conversation(user_id, conversation_id)
    return thread_response(agent.get_state(thread_config(conversation_id)), conversation_id)


def get_history(agent, user_id: int, conversation_id: UUID) -> list[ChatMessage]:
    conversation_service.get_user_conversation(user_id, conversation_id)
    snapshot = agent.get_state(thread_config(conversation_id))
    history = []
    for message in snapshot.values.get("messages", []):
        if isinstance(message, HumanMessage):
            history.append(ChatMessage(role="user", content=message.text))
        elif (
            isinstance(message, AIMessage)
            and not message.tool_calls
            and (answer := public_answer(message))
        ):
            history.append(ChatMessage(role="assistant", content=answer))
    return history
