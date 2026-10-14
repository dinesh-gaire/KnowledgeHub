import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401  (registers the database tables)
from app.api import chat, documents, system, research, agent, dashboard
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.database.connection import Base, engine
from app.services.ingestion_service import fail_interrupted_documents

setup_logging(settings.log_level)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    Base.metadata.create_all(engine)  # creates any missing tables
    fail_interrupted_documents(engine)
    logger.info("%s started", settings.app_name)
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)
register_exception_handlers(app)
app.include_router(system.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(research.router)
app.include_router(agent.router)
app.include_router(dashboard.router)