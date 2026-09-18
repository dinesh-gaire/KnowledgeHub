import uuid

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.models import Conversation
from app.schemas.chat import ChatRequest, ChatResponse, FeedbackRequest
from app.schemas.conversation import ConversationDetail, ConversationOut
from app.services import chat_service

router = APIRouter(prefix="/api/v1", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest, db: Session = Depends(get_db)):
    reply, result = chat_service.ask(
        db, request.question, request.conversation_id, request.document_ids
    )
    return ChatResponse(
        conversation_id=reply.conversation_id,
        message_id=reply.id,
        answer=result.answer,
        sources=result.sources,
        retrieval_count=result.retrieval_count,
        search_query=result.search_query,
    )


@router.get("/conversations", response_model=list[ConversationOut])
def list_conversations(db: Session = Depends(get_db)):
    query = select(Conversation).order_by(Conversation.created_at.desc())
    return db.scalars(query).all()


@router.get("/conversations/{conversation_id}", response_model=ConversationDetail)
def get_conversation(conversation_id: uuid.UUID, db: Session = Depends(get_db)):
    return chat_service.get_conversation(db, conversation_id)


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: uuid.UUID, db: Session = Depends(get_db)):
    chat_service.delete_conversation(db, conversation_id)


@router.post("/messages/{message_id}/feedback", status_code=204)
def give_feedback(
    message_id: uuid.UUID, request: FeedbackRequest, db: Session = Depends(get_db)
):
    chat_service.set_feedback(db, message_id, request.rating)