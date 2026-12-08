from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app import auth, models
from app.database import get_db
from app.models import UploadedDocument
from app.rag import rag_pipeline
from app.schemas import ChatbotRequest, ChatbotResponse
from app.services import groq_service, project_service

router = APIRouter(prefix="/api/chatbot", tags=["AI Branding Chatbot"])


@router.post("/chat", response_model=ChatbotResponse)
def chat_with_brandcraft(
    payload: ChatbotRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Answer branding questions using Groq, automatically grounding in RAG when project docs exist."""
    project_summary = None
    rag_context = None
    retrieved_sources: list[str] = []
    rag_used = False

    if payload.project_id is not None:
        project = project_service.get_project_or_404(
            db, payload.project_id, user_id=current_user.user_id
        )
        project_summary = (
            f"Business Name: {project.business_name}\n"
            f"Industry: {project.industry}\n"
            f"Brand Style: {project.brand_style}\n"
            f"Target Audience: {project.target_audience}\n"
            f"Description: {project.business_description}"
        )

        has_docs = (
            db.query(UploadedDocument)
            .filter(UploadedDocument.project_id == payload.project_id)
            .first()
            is not None
        )
        if has_docs:
            matches = rag_pipeline.retrieve_project_context(
                project_id=payload.project_id,
                query=payload.message,
                top_k=4,
            )
            if matches:
                rag_used = True
                retrieved_sources = sorted({m["filename"] for m in matches})
                rag_context = "\n\n".join(
                    f"[Source: {m['filename']}]\n{m['text']}" for m in matches
                )

    history = [msg.model_dump() for msg in payload.conversation_history]
    reply = groq_service.generate_chat_completion(
        message=payload.message,
        conversation_history=history,
        rag_context=rag_context,
        project_summary=project_summary,
        language=payload.language,
    )

    return ChatbotResponse(
        response=reply,
        rag_used=rag_used,
        retrieved_sources=retrieved_sources,
    )
