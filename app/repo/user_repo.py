from sqlalchemy import select
from sqlalchemy.orm import Session

from app.model.models import User


def get_user_by_id(db: Session, user_id: int) -> User | None:
    return db.get(User, user_id)


def get_user_by_username(db: Session, username: str) -> User | None:
    return db.scalar(select(User).where(User.username == username))


def add_user(db: Session, user: User) -> None:
    db.add(user)
