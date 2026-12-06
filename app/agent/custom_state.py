from typing import NotRequired

from langgraph.graph import MessagesState


class LibraryState(MessagesState):
    selected_book_id: NotRequired[int | None]
    model_calls: NotRequired[int]
    operation_id: NotRequired[str]
    route: NotRequired[str]
    loan_proposal: NotRequired[dict]
    loan_result: NotRequired[dict | None]
