import pytest
from langchain_core.language_models.fake_chat_models import FakeMessagesListChatModel
from langchain_core.messages import AIMessage

from app.core.config import settings
from app.schemas.research import Comparison, ExtractedItem, Extraction, Finding, Report
from app.services import agent_service, research_service


def fake_structured(messages, schema):
    """Stands in for Gemini. Source 99 doesn't exist, so it must be removed."""
    good = Finding(text="Use IAM roles", source_numbers=[1, 99])
    bad = Finding(text="Made up", source_numbers=[99])
    if schema is Comparison:
        return Comparison(common=[good], differences=[bad], unique=[])
    if schema is Extraction:
        item = ExtractedItem(name="IAM", details="Access", source_numbers=[1])
        return Extraction(items=[item])
    return Report(
        title="Security",
        executive_summary="Short",
        findings=[good, bad],
        recommendations=[],
    )


@pytest.fixture
def documents(client, make_pdf, monkeypatch):
    monkeypatch.setattr(research_service, "generate_structured", fake_structured)
    ids = []
    for name, text in [("a.pdf", "Use IAM roles"), ("b.pdf", "Encrypt data")]:
        files = {"file": (name, make_pdf([text]), "application/pdf")}
        response = client.post("/api/v1/documents/upload", files=files)
        ids.append(response.json()["id"])
    return ids


def test_compare_drops_unsupported_findings(client, documents):
    body = client.post(
        "/api/v1/research/compare",
        json={"document_ids": documents, "comparison_topic": "security"},
    ).json()

    assert body["common"][0]["source_numbers"] == [1]
    assert body["differences"] == []
    assert [source["number"] for source in body["sources"]] == [1]


def test_compare_needs_two_different_documents(client, documents):
    response = client.post(
        "/api/v1/research/compare",
        json={"document_ids": [documents[0]] * 2, "comparison_topic": "x"},
    )
    assert response.status_code == 422


def test_extract_reads_whole_documents(client, documents):
    body = client.post(
        "/api/v1/research/extract",
        json={"document_ids": documents, "instruction": "List services"},
    ).json()

    assert body["items"][0]["name"] == "IAM"
    assert body["truncated"] is False
    assert body["sources"][0]["relevance_score"] is None


def test_report(client, documents):
    body = client.post("/api/v1/research/report", json={"topic": "security"}).json()

    assert body["title"] == "Security"
    assert len(body["findings"]) == 1


class FakeAgentModel(FakeMessagesListChatModel):
    def bind_tools(self, tools, **kwargs):
        return self


def tool_call(name, **arguments):
    call = {"name": name, "args": arguments, "id": name}
    return AIMessage(content="", tool_calls=[call])


def run_agent(client, monkeypatch, *replies):
    model = FakeAgentModel(responses=list(replies))
    monkeypatch.setattr(agent_service, "get_llm", lambda: model)
    return client.post("/api/v1/agent/execute", json={"request": "Compare them"})


def test_agent_uses_tools_and_cites_sources(client, documents, monkeypatch):
    body = run_agent(
        client,
        monkeypatch,
        tool_call("search_documents", query="security"),
        tool_call("compare_documents", document_ids=documents, comparison_topic="x"),
        AIMessage(content="Both matter [1][42]."),
    ).json()

    assert [call["tool"] for call in body["tool_calls"]] == [
        "search_documents",
        "compare_documents",
    ]
    assert all(call["succeeded"] for call in body["tool_calls"])
    assert body["answer"] == "Both matter [1]."
    assert len(body["sources"]) == 1


def test_agent_survives_bad_tool_calls(client, documents, monkeypatch):
    body = run_agent(
        client,
        monkeypatch,
        tool_call("delete_everything"),
        tool_call("summarize_document", document_id="not-an-id"),
        AIMessage(content="I could not do that."),
    ).json()

    assert [call["succeeded"] for call in body["tool_calls"]] == [False, False]


def test_agent_stops_at_the_tool_limit(client, documents, monkeypatch):
    monkeypatch.setattr(settings, "agent_max_tool_calls", 1)
    body = run_agent(
        client,
        monkeypatch,
        tool_call("search_documents", query="security"),
        tool_call("search_documents", query="encryption"),
        AIMessage(content="Done."),
    ).json()

    assert len(body["tool_calls"]) == 1
    assert body["answer"] == "Done."