import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from sqlalchemy.orm import Session

from app import auth, models
from app.config import get_settings
from app.database import get_db
from app.models import UploadedDocument
from app.rag import document_loader, rag_pipeline
from app.schemas import (
    RagChunkOut,
    RagQueryRequest,
    RagQueryResponse,
    RagUploadResponse,
    UploadedDocumentOut,
)
from app.services import project_service

router = APIRouter(prefix="/api/rag", tags=["RAG Knowledge Base"])


@router.post("/upload", response_model=RagUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_brand_document(
    project_id: int = Form(..., gt=0),
    file: UploadFile = File(...),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Upload a PDF, TXT, or DOCX brand guideline, extract chunks, and store embeddings in ChromaDB."""
    project_service.get_project_or_404(db, project_id, user_id=current_user.user_id)
    original_name = Path(file.filename or "").name
    document_loader.validate_file_extension(original_name)

    settings = get_settings()
    upload_dir = Path(settings.upload_dir) / f"project_{project_id}"
    upload_dir.mkdir(parents=True, exist_ok=True)

    stored_filename = f"{uuid.uuid4().hex[:8]}_{original_name}"
    destination = upload_dir / stored_filename
    contents = await file.read()
    if not contents:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty.",
        )
    destination.write_bytes(contents)

    doc_record = UploadedDocument(
        project_id=project_id,
        filename=original_name,
        file_path=str(destination),
    )
    db.add(doc_record)
    db.commit()
    db.refresh(doc_record)

    try:
        chunks_indexed = rag_pipeline.index_document(
            project_id=project_id,
            document_id=doc_record.id,
            file_path=destination,
        )
    except Exception:
        db.delete(doc_record)
        db.commit()
        if destination.exists():
            destination.unlink()
        raise

    return RagUploadResponse(
        document_id=doc_record.id,
        project_id=project_id,
        filename=original_name,
        chunks_indexed=chunks_indexed,
        message="Document uploaded and indexed successfully.",
    )


@router.post("/query", response_model=RagQueryResponse)
def query_rag(
    payload: RagQueryRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve project-specific brand knowledge from ChromaDB and answer via Groq."""
    project_service.get_project_or_404(
        db, payload.project_id, user_id=current_user.user_id
    )
    answer, matches = rag_pipeline.query_rag_with_llm(
        project_id=payload.project_id,
        query=payload.query,
        top_k=payload.top_k,
        language=payload.language,
    )
    return RagQueryResponse(
        project_id=payload.project_id,
        query=payload.query,
        answer=answer,
        sources=[RagChunkOut(**m) for m in matches],
    )


@router.get("/documents/{project_id}", response_model=list[UploadedDocumentOut])
def list_project_documents(
    project_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """List all uploaded brand guideline documents for an owned project."""
    project_service.get_project_or_404(db, project_id, user_id=current_user.user_id)
    return (
        db.query(UploadedDocument)
        .filter(UploadedDocument.project_id == project_id)
        .order_by(UploadedDocument.created_at.desc())
        .all()
    )


@router.delete("/documents/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_document(
    document_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Delete an uploaded document from SQLite, disk, and ChromaDB."""
    doc = db.query(UploadedDocument).filter(UploadedDocument.id == document_id).first()
    if not doc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Document with id {document_id} was not found.",
        )
    project_service.get_project_or_404(
        db, doc.project_id, user_id=current_user.user_id
    )

    rag_pipeline.remove_document_vectors(document_id)
    file_path = Path(doc.file_path)
    if file_path.is_file():
        file_path.unlink()

    db.delete(doc)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
