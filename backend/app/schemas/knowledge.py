from datetime import datetime
from typing import Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.models.knowledge import DocumentAccessScope, DocumentStatus


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    filename: str
    file_format: str
    file_size_bytes: int
    access_scope: DocumentAccessScope
    status: DocumentStatus
    chunk_count: int
    error_message: Optional[str]
    uploaded_by_user_id: Optional[uuid.UUID]
    department_id: Optional[uuid.UUID]
    created_at: datetime


class RagQueryRequest(BaseModel):
    question: str = Field(min_length=2, max_length=2000)
    top_k: int = Field(default=4, ge=1, le=10)


class RagCitation(BaseModel):
    document_id: uuid.UUID
    filename: str
    chunk_index: int
    section_label: str
    similarity: float
    excerpt: str
    access_scope: DocumentAccessScope


class RagQueryResponse(BaseModel):
    question: str
    answer: str
    generation_mode: str
    embedding_provider: str
    citations: list[RagCitation]
