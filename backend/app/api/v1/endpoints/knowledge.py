from typing import Optional
import uuid

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.knowledge import DocumentAccessScope
from app.models.user import User, UserRole
from app.schemas.auth import MessageResponse
from app.schemas.knowledge import DocumentResponse, RagQueryRequest, RagQueryResponse
from app.services.rag.pipeline import RagPipelineService

router = APIRouter(prefix="/knowledge", tags=["AI Knowledge Centre (RAG)"])


@router.get(
    "/documents",
    response_model=list[DocumentResponse],
    summary="List authorized workshop documents in the RAG library",
)
def list_documents(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[DocumentResponse]:
    return RagPipelineService(db).list_documents(actor=current_user)


@router.post(
    "/documents",
    response_model=DocumentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload and index a PDF, DOCX, or TXT workshop document (Manager+)",
)
async def upload_document(
    file: UploadFile = File(...),
    access_scope: DocumentAccessScope = Form(default=DocumentAccessScope.ALL_STAFF),
    department_id: Optional[uuid.UUID] = Form(default=None),
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    return await RagPipelineService(db).ingest_document(
        file=file,
        access_scope=access_scope,
        actor=actor,
        department_id=department_id,
    )


@router.delete(
    "/documents/{document_id}",
    response_model=MessageResponse,
    summary="Delete a document and its pgvector chunks (Manager own / Admin / Owner)",
)
def delete_document(
    document_id: uuid.UUID,
    actor: User = Depends(require_roles(UserRole.OWNER, UserRole.ADMINISTRATOR, UserRole.MANAGER)),
    db: Session = Depends(get_db),
) -> MessageResponse:
    RagPipelineService(db).delete_document(document_id, actor=actor)
    return MessageResponse(message="Document and vector chunks deleted.")


@router.post(
    "/query",
    response_model=RagQueryResponse,
    summary="Ask an access-controlled RAG question grounded in indexed workshop docs",
)
def query_knowledge(
    payload: RagQueryRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RagQueryResponse:
    return RagPipelineService(db).query_knowledge(payload, actor=current_user)
