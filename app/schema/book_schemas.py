from pydantic import BaseModel, ConfigDict

from app.model.models import BookStatus


class BookLLMResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    author: str
    book_status: BookStatus
