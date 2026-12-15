from fastapi.testclient import TestClient

from backend.app import main
from backend.app.cache import AnswerCache
from backend.app.config import settings
from backend.tests.conftest import make_pdf_bytes


def test_health_endpoint(client: TestClient) -> None:
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["model_loaded"] is True
    assert body["indexed_chunks"] == 0


def test_consistent_error_json_format(client: TestClient) -> None:
    res = client.delete("/documents/nonexistent-id")
    assert res.status_code == 404
    body = res.json()
    assert body["error"]["code"] == 404
    assert "not found" in body["error"]["message"].lower()
    assert body["detail"] == body["error"]["message"]


def test_ask_request_validation_returns_422_error_json(client: TestClient) -> None:
    res = client.post("/ask", json={"question": "   ", "k": 5})
    assert res.status_code == 422
    body = res.json()
    assert body["error"]["code"] == 422

    res_k = client.post("/ask", json={"question": "valid?", "k": 99})
    assert res_k.status_code == 422


def test_page_count_limit_rejected(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "max_page_count", 2)
    pdf_bytes = make_pdf_bytes(["Page 1 text", "Page 2 text", "Page 3 text"])
    res = client.post(
        "/documents",
        files={"file": ("three_pages.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 400
    assert "page limit" in res.json()["error"]["message"].lower()


def test_answer_cache_hit_and_invalidation(client: TestClient, monkeypatch) -> None:
    pdf_bytes = make_pdf_bytes(["DocChat caches repeated identical questions in memory."])
    upload = client.post(
        "/documents",
        files={"file": ("cache.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload.status_code == 201
    doc_id = upload.json()["id"]

    calls = {"count": 0}

    def fake_generate(_prompt: str) -> str:
        calls["count"] += 1
        return f"Cached answer #{calls['count']}"

    monkeypatch.setattr(main, "generate_answer", fake_generate)

    r1 = client.post("/ask", json={"question": "How does DocChat cache?"})
    r2 = client.post("/ask", json={"question": "  how does docchat   cache?  "})
    assert r1.status_code == 200
    assert r2.status_code == 200
    assert r1.json() == r2.json()
    assert calls["count"] == 1

    # Deleting document invalidates the cache
    client.delete(f"/documents/{doc_id}")
    assert len(main.answer_cache) == 0


def test_answer_cache_lru_eviction() -> None:
    cache: AnswerCache[str] = AnswerCache(max_size=2)
    cache.set(("a", (), 5), "1")
    cache.set(("b", (), 5), "2")
    assert cache.get(("a", (), 5)) == "1"  # 'a' becomes MRU, 'b' is LRU
    cache.set(("c", (), 5), "3")
    assert cache.get(("b", (), 5)) is None
    assert cache.get(("a", (), 5)) == "1"
    assert cache.get(("c", (), 5)) == "3"
