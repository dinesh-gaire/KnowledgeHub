import uuid
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

Question = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]


class ChatRequest(BaseModel):
    question: Question
    conversation_id: uuid.UUID | None = None  # leave out to start a new chat
    document_ids: list[uuid.UUID] | None = Field(default=None, max_length=20)


class Source(BaseModel):
    number: int
    document_id: uuid.UUID
    filename: str
    page_number: int
    chunk_id: str
    relevance_score: float | None  # None when the whole document was read
    content: str


class ChatResponse(BaseModel):
    conversation_id: uuid.UUID
    message_id: uuid.UUID
    answer: str
    sources: list[Source]
    retrieval_count: int
    search_query: str


class FeedbackRequest(BaseModel):
    rating: Literal["up", "down"]