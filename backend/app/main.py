import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import models  # noqa: F401  (registers the database tables)
from app.api import agent, chat, dashboard, documents, research, system
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.core.rate_limit import register_rate_limit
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
register_rate_limit(app)
app.include_router(system.router)
app.include_router(documents.router)
app.include_router(chat.router)
app.include_router(research.router)
app.include_router(agent.router)
app.include_router(dashboard.router)

# Mounted last, so it never hides an API route
FRONTEND_DIR = Path(__file__).resolve().parents[2] / "frontend"
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")