from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models import Conversation, Document, Message
from app.schemas.dashboard import Activity, DashboardStats

router = APIRouter(prefix="/api/v1", tags=["dashboard"])

ACTIVITY_LABELS = {"indexed": "Indexed", "failed": "Failed to process"}


def recent_activity(db: Session) -> list[Activity]:
    events = []
    documents = select(Document).order_by(Document.updated_at.desc()).limit(8)
    for document in db.scalars(documents):
        name = document.filename
        events.append(Activity(text=f"Uploaded {name}", time=document.created_at))
        label = ACTIVITY_LABELS.get(document.status)
        if label:
            events.append(Activity(text=f"{label} {name}", time=document.updated_at))

    questions = (
        select(Message)
        .where(Message.role == "user")
        .order_by(Message.created_at.desc())
        .limit(8)
    )
    for message in db.scalars(questions):
        text = f"Asked: {message.content[:80]}"
        events.append(Activity(text=text, time=message.created_at))

    return sorted(events, key=lambda event: event.time, reverse=True)[:8]


@router.get("/stats", response_model=DashboardStats)
def get_stats(db: Session = Depends(get_db)):
    by_status = select(Document.status, func.count()).group_by(Document.status)
    counts = dict(db.execute(by_status).all())
    processing = counts.get("uploaded", 0) + counts.get("processing", 0)
    indexed = counts.get("indexed", 0)
    status = "processing" if processing else "ready" if indexed else "empty"

    questions = select(func.count()).select_from(Message).where(Message.role == "user")
    return DashboardStats(
        total_documents=sum(counts.values()),
        indexed_documents=indexed,
        total_queries=db.scalar(questions),
        storage_bytes=db.scalar(select(func.sum(Document.file_size))) or 0,
        status=status,
        recent_documents=db.scalars(
            select(Document).order_by(Document.created_at.desc()).limit(5)
        ).all(),
        recent_conversations=db.scalars(
            select(Conversation).order_by(Conversation.created_at.desc()).limit(5)
        ).all(),
        recent_activity=recent_activity(db),
    )