from types import SimpleNamespace

from fastapi.testclient import TestClient

from backend.app import llm, main
from backend.app.config import settings
from backend.tests.conftest import make_pdf_bytes


def test_ask_returns_answer_and_sources(client: TestClient, monkeypatch) -> None:
    pdf_bytes = make_pdf_bytes(
        [
            "Page one covers FastAPI routing.",
            "Page two explains that FAISS stores dense vectors in data/index/.",
        ]
    )
    upload = client.post(
        "/documents",
        files={"file": ("guide.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload.status_code == 201

    captured_prompts: list[str] = []

    def fake_generate(prompt: str) -> str:
        captured_prompts.append(prompt)
        return "FAISS stores dense vectors in data/index/."

    monkeypatch.setattr(main, "generate_answer", fake_generate)

    res = client.post("/ask", json={"question": "Where does FAISS store vectors?"})
    assert res.status_code == 200
    body = res.json()
    assert "FAISS" in body["answer"]
    assert len(body["sources"]) >= 1
    assert body["sources"][0]["filename"] == "guide.pdf"
    assert body["sources"][0]["page"] == 2
    assert "snippet" in body["sources"][0]
    assert "Context:" in captured_prompts[0]


def test_ask_not_found_when_no_documents(client: TestClient) -> None:
    res = client.post("/ask", json={"question": "What is the capital of France?"})
    assert res.status_code == 200
    body = res.json()
    assert "could not find" in body["answer"].lower()
    assert body["sources"] == []


def test_ask_not_found_from_llm_still_returns_sources(client: TestClient, monkeypatch) -> None:
    pdf_bytes = make_pdf_bytes(["This document only discusses Python packaging."])
    client.post("/documents", files={"file": ("pkg.pdf", pdf_bytes, "application/pdf")})

    monkeypatch.setattr(
        main,
        "generate_answer",
        lambda _prompt: "I could not find the answer in the provided documents.",
    )

    res = client.post("/ask", json={"question": "What is the boiling point of mercury?"})
    assert res.status_code == 200
    body = res.json()
    assert "could not find" in body["answer"].lower()
    assert len(body["sources"]) == 1
    assert body["sources"][0]["filename"] == "pkg.pdf"
    assert body["sources"][0]["page"] == 1


def test_ask_filters_by_doc_ids(client: TestClient, monkeypatch) -> None:
    r1 = client.post(
        "/documents",
        files={"file": ("doc1.pdf", make_pdf_bytes(["Alpha topic details."]), "application/pdf")},
    )
    r2 = client.post(
        "/documents",
        files={"file": ("doc2.pdf", make_pdf_bytes(["Beta topic details."]), "application/pdf")},
    )
    doc2_id = r2.json()["id"]
    assert r1.status_code == 201

    monkeypatch.setattr(main, "generate_answer", lambda _prompt: "Beta answer.")
    res = client.post("/ask", json={"question": "Tell me about topic details", "doc_ids": [doc2_id]})
    assert res.status_code == 200
    sources = res.json()["sources"]
    assert len(sources) == 1
    assert sources[0]["filename"] == "doc2.pdf"


def test_generate_answer_uses_groq_when_key_set(monkeypatch) -> None:
    monkeypatch.setattr(settings, "groq_api_key", "test-key")

    class FakeCompletions:
        def create(self, **kwargs):
            assert kwargs["model"] == settings.groq_model
            return SimpleNamespace(
                choices=[SimpleNamespace(message=SimpleNamespace(content="Groq reply"))]
            )

    class FakeGroq:
        def __init__(self, api_key: str) -> None:
            assert api_key == "test-key"
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(llm, "Groq", FakeGroq)
    assert llm.generate_answer("hello") == "Groq reply"


def test_generate_answer_falls_back_to_ollama(monkeypatch) -> None:
    monkeypatch.setattr(settings, "groq_api_key", "")

    class FakeResp:
        def raise_for_status(self) -> None:
            return None

        def json(self) -> dict:
            return {"message": {"content": "Ollama reply"}}

    def fake_post(url: str, json: dict, timeout: float):
        assert url.endswith("/api/chat")
        assert json["model"] == settings.ollama_model
        return FakeResp()

    monkeypatch.setattr(llm.httpx, "post", fake_post)
    assert llm.generate_answer("hello") == "Ollama reply"
