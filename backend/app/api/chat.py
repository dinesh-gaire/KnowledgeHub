from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models import Conversation
from app.schemas.conversation import ConversationOut

router = APIRouter(prefix="/api/v1", tags=["chat"])


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(db: Session = Depends(get_db)):
    query = select(Conversation).order_by(Conversation.created_at.desc())
    return db.scalars(query).all()