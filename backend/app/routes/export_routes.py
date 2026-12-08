from fastapi import APIRouter, Depends
from fastapi.responses import Response
from sqlalchemy.orm import Session

from app import auth, models
from app.database import get_db
from app.services import ai_suite_service, pdf_service, project_service

router = APIRouter(prefix="/api/export", tags=["PDF & ZIP Export"])


def _safe_prefix(business_name: str) -> str:
    safe_name = "".join(
        ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in business_name.strip()
    )
    return safe_name or "brandcraft"


@router.get("/{project_id}/pdf")
def export_project_pdf(
    project_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Generate and return a downloadable PDF brand identity package."""
    project = project_service.get_project_or_404(
        db, project_id, include_relations=True, user_id=current_user.user_id
    )
    pdf_bytes = pdf_service.build_brand_package_pdf(project)
    filename = f"{_safe_prefix(project.business_name)}_brand_package.pdf"

    _, brand = ai_suite_service.ensure_studio_brand_for_project(
        db, project_id, user_id=current_user.user_id
    )
    db.add(
        models.BrandKit(
            brand_id=brand.brand_id,
            kit_name=f"{project.business_name} PDF Kit",
            pdf_url=f"/api/export/{project_id}/pdf",
            status="completed",
        )
    )
    db.commit()

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{project_id}/zip")
def export_project_zip(
    project_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Generate and return a downloadable ZIP brand kit (PDF, JSON dossier & generated assets)."""
    project = project_service.get_project_or_404(
        db, project_id, include_relations=True, user_id=current_user.user_id
    )
    zip_bytes = pdf_service.build_brand_package_zip(project)
    filename = f"{_safe_prefix(project.business_name)}_brand_kit.zip"

    _, brand = ai_suite_service.ensure_studio_brand_for_project(
        db, project_id, user_id=current_user.user_id
    )
    db.add(
        models.BrandKit(
            brand_id=brand.brand_id,
            kit_name=f"{project.business_name} Full ZIP Kit",
            pdf_url=f"/api/export/{project_id}/pdf",
            zip_url=f"/api/export/{project_id}/zip",
            status="completed",
        )
    )
    db.commit()

    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
