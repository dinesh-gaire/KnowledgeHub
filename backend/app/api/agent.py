from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.schemas.research import AgentRequest, AgentResponse
from app.services.agent_service import run_agent

router = APIRouter(prefix="/api/v1/agent", tags=["agent"])


@router.post("/execute", response_model=AgentResponse)
def execute(body: AgentRequest, db: Session = Depends(get_db)):
    return run_agent(db, body.request)