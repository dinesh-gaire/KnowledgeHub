import io
import re
from dataclasses import dataclass

from langchain_text_splitters import RecursiveCharacterTextSplitter
from pypdf import PdfReader

from app.core.config import settings
from app.core.exceptions import AppError


@dataclass
class Chunk:
    page_number: int
    chunk_index: int
    content: str


def clean_text(text: str) -> str:
    text = text.encode("utf-8", "ignore").decode("utf-8").replace("\x00", "")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def extract_pages(data: bytes) -> list[str]:
    """Return the cleaned text of every page. Index 0 is page 1."""
    try:
        reader = PdfReader(io.BytesIO(data))
        pages = [clean_text(page.extract_text() or "") for page in reader.pages]
    except Exception as exc:
        raise AppError(
            "Could not read the PDF. It may be damaged or password protected."
        ) from exc

    if not any(pages):
        raise AppError("No text found. Scanned PDFs are not supported yet.")
    return pages


def split_pages(pages: list[str]) -> list[Chunk]:
    """Split page by page, so every chunk has exactly one page number."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=settings.chunk_size, chunk_overlap=settings.chunk_overlap
    )
    chunks: list[Chunk] = []
    for page_number, text in enumerate(pages, start=1):
        for piece in splitter.split_text(text):
            chunks.append(Chunk(page_number, len(chunks), piece))
    return chunks