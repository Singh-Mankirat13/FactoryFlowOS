from typing import Optional
import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.knowledge import (
    Document,
    DocumentAccessScope,
    DocumentChunk,
    DocumentStatus,
)
from app.models.user import UserRole


def allowed_scopes_for_role(role: UserRole) -> list[DocumentAccessScope]:
    """Return all document access scopes authorized for a given RBAC role."""
    if role in (UserRole.OWNER, UserRole.ADMINISTRATOR):
        return [
            DocumentAccessScope.ALL_STAFF,
            DocumentAccessScope.MANAGERS_PLUS,
            DocumentAccessScope.ADMIN_OWNER,
        ]
    if role == UserRole.MANAGER:
        return [DocumentAccessScope.ALL_STAFF, DocumentAccessScope.MANAGERS_PLUS]
    return [DocumentAccessScope.ALL_STAFF]


class KnowledgeRepository:
    """Data-access layer for RAG documents and pgvector chunk similarity search."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_document(self, document_id: uuid.UUID) -> Optional[Document]:
        return self.db.get(Document, document_id)

    def list_accessible_documents(self, role: UserRole) -> list[Document]:
        scopes = allowed_scopes_for_role(role)
        stmt = (
            select(Document)
            .where(Document.access_scope.in_(scopes))
            .order_by(Document.created_at.desc())
        )
        return list(self.db.execute(stmt).scalars().all())

    def similarity_search(
        self,
        query_embedding: list[float],
        role: UserRole,
        top_k: int = 4,
    ) -> list[dict]:
        """Execute access-controlled cosine similarity search directly in pgvector."""
        scopes = allowed_scopes_for_role(role)
        distance_expr = DocumentChunk.embedding.cosine_distance(query_embedding)
        stmt = (
            select(DocumentChunk, Document, distance_expr.label("distance"))
            .join(Document, DocumentChunk.document_id == Document.id)
            .where(
                Document.status == DocumentStatus.INDEXED,
                Document.access_scope.in_(scopes),
            )
            .order_by(distance_expr.asc())
            .limit(top_k)
        )
        rows = self.db.execute(stmt).all()
        results: list[dict] = []
        for chunk, doc, distance in rows:
            similarity = max(0.0, 1.0 - float(distance))
            results.append(
                {
                    "document_id": doc.id,
                    "filename": doc.filename,
                    "access_scope": doc.access_scope,
                    "chunk_index": chunk.chunk_index,
                    "section_label": chunk.section_label,
                    "content": chunk.content,
                    "similarity": round(similarity, 4),
                }
            )
        return results
