from datetime import datetime

from pydantic import BaseModel

from app.schemas.conversation import ConversationOut
from app.schemas.document import DocumentOut


class Activity(BaseModel):
    text: str
    time: datetime


class DashboardStats(BaseModel):
    total_documents: int
    indexed_documents: int
    total_queries: int
    storage_bytes: int
    status: str  # "empty", "processing" or "ready"
    recent_documents: list[DocumentOut]
    recent_conversations: list[ConversationOut]
    recent_activity: list[Activity]