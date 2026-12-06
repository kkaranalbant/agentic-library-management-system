from typing import Annotated
from uuid import UUID

from langchain_core.messages import ToolMessage
from langchain_core.tools import tool
from langgraph.prebuilt import ToolRuntime
from langgraph.types import Command
from pydantic import Field

from app.agent.custom_context import UserContext
from app.agent.custom_state import LibraryState
from app.core.database import get_db
from app.repo import book_repo, user_repo
from app.schema.book_schemas import BookLLMResponse
from app.schema.user_schemas import UserLLMResponse
from app.service.book_service import apply_loan_action

BookId = Annotated[int, Field(gt=0, le=2147483647)]
SearchText = Annotated[str, Field(min_length=1, max_length=120)]


def book_details(book):
    return BookLLMResponse.model_validate(book).model_dump(mode="json")


@tool
def search_catalog(
    title: SearchText | None = None,
    author: SearchText | None = None,
    available_only: bool = False,
    after_id: Annotated[int, Field(ge=0, le=2147483647)] = 0,
) -> dict:
    """Search the catalog by partial title, author, or availability. Use next_after_id for the next page."""
    with get_db() as db:
        books = book_repo.search_books(
            db, title=title, author=author, available_only=available_only, after_id=after_id
        )
        page = books[: book_repo.PAGE_SIZE]
        return {
            "books": [book_details(book) for book in page],
            "next_after_id": page[-1].id if len(books) > book_repo.PAGE_SIZE else None,
        }


@tool
def get_book_by_id(book_id: BookId) -> dict:
    """Look up a catalog book by ID and check current availability."""
    with get_db() as db:
        book = book_repo.get_book_by_id(db, book_id)
        return book_details(book) if book else {"error": "Book not found."}


@tool
def get_current_user(runtime: ToolRuntime[UserContext, LibraryState]) -> dict:
    """Get the authenticated user's profile and current loans."""
    with get_db() as db:
        user = user_repo.get_user_by_id(db, runtime.context.user_id)
        if user is None:
            return {"error": "User not found."}
        return UserLLMResponse.model_validate(user).model_dump(mode="json")


@tool
def select_book(book_id: BookId, runtime: ToolRuntime[UserContext, LibraryState]) -> Command | dict:
    """Save a catalog book as the selection for this conversation."""
    with get_db() as db:
        book = book_repo.get_book_by_id(db, book_id)
        if book is None:
            return {"error": "Book not found."}
        return Command(
            update={
                "selected_book_id": book.id,
                "messages": [
                    ToolMessage(
                        content=BookLLMResponse.model_validate(book).model_dump_json(),
                        tool_call_id=runtime.tool_call_id,
                    )
                ],
            }
        )


@tool
def get_selected_book(runtime: ToolRuntime[UserContext, LibraryState]) -> dict:
    """Retrieve the selected book and its current availability."""
    book_id = runtime.state.get("selected_book_id")
    if book_id is None:
        return {"error": "No book is selected."}
    return get_book_by_id.invoke({"book_id": book_id})


@tool
def clear_selected_book(runtime: ToolRuntime[UserContext, LibraryState]) -> Command:
    """Clear the selection for this conversation."""
    return Command(
        update={
            "selected_book_id": None,
            "messages": [
                ToolMessage(content="Selection cleared.", tool_call_id=runtime.tool_call_id)
            ],
        }
    )


@tool
def borrow_book(book_id: BookId, runtime: ToolRuntime[UserContext, LibraryState]) -> dict:
    """Request approval to borrow one identified book for the authenticated user."""
    return apply_loan_action(
        runtime.context.user_id, book_id, "borrow", UUID(runtime.state["operation_id"])
    )


@tool
def unborrow_book(book_id: BookId, runtime: ToolRuntime[UserContext, LibraryState]) -> dict:
    """Request approval to return one identified book on loan to the authenticated user."""
    return apply_loan_action(
        runtime.context.user_id, book_id, "return", UUID(runtime.state["operation_id"])
    )


CATALOG_TOOLS = (
    search_catalog,
    get_book_by_id,
    get_current_user,
    select_book,
    get_selected_book,
    clear_selected_book,
)
LOAN_TOOLS = (borrow_book, unborrow_book)
