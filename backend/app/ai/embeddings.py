from functools import cached_property

from google import genai
from google.genai import errors, types
from langchain_core.embeddings import Embeddings

from app.core.config import settings
from app.core.exceptions import AppError

BATCH_SIZE = 50


class GeminiEmbeddings(Embeddings):
    """gemini-embedding-2 behind LangChain's Embeddings interface.

    This model takes the task as a text prefix instead of a task_type setting.
    """

    @cached_property
    def client(self) -> genai.Client:
        if not settings.gemini_api_key:
            raise AppError("GEMINI_API_KEY is not set", status_code=503)
        retry = types.HttpRetryOptions(attempts=5)  # waits out rate limits
        return genai.Client(
            api_key=settings.gemini_api_key,
            http_options=types.HttpOptions(retry_options=retry),
        )

    def _embed(self, texts: list[str]) -> list[list[float]]:
        config = types.EmbedContentConfig(
            output_dimensionality=settings.embedding_dimensions
        )
        vectors: list[list[float]] = []
        for start in range(0, len(texts), BATCH_SIZE):
            # One Content per text. Plain strings would be merged into one vector.
            contents = [
                types.Content(parts=[types.Part(text=text)])
                for text in texts[start : start + BATCH_SIZE]
            ]
            try:
                response = self.client.models.embed_content(
                    model=settings.embedding_model, contents=contents, config=config
                )
            except errors.APIError as exc:
                raise AppError(
                    f"Gemini embedding request failed (code {exc.code}). "
                    "Check your API key and rate limits.",
                    status_code=502,
                ) from exc
            vectors.extend(item.values for item in response.embeddings)
        return vectors

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self._embed([f"title: none | text: {text}" for text in texts])

    def embed_query(self, text: str) -> list[float]:
        return self._embed([f"task: question answering | query: {text}"])[0]