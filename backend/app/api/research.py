from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.research import (
    CompareRequest,
    ComparisonResponse,
    ExtractionResponse,
    ExtractRequest,
    ReportRequest,
    ReportResponse,
)
from app.services import research_service

router = APIRouter(prefix="/api/v1/research", tags=["research"])


@router.post("/compare", response_model=ComparisonResponse)
def compare(request: CompareRequest, db: Session = Depends(get_db)):
    result, sources = research_service.compare(
        db, request.document_ids, request.comparison_topic
    )
    return ComparisonResponse(**result.model_dump(), sources=sources)


@router.post("/extract", response_model=ExtractionResponse)
def extract(request: ExtractRequest, db: Session = Depends(get_db)):
    result, sources, truncated = research_service.extract(
        db, request.document_ids, request.instruction
    )
    return ExtractionResponse(
        **result.model_dump(), sources=sources, truncated=truncated
    )


@router.post("/report", response_model=ReportResponse)
def report(request: ReportRequest, db: Session = Depends(get_db)):
    result, sources = research_service.report(db, request.topic, request.document_ids)
    return ReportResponse(**result.model_dump(), sources=sources)