import logging
import uuid

from sqlalchemy import update
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.ai.vector_store import add_chunks, delete_chunks
from app.core.exceptions import AppError
from app.models import Document
from app.services.pdf_processing import extract_pages, split_pages
from app.storage.file_storage import get_storage

logger = logging.getLogger(__name__)


def process_document(document_id: uuid.UUID, bind: Engine) -> None:
    """Background task: extract, chunk, embed and index one document.

    It opens its own session because the request's session is already closed.
    """
    with Session(bind) as db:
        document = db.get(Document, document_id)
        if document is None:
            return

        document.status = "processing"
        db.commit()

        try:
            pages = extract_pages(get_storage().read(document.s3_key))
            chunks = split_pages(pages)
            delete_chunks(document.id)  # clears old vectors when reprocessing
            add_chunks(document.id, document.filename, chunks)
            document.page_count = len(pages)
            document.status = "indexed"
            document.error_message = None
            logger.info("Indexed %s (%d chunks)", document.id, len(chunks))
        except AppError as exc:
            document.status = "failed"
            document.error_message = exc.message
            logger.warning("Processing %s failed: %s", document.id, exc.message)
        except Exception:
            document.status = "failed"
            document.error_message = "Processing failed. Check the server logs."
            logger.exception("Processing %s failed", document.id)
        db.commit()


def fail_interrupted_documents(bind: Engine) -> None:
    """A restart kills background tasks, so mark unfinished documents as failed."""
    with Session(bind) as db:
        db.execute(
            update(Document)
            .where(Document.status.in_(["uploaded", "processing"]))
            .values(
                status="failed",
                error_message="Interrupted by a server restart. Please reprocess.",
            )
        )
        db.commit()