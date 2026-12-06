from typing import Literal
from uuid import UUID

from app.core.database import get_db
from app.model.loan_action import LoanAction
from app.model.models import BookStatus
from app.repo import book_repo

LoanOperation = Literal["borrow", "return"]


def apply_loan_action(
    user_id: int, book_id: int, action: LoanOperation, operation_id: UUID
) -> dict:
    with get_db() as db, db.begin():
        book = book_repo.get_book_by_id(db, book_id, lock=True)
        if book is None:
            return {"success": False, "message": "Book not found."}

        previous = db.get(LoanAction, operation_id)
        if previous is not None:
            if (previous.user_id, previous.book_id, previous.action) != (user_id, book_id, action):
                raise ValueError("Loan operation identity does not match.")
            return {"success": previous.success, "message": previous.message}

        if action == "borrow" and book.book_status != BookStatus.AVAILABLE:
            success, message = False, "This book is already on loan."
        elif action == "return" and book.user_id != user_id:
            success, message = False, "This book is not on loan to your account."
        elif action == "borrow":
            book.book_status, book.user_id = BookStatus.RENTED, user_id
            success, message = True, f"Borrowed: {book.name}"
        else:
            book.book_status, book.user_id = BookStatus.AVAILABLE, None
            success, message = True, f"Returned: {book.name}"

        db.add(
            LoanAction(
                id=operation_id,
                user_id=user_id,
                book_id=book_id,
                action=action,
                success=success,
                message=message,
            )
        )
        return {"success": success, "message": message}
