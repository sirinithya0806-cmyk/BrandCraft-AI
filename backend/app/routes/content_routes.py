from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import auth, models
from app.database import get_db
from app.models import GeneratedContent
from app.schemas import (
    AssignProjectRequest,
    ContentGenerateRequest,
    ContentGenerateResponse,
    GeneratedContentOut,
)
from app.services import groq_service, project_service

router = APIRouter(prefix="/api/content", tags=["Content Generator"])


@router.post("/generate", response_model=ContentGenerateResponse, status_code=status.HTTP_200_OK)
def generate_content(
    payload: ContentGenerateRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Generate marketing content with Groq AI and persist it in SQLite."""
    if payload.project_id is not None:
        project_service.get_project_or_404(
            db, payload.project_id, user_id=current_user.user_id
        )

    result = groq_service.generate_marketing_content(
        content_type=payload.content_type,
        product_or_business_description=payload.product_or_business_description,
        target_audience=payload.target_audience,
        tone=payload.tone,
        keywords=payload.keywords,
        language=payload.language,
    )

    record = GeneratedContent(
        project_id=payload.project_id,
        content_type=payload.content_type,
        generated_text=str(result["generated_text"]),
        tone=payload.tone,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return ContentGenerateResponse(
        content_id=record.id,
        project_id=record.project_id,
        content_type=record.content_type,
        tone=record.tone,
        language=payload.language,
        generated_text=record.generated_text,
        hashtags=list(result.get("hashtags", [])),
        call_to_action=result.get("call_to_action"),
    )


@router.patch("/{content_id}/assign", response_model=GeneratedContentOut)
def assign_content_to_project(
    content_id: int,
    payload: AssignProjectRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Attach generated marketing content to an existing owned project."""
    project_service.get_project_or_404(
        db, payload.project_id, user_id=current_user.user_id
    )
    record = db.query(GeneratedContent).filter(GeneratedContent.id == content_id).first()
    if not record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Generated content with id {content_id} was not found.",
        )
    record.project_id = payload.project_id
    db.commit()
    db.refresh(record)
    return record
