import pytest

from app.ai.prompts import NOT_FOUND
from app.services import rag_service


class FakeLLM:
    def __init__(self):
        self.answer = "Use IAM roles for temporary access [1]."
        self.prompts = []

    def __call__(self, messages):
        self.prompts.append(messages)
        if messages[0].content.startswith("Rewrite"):
            return "What are the limits of IAM roles?"
        return self.answer


@pytest.fixture
def llm(monkeypatch):
    fake = FakeLLM()
    monkeypatch.setattr(rag_service, "generate", fake)
    return fake


def upload(client, make_pdf, text, filename="security.pdf"):
    files = {"file": (filename, make_pdf([text]), "application/pdf")}
    return client.post("/api/v1/documents/upload", files=files).json()["id"]


def ask(client, question, **extra):
    return client.post("/api/v1/chat", json={"question": question, **extra})


def test_answer_cites_the_retrieved_chunk(client, make_pdf, llm):
    document_id = upload(client, make_pdf, "Use IAM roles")
    body = ask(client, "How do I control access?").json()

    source = body["sources"][0]
    assert source["document_id"] == document_id
    assert source["page_number"] == 1
    assert source["chunk_id"] == f"{document_id}_0"
    assert "IAM roles" in source["content"]
    assert len(llm.prompts) == 1  # no rewrite for a first question


def test_follow_up_is_rewritten(client, make_pdf, llm):
    upload(client, make_pdf, "Use IAM roles")
    first = ask(client, "What are IAM roles?").json()
    second = ask(
        client, "What are its limits?", conversation_id=first["conversation_id"]
    ).json()

    assert second["search_query"] == "What are the limits of IAM roles?"
    rewrite_input = llm.prompts[1][1].content
    assert "What are IAM roles?" in rewrite_input


def test_no_documents_means_no_model_call(client, llm):
    body = ask(client, "Anything?").json()

    assert body["answer"] == NOT_FOUND
    assert body["sources"] == []
    assert llm.prompts == []


def test_made_up_citations_are_removed(client, make_pdf, llm):
    upload(client, make_pdf, "Use IAM roles")
    llm.answer = "Use roles [1, 9]. Trust me [7]."
    body = ask(client, "Access?").json()

    assert body["answer"] == "Use roles [1]. Trust me ."
    assert [source["number"] for source in body["sources"]] == [1]


def test_insufficient_context_has_no_sources(client, make_pdf, llm):
    upload(client, make_pdf, "Use IAM roles")
    llm.answer = NOT_FOUND
    body = ask(client, "What is the price?").json()

    assert body["sources"] == []
    assert body["retrieval_count"] == 1


def test_search_can_be_limited_to_documents(client, make_pdf, llm):
    upload(client, make_pdf, "Use IAM roles", "a.pdf")
    wanted = upload(client, make_pdf, "Encrypt all data", "b.pdf")
    body = ask(client, "Security?", document_ids=[wanted]).json()

    assert body["retrieval_count"] == 1
    assert body["sources"][0]["filename"] == "b.pdf"


def test_conversation_history_feedback_and_delete(client, make_pdf, llm):
    upload(client, make_pdf, "Use IAM roles")
    body = ask(client, "Access?").json()
    url = f"/api/v1/conversations/{body['conversation_id']}"
    feedback_url = f"/api/v1/messages/{body['message_id']}/feedback"

    assert client.post(feedback_url, json={"rating": "up"}).status_code == 204
    messages = client.get(url).json()["messages"]
    assert [item["role"] for item in messages] == ["user", "assistant"]
    assert messages[1]["feedback"] == "up"
    assert messages[1]["sources"][0]["filename"] == "security.pdf"

    assert client.delete(url).status_code == 204
    assert client.get(url).status_code == 404


def test_bad_requests(client, llm):
    unknown = "00000000-0000-0000-0000-000000000000"
    assert ask(client, "   ").status_code == 422
    assert ask(client, "Hi", conversation_id=unknown).status_code == 404