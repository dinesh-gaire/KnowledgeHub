import logging
from functools import lru_cache
from typing import TypeVar

from langchain_core.messages import BaseMessage
from langchain_core.runnables import Runnable
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel

from app.core.config import settings
from app.core.exceptions import AppError

logger = logging.getLogger(__name__)
Schema = TypeVar("Schema", bound=BaseModel)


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


def invoke(runnable: Runnable, messages: list[BaseMessage]):
    """Call the model, turning any failure into a safe error message."""
    try:
        return runnable.invoke(messages)
    except Exception as exc:
        logger.exception("Gemini request failed")
        raise AppError(
            "The language model request failed. "
            "Check your API key, model name and rate limits.",
            status_code=502,
        ) from exc


def generate(messages: list[BaseMessage]) -> str:
    """Send messages to Gemini and return the reply text."""
    reply = str(invoke(get_llm(), messages).text).strip()
    if not reply:
        raise AppError("The language model returned an empty reply", status_code=502)
    return reply


def generate_structured(messages: list[BaseMessage], schema: type[Schema]) -> Schema:
    """Ask for JSON matching a Pydantic model and return the validated object."""
    result = invoke(get_llm().with_structured_output(schema), messages)
    if result is None:
        raise AppError("The language model returned an invalid reply", status_code=502)
    return result