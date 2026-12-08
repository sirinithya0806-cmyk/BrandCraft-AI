from fastapi import APIRouter, Depends
from sqlalchemy import func
from sqlalchemy.orm import Session

from app import auth, models
from app.database import get_db
from app.models import (
    Brand,
    BrandIdentity,
    Campaign,
    GeneratedAsset,
    GeneratedContent,
    Project,
    UploadedDocument,
)
from app.schemas import ActivityItemOut, DashboardStatsOut

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/stats", response_model=DashboardStatsOut)
def get_dashboard_stats(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Return user-scoped business metrics, recent projects, and recent activities."""
    uid = current_user.user_id
    user_project_ids = [
        row[0] for row in db.query(Project.id).filter(Project.user_id == uid).all()
    ]
    user_brand_ids = [
        row[0] for row in db.query(Brand.brand_id).filter(Brand.user_id == uid).all()
    ]

    total_projects = len(user_project_ids)
    total_brands = len(user_brand_ids)

    if user_project_ids:
        total_brand_identities = (
            db.query(func.count(BrandIdentity.identity_id))
            .filter(BrandIdentity.project_id.in_(user_project_ids))
            .scalar()
            or 0
        )
        total_generated_contents = (
            db.query(func.count(GeneratedContent.id))
            .filter(GeneratedContent.project_id.in_(user_project_ids))
            .scalar()
            or 0
        )
        total_generated_assets = (
            db.query(func.count(GeneratedAsset.id))
            .filter(GeneratedAsset.project_id.in_(user_project_ids))
            .scalar()
            or 0
        )
        total_uploaded_documents = (
            db.query(func.count(UploadedDocument.id))
            .filter(UploadedDocument.project_id.in_(user_project_ids))
            .scalar()
            or 0
        )
    else:
        total_brand_identities = 0
        total_generated_contents = 0
        total_generated_assets = 0
        total_uploaded_documents = 0

    if user_brand_ids:
        active_campaigns = (
            db.query(func.count(Campaign.campaign_id))
            .filter(Campaign.brand_id.in_(user_brand_ids))
            .scalar()
            or 0
        )
    else:
        active_campaigns = 0

    recent_projects = (
        db.query(Project)
        .filter(Project.user_id == uid)
        .order_by(Project.updated_at.desc(), Project.created_at.desc())
        .limit(5)
        .all()
    )

    # Assemble recent activities from real SQLite records
    activities: list[ActivityItemOut] = []
    for proj in recent_projects[:3]:
        activities.append(
            ActivityItemOut(
                activity_type="project",
                title=f"Brand Project: {proj.business_name}",
                detail=f"{proj.project_name} · {proj.reputation_status}",
                timestamp=proj.updated_at or proj.created_at,
            )
        )

    if user_project_ids:
        recent_assets = (
            db.query(GeneratedAsset)
            .filter(GeneratedAsset.project_id.in_(user_project_ids))
            .order_by(GeneratedAsset.created_at.desc())
            .limit(3)
            .all()
        )
        for asset in recent_assets:
            activities.append(
                ActivityItemOut(
                    activity_type="visual",
                    title=f"Visual Generated: {asset.asset_type}",
                    detail=asset.prompt[:90],
                    timestamp=asset.created_at,
                )
            )

        recent_identities = (
            db.query(BrandIdentity)
            .filter(BrandIdentity.project_id.in_(user_project_ids))
            .order_by(BrandIdentity.generated_at.desc())
            .limit(3)
            .all()
        )
        for ident in recent_identities:
            activities.append(
                ActivityItemOut(
                    activity_type="identity",
                    title="Brand Identity Saved",
                    detail=ident.tagline or ident.mission[:80],
                    timestamp=ident.generated_at,
                )
            )

    activities.sort(key=lambda item: item.timestamp, reverse=True)

    return DashboardStatsOut(
        total_projects=total_projects,
        total_brands=total_brands,
        total_brand_identities=total_brand_identities,
        total_generated_contents=total_generated_contents,
        total_generated_assets=total_generated_assets,
        total_uploaded_documents=total_uploaded_documents,
        active_campaigns=active_campaigns,
        recent_projects=recent_projects,
        recent_activities=activities[:6],
    )
