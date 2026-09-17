import uuid

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.exceptions import AppError
from app.models import Conversation, Message
from app.models.conversation import utc_now
from app.services.rag_service import RagAnswer, answer_question


def get_conversation(db: Session, conversation_id: uuid.UUID) -> Conversation:
    conversation = db.get(Conversation, conversation_id)
    if conversation is None:
        raise AppError("Conversation not found", status_code=404)
    return conversation


def ask(
    db: Session,
    question: str,
    conversation_id: uuid.UUID | None,
    document_ids: list[uuid.UUID] | None,
) -> tuple[Message, RagAnswer]:
    """Answer a question and save both sides of the exchange."""
    if conversation_id:
        conversation = get_conversation(db, conversation_id)
    else:
        conversation = Conversation(title=question[:80])

    # Only recent messages, so long chats don't use more and more tokens
    history = conversation.messages[-settings.history_limit :]
    asked_at = utc_now()
    result = answer_question(question, history, document_ids)

    # Saved only after success, so a failed request leaves no half conversation
    reply = Message(role="assistant", content=result.answer, sources=result.sources)
    conversation.messages.append(
        Message(role="user", content=question, created_at=asked_at)
    )
    conversation.messages.append(reply)
    db.add(conversation)
    db.commit()
    return reply, result


def delete_conversation(db: Session, conversation_id: uuid.UUID) -> None:
    db.delete(get_conversation(db, conversation_id))
    db.commit()


def set_feedback(db: Session, message_id: uuid.UUID, rating: str) -> None:
    message = db.get(Message, message_id)
    if message is None or message.role != "assistant":
        raise AppError("Answer not found", status_code=404)
    message.feedback = rating
    db.commit()