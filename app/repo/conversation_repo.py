from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.model.conversation import Conversation


def add_conversation(db: Session, conversation: Conversation) -> None:
    db.add(conversation)


def get_user_conversation(
    db: Session, user_id: int, conversation_id: UUID, *, lock: bool = False
) -> Conversation | None:
    query = select(Conversation).where(
        Conversation.id == conversation_id,
        Conversation.user_id == user_id,
    )
    return db.scalar(query.with_for_update(nowait=True) if lock else query)


def get_user_conversations(db: Session, user_id: int) -> list[Conversation]:
    return list(
        db.scalars(
            select(Conversation)
            .where(Conversation.user_id == user_id)
            .order_by(Conversation.created_at.desc(), Conversation.id)
        ).all()
    )
