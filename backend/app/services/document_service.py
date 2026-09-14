import hashlib
import uuid
from pathlib import PurePath

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.vector_store import delete_chunks
from app.core.config import settings
from app.core.exceptions import AppError
from app.models import Document
from app.storage.file_storage import get_storage

BUSY_STATUSES = {"uploaded", "processing"}


def get_document(db: Session, document_id: uuid.UUID) -> Document:
    document = db.get(Document, document_id)
    if document is None:
        raise AppError("Document not found", status_code=404)
    return document


def ensure_not_busy(document: Document) -> None:
    if document.status in BUSY_STATUSES:
        raise AppError("Document is still being processed", status_code=409)


def create_document(db: Session, filename: str, data: bytes) -> Document:
    """Validate an upload, store the file and save its metadata."""
    filename = PurePath(filename).name[-255:]
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise AppError(
            f"File is larger than {settings.max_upload_mb} MB", status_code=413
        )
    if not filename.lower().endswith(".pdf") or not data.startswith(b"%PDF-"):
        raise AppError("Only PDF files are allowed", status_code=415)

    checksum = hashlib.sha256(data).hexdigest()
    existing = db.scalar(select(Document).where(Document.checksum == checksum))
    if existing:
        raise AppError(
            f"This file was already uploaded as {existing.filename}", status_code=409
        )

    document_id = uuid.uuid4()
    key = f"documents/{document_id}.pdf"  # never built from the user's filename
    get_storage().save(key, data)

    document = Document(
        id=document_id,
        filename=filename,
        s3_key=key,
        file_size=len(data),
        checksum=checksum,
    )
    db.add(document)
    db.commit()
    return document


def delete_document(db: Session, document_id: uuid.UUID) -> None:
    document = get_document(db, document_id)
    ensure_not_busy(document)
    delete_chunks(document.id)
    get_storage().delete(document.s3_key)
    db.delete(document)
    db.commit()