import uuid
from typing import Annotated

from pydantic import BaseModel, Field, StringConstraints, field_validator

from app.schemas.chat import Source

Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1000)
]


# ---- Inputs, used by both the API and the agent tools ----


class CompareRequest(BaseModel):
    document_ids: list[uuid.UUID] = Field(min_length=2, max_length=5)
    comparison_topic: Text

    @field_validator("document_ids")
    @classmethod
    def must_be_different(cls, value: list[uuid.UUID]) -> list[uuid.UUID]:
        if len(set(value)) != len(value):
            raise ValueError("Choose different documents")
        return value


class ExtractRequest(BaseModel):
    document_ids: list[uuid.UUID] = Field(min_length=1, max_length=5)
    instruction: Text


class ReportRequest(BaseModel):
    topic: Text
    document_ids: list[uuid.UUID] | None = Field(default=None, max_length=10)


class SummarizeInput(BaseModel):
    document_id: uuid.UUID


class SearchInput(BaseModel):
    query: Text


class AgentRequest(BaseModel):
    request: Text


# ---- Shapes the language model must return ----


class Finding(BaseModel):
    text: str
    source_numbers: list[int]


class Comparison(BaseModel):
    common: list[Finding] = Field(description="Points the documents share")
    differences: list[Finding] = Field(description="Points where they disagree")
    unique: list[Finding] = Field(description="Points found in only one document")


class ExtractedItem(BaseModel):
    name: str
    details: str
    source_numbers: list[int]


class Extraction(BaseModel):
    items: list[ExtractedItem]


class Report(BaseModel):
    title: str
    executive_summary: str
    findings: list[Finding]
    recommendations: list[Finding]


class Summary(BaseModel):
    summary: str
    key_points: list[Finding]


# ---- API responses ----


class ComparisonResponse(Comparison):
    sources: list[Source]


class ExtractionResponse(Extraction):
    sources: list[Source]
    truncated: bool  # True if some document text did not fit


class ReportResponse(Report):
    sources: list[Source]


class ToolCall(BaseModel):
    tool: str
    arguments: dict
    succeeded: bool


class AgentResponse(BaseModel):
    answer: str
    sources: list[Source]
    tool_calls: list[ToolCall]