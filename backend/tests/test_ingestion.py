from pathlib import Path

from fastapi.testclient import TestClient

from backend.app.config import settings
from backend.app.ingestion import chunk_pages, chunk_text
from backend.tests.conftest import make_pdf_bytes


def test_chunk_text_overlap() -> None:
    words = [f"w{i}" for i in range(120)]
    text = " ".join(words)
    chunks = chunk_text(text, chunk_size=50, overlap=10)
    assert len(chunks) == 3
    assert chunks[0].split()[0] == "w0"
    assert chunks[0].split()[-1] == "w49"
    assert chunks[1].split()[0] == "w40"
    assert chunks[2].split()[0] == "w80"


def test_chunk_pages_metadata() -> None:
    pages = [(1, "alpha beta gamma"), (2, "delta epsilon")]
    records = chunk_pages("doc123", "notes.pdf", pages, chunk_size=500, overlap=50)
    assert len(records) == 2
    assert records[0]["doc_id"] == "doc123"
    assert records[0]["filename"] == "notes.pdf"
    assert records[0]["page"] == 1
    assert records[0]["id"] == "doc123_0"
    assert records[1]["page"] == 2
    assert records[1]["id"] == "doc123_1"


def test_upload_validation_rejects_non_pdf(client: TestClient) -> None:
    res = client.post(
        "/documents",
        files={"file": ("notes.txt", b"hello world", "text/plain")},
    )
    assert res.status_code == 400
    assert "PDF" in res.json()["detail"]


def test_upload_validation_rejects_oversized_file(client: TestClient, monkeypatch) -> None:
    monkeypatch.setattr(settings, "max_file_size_bytes", 100)
    pdf_bytes = make_pdf_bytes(["Some content for testing size limit."])
    assert len(pdf_bytes) > 100
    res = client.post(
        "/documents",
        files={"file": ("big.pdf", pdf_bytes, "application/pdf")},
    )
    assert res.status_code == 413


def test_upload_list_and_delete_document(client: TestClient) -> None:
    pdf_bytes = make_pdf_bytes(
        [
            "Page one discusses FastAPI and SQLite persistence.",
            "Page two covers FAISS vector search and sentence transformers.",
        ]
    )
    upload_res = client.post(
        "/documents",
        files={"file": ("architecture.pdf", pdf_bytes, "application/pdf")},
    )
    assert upload_res.status_code == 201
    doc = upload_res.json()
    assert doc["filename"] == "architecture.pdf"
    assert doc["page_count"] == 2
    assert doc["chunk_count"] >= 2

    list_res = client.get("/documents")
    assert list_res.status_code == 200
    docs = list_res.json()
    assert len(docs) == 1
    assert docs[0]["id"] == doc["id"]

    del_res = client.delete(f"/documents/{doc['id']}")
    assert del_res.status_code == 200
    assert del_res.json()["id"] == doc["id"]

    assert client.get("/documents").json() == []
    assert client.delete(f"/documents/{doc['id']}").status_code == 404


def test_upload_sample_pdf_from_data_dir(client: TestClient) -> None:
    sample_path = Path("data/sample_pdfs/sample_guide.pdf")
    assert sample_path.exists()
    res = client.post(
        "/documents",
        files={"file": (sample_path.name, sample_path.read_bytes(), "application/pdf")},
    )
    assert res.status_code == 201
    assert res.json()["chunk_count"] > 0
