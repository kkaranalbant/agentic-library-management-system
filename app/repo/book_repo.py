from sqlalchemy import select
from sqlalchemy.orm import Session

from app.model.models import Book, BookStatus

PAGE_SIZE = 12


def get_book_by_id(db: Session, book_id: int, *, lock: bool = False) -> Book | None:
    return db.get(Book, book_id, with_for_update=lock)


def search_books(
    db: Session,
    *,
    title: str | None = None,
    author: str | None = None,
    available_only: bool = False,
    after_id: int = 0,
) -> list[Book]:
    query = select(Book).where(Book.id > after_id).order_by(Book.id).limit(PAGE_SIZE + 1)
    if title:
        query = query.where(Book.name.icontains(title, autoescape=True))
    if author:
        query = query.where(Book.author.icontains(author, autoescape=True))
    if available_only:
        query = query.where(Book.book_status == BookStatus.AVAILABLE)
    return list(db.scalars(query))
