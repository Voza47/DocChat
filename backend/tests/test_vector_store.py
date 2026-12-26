from fastapi.testclient import TestClient

from backend.app.vector_store import search
from backend.tests.conftest import make_pdf_bytes


def test_search_returns_matching_chunk_as_top_1(client: TestClient) -> None:
    pdf_bytes = make_pdf_bytes(
        [
            "Bananas are yellow tropical fruits grown in warm climates.",
            "FAISS is a library for efficient similarity search and clustering of dense vectors.",
            "PostgreSQL is an open-source relational database management system.",
        ]
    )
    res = client.post(
        "/documents",
        files={"file": ("tiny.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 201

    results = search("What library is used for vector similarity search?", k=3)
    assert len(results) == 3
    top = results[0]
    assert top["page"] == 2
    assert "FAISS" in top["text"]
    assert top["score"] > results[1]["score"]


def test_delete_rebuilds_faiss_index(client: TestClient) -> None:
    pdf1 = make_pdf_bytes(["Quantum computing uses qubits for superposition."])
    pdf2 = make_pdf_bytes(["FastAPI is a modern Python web framework."])

    r1 = client.post("/documents", files={"file": ("quantum.pdf", pdf1, "application/pdf")})
    r2 = client.post("/documents", files={"file": ("fastapi.pdf", pdf2, "application/pdf")})
    doc1_id = r1.json()["id"]
    doc2_id = r2.json()["id"]

    assert len(search("qubits", k=5)) == 2

    client.delete(f"/documents/{doc1_id}")
    after = search("qubits", k=5)
    assert len(after) == 1
    assert after[0]["doc_id"] == doc2_id


def test_search_matches_semantic_meaning_without_exact_words(client: TestClient) -> None:
    pdf_bytes = make_pdf_bytes(
        [
            "The cafeteria serves lunch between noon and two in the afternoon.",
            "Employees receive annual remuneration, health insurance, and paid vacation days.",
            "The parking garage is located on the basement level.",
        ]
    )
    res = client.post(
        "/documents",
        files={"file": ("handbook.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 201

    # Uses completely different words ("salary and leave benefits") with the same meaning
    results = search("What salary and leave benefits do workers get?", k=3)
    assert results[0]["page"] == 2
    assert "remuneration" in results[0]["text"].lower()
