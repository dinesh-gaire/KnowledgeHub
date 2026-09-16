import logging
from functools import lru_cache

from langchain_core.messages import BaseMessage
from langchain_google_genai import ChatGoogleGenerativeAI

from app.core.config import settings
from app.core.exceptions import AppError

logger = logging.getLogger(__name__)


@lru_cache
def get_llm() -> ChatGoogleGenerativeAI:
    if not settings.gemini_api_key:
        raise AppError("GEMINI_API_KEY is not set", status_code=503)
    return ChatGoogleGenerativeAI(
        model=settings.llm_model,
        google_api_key=settings.gemini_api_key,
        max_retries=3,
        timeout=60,
    )


def generate(messages: list[BaseMessage]) -> str:
    """Send messages to Gemini and return the reply text."""
    llm = get_llm()
    try:
        reply = str(llm.invoke(messages).text).strip()
    except Exception as exc:
        logger.exception("Gemini request failed")
        raise AppError(
            "The language model request failed. "
            "Check your API key, model name and rate limits.",
            status_code=502,
        ) from exc
    if not reply:
        raise AppError("The language model returned an empty reply", status_code=502)
    return reply