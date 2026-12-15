from io import BytesIO
from typing import TypedDict

from pypdf import PdfReader


class ChunkRecord(TypedDict):
    id: str
    doc_id: str
    filename: str
    page: int
    chunk_index: int
    text: str


def extract_pages(pdf_bytes: bytes) -> tuple[int, list[tuple[int, str]]]:
    """Extract (1-indexed page number, text) pairs from PDF bytes."""
    reader = PdfReader(BytesIO(pdf_bytes))
    total_pages = len(reader.pages)
    pages: list[tuple[int, str]] = []
    for idx, page in enumerate(reader.pages, start=1):
        text = (page.extract_text() or "").strip()
        if text:
            pages.append((idx, text))
    return total_pages, pages


def chunk_text(text: str, chunk_size: int = 500, overlap: int = 50) -> list[str]:
    """Split text into overlapping word-token chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and < chunk_size")

    tokens = text.split()
    if not tokens:
        return []
    if len(tokens) <= chunk_size:
        return [" ".join(tokens)]

    chunks: list[str] = []
    step = chunk_size - overlap
    for start in range(0, len(tokens), step):
        window = tokens[start : start + chunk_size]
        chunks.append(" ".join(window))
        if start + chunk_size >= len(tokens):
            break
    return chunks


def chunk_pages(
    doc_id: str,
    filename: str,
    pages: list[tuple[int, str]],
    chunk_size: int = 500,
    overlap: int = 50,
) -> list[ChunkRecord]:
    """Chunk extracted pages and attach document/page metadata."""
    records: list[ChunkRecord] = []
    chunk_idx = 0
    for page_num, page_text in pages:
        for piece in chunk_text(page_text, chunk_size=chunk_size, overlap=overlap):
            records.append(
                ChunkRecord(
                    id=f"{doc_id}_{chunk_idx}",
                    doc_id=doc_id,
                    filename=filename,
                    page=page_num,
                    chunk_index=chunk_idx,
                    text=piece,
                )
            )
            chunk_idx += 1
    return records
