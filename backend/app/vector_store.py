import json
from pathlib import Path
import re
from typing import TypedDict

# Import SentenceTransformer (torch) before faiss to avoid Windows OpenMP DLL init conflicts
from sentence_transformers import SentenceTransformer
import faiss
import numpy as np

from backend.app.config import settings

EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
EMBEDDING_DIM = 384


class SearchResult(TypedDict):
    chunk_id: str
    doc_id: str
    filename: str
    page: int
    text: str
    score: float


class VectorStore:
    def __init__(self, index_dir: Path | None = None) -> None:
        self.index_dir = index_dir or settings.index_dir
        self.model: SentenceTransformer | None = None
        self.index: faiss.IndexFlatIP = faiss.IndexFlatIP(EMBEDDING_DIM)
        self.metadata: list[dict] = []

    def init_model(self) -> SentenceTransformer:
        if self.model is None:
            try:
                self.model = SentenceTransformer(
                    EMBEDDING_MODEL_NAME,
                    local_files_only=True,
                )
            except Exception:
                self.model = SentenceTransformer(EMBEDDING_MODEL_NAME)
        return self.model

    def _index_path(self) -> Path:
        return self.index_dir / "index.faiss"

    def _meta_path(self) -> Path:
        return self.index_dir / "metadata.json"

    def load(self) -> None:
        idx_path = self._index_path()
        meta_path = self._meta_path()
        if idx_path.exists() and meta_path.exists():
            self.index = faiss.read_index(str(idx_path))
            self.metadata = json.loads(meta_path.read_text(encoding="utf-8"))
        else:
            self.index = faiss.IndexFlatIP(EMBEDDING_DIM)
            self.metadata = []

    def save(self) -> None:
        self.index_dir.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.index, str(self._index_path()))
        self._meta_path().write_text(
            json.dumps(self.metadata, ensure_ascii=False),
            encoding="utf-8",
        )

    def _encode(self, texts: list[str]) -> np.ndarray:
        model = self.init_model()
        vectors = model.encode(
            texts,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return np.asarray(vectors, dtype="float32")

    def add_chunks(self, chunks: list[dict]) -> None:
        if not chunks:
            return
        vectors = self._encode([c["text"] for c in chunks])
        self.index.add(vectors)
        for c in chunks:
            self.metadata.append(
                {
                    "chunk_id": c["id"],
                    "doc_id": c["doc_id"],
                    "filename": c["filename"],
                    "page": c["page"],
                    "text": c["text"],
                }
            )
        self.save()

    def rebuild(self, chunks: list[dict]) -> None:
        self.index = faiss.IndexFlatIP(EMBEDDING_DIM)
        self.metadata = []
        if chunks:
            self.add_chunks(chunks)
        else:
            self.save()

    @staticmethod
    def _lexical_score(query: str, text: str) -> float:
        q_tokens = {t for t in re.findall(r"[a-z0-9]+", query.lower()) if len(t) >= 3}
        if not q_tokens:
            return 0.0
        t_tokens = set(re.findall(r"[a-z0-9]+", text.lower()))
        matches = 0
        for q_tok in q_tokens:
            stem = q_tok[:5] if len(q_tok) > 5 else q_tok
            if q_tok in t_tokens or any(t.startswith(stem) for t in t_tokens):
                matches += 1
        return matches / len(q_tokens)

    def search(
        self,
        query: str,
        k: int = 5,
        doc_ids: list[str] | None = None,
    ) -> list[SearchResult]:
        if self.index.ntotal == 0 or k <= 0:
            return []

        query_vec = self._encode([query])
        fetch_k = self.index.ntotal if doc_ids else min(max(k * 3, 20), self.index.ntotal)
        scores, indices = self.index.search(query_vec, fetch_k)

        allowed = set(doc_ids) if doc_ids else None
        results: list[SearchResult] = []
        for score, idx in zip(scores[0], indices[0]):
            if idx < 0 or idx >= len(self.metadata):
                continue
            meta = self.metadata[idx]
            if allowed is not None and meta["doc_id"] not in allowed:
                continue
            lex = self._lexical_score(query, meta["text"])
            # Semantic similarity dominates so paraphrased/synonym queries still rank high
            hybrid = 0.85 * max(0.0, float(score)) + 0.15 * lex
            results.append(
                SearchResult(
                    chunk_id=meta["chunk_id"],
                    doc_id=meta["doc_id"],
                    filename=meta["filename"],
                    page=meta["page"],
                    text=meta["text"],
                    score=hybrid,
                )
            )
        results.sort(key=lambda r: r["score"], reverse=True)
        return results[:k]


vector_store = VectorStore()


def search(
    query: str,
    k: int = 5,
    doc_ids: list[str] | None = None,
) -> list[SearchResult]:
    return vector_store.search(query=query, k=k, doc_ids=doc_ids)
