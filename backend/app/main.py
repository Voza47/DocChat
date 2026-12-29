from contextlib import asynccontextmanager
import uuid

from fastapi import Depends, FastAPI, File, HTTPException, Request, UploadFile, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from backend.app.cache import AnswerCache
from backend.app.config import settings
from backend.app.db import Chunk, Document, get_db, init_db
from backend.app.ingestion import chunk_pages, extract_pages
from backend.app.llm import build_prompt, generate_answer
from backend.app.schemas import (
    AskRequest,
    AskResponse,
    DeleteResponse,
    DocumentOut,
    HealthResponse,
    SourceOut,
)
from backend.app.vector_store import search, vector_store

answer_cache: AnswerCache[AskResponse] = AnswerCache(max_size=128)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    vector_store.init_model()
    vector_store.load()
    yield


app = FastAPI(title="doc-qa-assistant", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _error_response(status_code: int, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": status_code, "message": message}, "detail": message},
    )


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exc: HTTPException) -> JSONResponse:
    return _error_response(exc.status_code, str(exc.detail))


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request, exc: RequestValidationError
) -> JSONResponse:
    first = exc.errors()[0] if exc.errors() else {}
    msg = first.get("msg", "Invalid request parameters.")
    return _error_response(status.HTTP_422_UNPROCESSABLE_CONTENT, msg)


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception) -> JSONResponse:
    return _error_response(status.HTTP_500_INTERNAL_SERVER_ERROR, "Internal server error.")


@app.get("/")
def root() -> dict[str, str]:
    return {"status": "ok", "service": "doc-qa-assistant", "health": "/health", "docs": "/docs"}


@app.get("/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    return HealthResponse(
        status="ok",
        model_loaded=vector_store.model is not None,
        indexed_chunks=vector_store.index.ntotal,
    )


@app.post("/documents", response_model=DocumentOut, status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> Document:
    filename = file.filename or ""
    if not filename.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are supported.",
        )

    pdf_bytes = await file.read()
    if not pdf_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    if len(pdf_bytes) > settings.max_file_size_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="File exceeds maximum size of 10 MB.",
        )
    if not pdf_bytes.startswith(b"%PDF"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid PDF file.",
        )

    try:
        total_pages, pages = extract_pages(pdf_bytes)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Failed to parse PDF: {exc}",
        ) from exc

    if total_pages > settings.max_page_count:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"PDF exceeds maximum page limit of {settings.max_page_count} pages.",
        )

    doc_id = uuid.uuid4().hex
    chunk_records = chunk_pages(
        doc_id=doc_id,
        filename=filename,
        pages=pages,
        chunk_size=settings.chunk_size_tokens,
        overlap=settings.chunk_overlap_tokens,
    )
    if not chunk_records:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No extractable text found in PDF.",
        )

    doc = Document(
        id=doc_id,
        filename=filename,
        page_count=total_pages,
        chunk_count=len(chunk_records),
    )
    db.add(doc)
    for rec in chunk_records:
        db.add(Chunk(**rec))
    db.commit()
    db.refresh(doc)
    vector_store.add_chunks(chunk_records)
    answer_cache.clear()
    return doc


@app.get("/documents", response_model=list[DocumentOut])
def list_documents(db: Session = Depends(get_db)) -> list[Document]:
    return db.query(Document).order_by(Document.created_at.desc()).all()


@app.delete("/documents/{doc_id}", response_model=DeleteResponse)
def delete_document(doc_id: str, db: Session = Depends(get_db)) -> DeleteResponse:
    doc = db.query(Document).filter(Document.id == doc_id).first()
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Document not found.",
        )
    db.delete(doc)
    db.commit()

    remaining = [
        {
            "id": c.id,
            "doc_id": c.doc_id,
            "filename": c.filename,
            "page": c.page,
            "text": c.text,
        }
        for c in db.query(Chunk).all()
    ]
    vector_store.rebuild(remaining)
    answer_cache.clear()
    return DeleteResponse(detail="Document deleted.", id=doc_id)


@app.post("/ask", response_model=AskResponse)
def ask_question(req: AskRequest) -> AskResponse:
    cache_key = answer_cache.make_key(req.question, req.doc_ids, req.k)
    cached = answer_cache.get(cache_key)
    if cached is not None:
        return cached

    results = search(req.question, k=req.k, doc_ids=req.doc_ids)
    if not results:
        return AskResponse(
            answer="I could not find the answer in the provided documents.",
            sources=[],
        )

    prompt = build_prompt(req.question, results)
    try:
        answer = generate_answer(prompt)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"LLM request failed: {exc}",
        ) from exc

    if not answer.strip():
        answer = "I could not find the answer in the provided documents."

    sources = [
        SourceOut(
            filename=r["filename"],
            page=r["page"],
            snippet=r["text"][:260],
            score=round(float(r["score"]), 4),
        )
        for r in results
    ]
    response = AskResponse(answer=answer, sources=sources)
    answer_cache.set(cache_key, response)
    return response
