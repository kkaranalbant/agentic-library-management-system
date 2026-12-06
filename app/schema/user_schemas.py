from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.schema.book_schemas import BookLLMResponse

Username = Annotated[str, StringConstraints(strip_whitespace=True, min_length=6, max_length=25)]


class UserRegisterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    username: Username
    password: str = Field(min_length=12, max_length=128)


class UserLLMResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    username: str
    books: list[BookLLMResponse]
