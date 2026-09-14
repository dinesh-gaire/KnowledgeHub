import uuid

from fastapi import APIRouter, BackgroundTasks, Depends, File, UploadFile
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.connection import get_db
from app.models import Document
from app.schemas.document import DocumentOut
from app.services import document_service
from app.services.ingestion_service import process_document

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentOut, status_code=202)
def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    # Read one byte past the limit, enough to know the file is too large
    data = file.file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    document = document_service.create_document(db, file.filename or "", data)
    background_tasks.add_task(process_document, document.id, db.get_bind())
    return document


@router.get("", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db)):
    return db.scalars(select(Document).order_by(Document.created_at.desc())).all()


@router.get("/{document_id}", response_model=DocumentOut)
def get_document(document_id: uuid.UUID, db: Session = Depends(get_db)):
    return document_service.get_document(db, document_id)


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: uuid.UUID, db: Session = Depends(get_db)):
    document_service.delete_document(db, document_id)


@router.post("/{document_id}/reprocess", response_model=DocumentOut, status_code=202)
def reprocess_document(
    document_id: uuid.UUID,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    document = document_service.get_document(db, document_id)
    document_service.ensure_not_busy(document)
    document.status = "uploaded"
    document.error_message = None
    db.commit()
    background_tasks.add_task(process_document, document.id, db.get_bind())
    return document