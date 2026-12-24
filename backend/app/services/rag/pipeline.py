from pathlib import Path
from typing import Optional
import uuid

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.knowledge import (
    Document,
    DocumentAccessScope,
    DocumentChunk,
    DocumentStatus,
)
from app.models.user import User, UserRole
from app.repositories.knowledge_repository import KnowledgeRepository, allowed_scopes_for_role
from app.schemas.knowledge import DocumentResponse, RagCitation, RagQueryRequest, RagQueryResponse
from app.services.rag.chunker import split_into_chunks
from app.services.rag.embeddings import generate_embeddings
from app.services.rag.extractor import extract_text_from_file, validate_upload
from app.services.rag.llm import generate_grounded_answer

MIN_SIMILARITY_THRESHOLD = 0.10


class RagPipelineService:
    """Explicit, inspectable Python RAG ingestion and retrieval pipeline."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = KnowledgeRepository(db)

    def list_documents(self, actor: User) -> list[DocumentResponse]:
        docs = self.repo.list_accessible_documents(actor.role)
        return [DocumentResponse.model_validate(d) for d in docs]

    async def ingest_document(
        self,
        file: UploadFile,
        access_scope: DocumentAccessScope,
        actor: User,
        department_id: Optional[uuid.UUID] = None,
    ) -> DocumentResponse:
        # Enforce scope escalation guard: Managers cannot publish Owner/Admin restricted docs
        if access_scope == DocumentAccessScope.ADMIN_OWNER and actor.role not in (
            UserRole.OWNER,
            UserRole.ADMINISTRATOR,
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only Owner or Administrator can upload 'Owner / Admin' restricted documents.",
            )

        content_bytes = await file.read()
        safe_name = Path(file.filename or "document.txt").name
        file_format = validate_upload(safe_name, content_bytes)

        upload_root = Path(settings.UPLOAD_DIR)
        upload_root.mkdir(parents=True, exist_ok=True)
        stored_path = upload_root / f"{uuid.uuid4().hex}_{safe_name}"
        stored_path.write_bytes(content_bytes)

        doc = Document(
            filename=safe_name,
            file_format=file_format,
            file_size_bytes=len(content_bytes),
            storage_path=str(stored_path),
            access_scope=access_scope,
            status=DocumentStatus.PROCESSING,
            chunk_count=0,
            uploaded_by_user_id=actor.id,
            department_id=department_id,
        )
        self.db.add(doc)
        self.db.commit()
        self.db.refresh(doc)

        try:
            extracted = extract_text_from_file(stored_path, file_format)
            chunks = split_into_chunks(extracted.text)
            if not chunks:
                raise ValueError("Document produced zero usable text chunks after cleaning.")

            vectors, _ = generate_embeddings([c.content for c in chunks])
            for chunk, vec in zip(chunks, vectors):
                self.db.add(
                    DocumentChunk(
                        document_id=doc.id,
                        chunk_index=chunk.chunk_index,
                        section_label=chunk.section_label,
                        content=chunk.content,
                        embedding=vec,
                    )
                )

            doc.status = DocumentStatus.INDEXED
            doc.chunk_count = len(chunks)
            doc.error_message = None
            self.db.commit()
            self.db.refresh(doc)
        except Exception as exc:
            self.db.rollback()
            doc = self.repo.get_document(doc.id)
            if doc is not None:
                doc.status = DocumentStatus.FAILED
                doc.error_message = str(exc)[:490]
                self.db.commit()
                self.db.refresh(doc)
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Document ingestion failed: {exc}",
            ) from exc

        return DocumentResponse.model_validate(doc)

    def delete_document(self, document_id: uuid.UUID, actor: User) -> None:
        doc = self.repo.get_document(document_id)
        if doc is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

        allowed = allowed_scopes_for_role(actor.role)
        if doc.access_scope not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions to access or delete this document.",
            )
        if actor.role == UserRole.MANAGER and doc.uploaded_by_user_id != actor.id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Managers may only delete documents they uploaded.",
            )

        storage_file = Path(doc.storage_path)
        self.db.delete(doc)
        self.db.commit()
        if storage_file.exists():
            storage_file.unlink(missing_ok=True)

    def query_knowledge(self, payload: RagQueryRequest, actor: User) -> RagQueryResponse:
        query_vecs, emb_provider = generate_embeddings([payload.question.strip()])
        raw_hits = self.repo.similarity_search(
            query_embedding=query_vecs[0],
            role=actor.role,
            top_k=payload.top_k,
        )

        # Filter out weak/irrelevant matches so missing evidence never triggers fabricated answers
        relevant_hits = [h for h in raw_hits if h["similarity"] >= MIN_SIMILARITY_THRESHOLD]
        generated = generate_grounded_answer(payload.question.strip(), relevant_hits)

        citations = [
            RagCitation(
                document_id=h["document_id"],
                filename=h["filename"],
                chunk_index=h["chunk_index"],
                section_label=h["section_label"],
                similarity=h["similarity"],
                excerpt=h["content"][:320],
                access_scope=h["access_scope"],
            )
            for h in relevant_hits
        ]

        return RagQueryResponse(
            question=payload.question.strip(),
            answer=generated.answer,
            generation_mode=generated.mode,
            embedding_provider=emb_provider,
            citations=citations,
        )
