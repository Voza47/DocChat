from datetime import datetime
from pydantic import BaseModel, Field, field_validator


class DocumentOut(BaseModel):
    id: str
    filename: str
    page_count: int
    chunk_count: int
    created_at: datetime

    model_config = {"from_attributes": True}


class DeleteResponse(BaseModel):
    detail: str
    id: str


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=1000)
    doc_ids: list[str] | None = None
    k: int = Field(default=8, ge=1, le=20)

    @field_validator("question")
    @classmethod
    def question_must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Question must not be empty.")
        return stripped


class SourceOut(BaseModel):
    filename: str
    page: int
    snippet: str
    score: float = 0.0


class AskResponse(BaseModel):
    answer: str
    sources: list[SourceOut]


class HealthResponse(BaseModel):
    status: str
    model_loaded: bool
    indexed_chunks: int
