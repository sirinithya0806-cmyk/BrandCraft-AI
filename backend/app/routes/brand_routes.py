from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import auth, models
from app.database import get_db
from app.models import (
    Brand,
    BrandColor,
    BrandFont,
    BrandGuideline,
    BrandIdentity,
    Project,
)
from app.schemas import (
    AssignProjectRequest,
    BrandGenerateRequest,
    BrandGenerateResponse,
    BrandIdentityOut,
    BrandSaveRequest,
    ProjectBrandDossierOut,
    ProjectCreate,
)
from app.services import ai_suite_service, groq_service, project_service

router = APIRouter(prefix="/api/brand", tags=["Brand Identity"])


def _get_owned_identity_or_404(
    db: Session, identity_id: int, user_id: int
) -> BrandIdentity:
    identity = (
        db.query(BrandIdentity)
        .filter(BrandIdentity.identity_id == identity_id)
        .first()
    )
    if not identity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Brand identity with id {identity_id} was not found.",
        )

    owner_id: Optional[int] = None
    if identity.project_id is not None:
        proj = db.query(Project).filter(Project.id == identity.project_id).first()
        if proj:
            owner_id = proj.user_id
    if owner_id is None and identity.brand_id is not None:
        brand = db.query(Brand).filter(Brand.brand_id == identity.brand_id).first()
        if brand:
            owner_id = brand.user_id

    if owner_id is not None and owner_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this brand identity.",
        )
    return identity


def _build_project_dossier(
    db: Session, project: Project, brand: Optional[Brand]
) -> ProjectBrandDossierOut:
    identities = (
        db.query(BrandIdentity)
        .filter(BrandIdentity.project_id == project.id)
        .order_by(BrandIdentity.generated_at.desc(), BrandIdentity.identity_id.desc())
        .all()
    )
    guidelines = (
        db.query(BrandGuideline)
        .filter(BrandGuideline.brand_id == brand.brand_id)
        .all()
        if brand
        else []
    )
    colors = (
        db.query(BrandColor)
        .filter(BrandColor.brand_id == brand.brand_id)
        .all()
        if brand
        else []
    )
    fonts = (
        db.query(BrandFont)
        .filter(BrandFont.brand_id == brand.brand_id)
        .all()
        if brand
        else []
    )
    return ProjectBrandDossierOut(
        project=project,
        brand=brand,
        identities=identities,
        guidelines=guidelines,
        colors=colors,
        fonts=fonts,
    )


def _persist_brand_dossier(
    db: Session,
    current_user: models.User,
    payload: BrandSaveRequest,
    existing_identity: Optional[BrandIdentity] = None,
) -> ProjectBrandDossierOut:
    target_project_id = payload.project_id or (
        existing_identity.project_id if existing_identity else None
    )

    if target_project_id is not None:
        project = project_service.get_project_or_404(
            db, target_project_id, user_id=current_user.user_id
        )
        project.business_name = payload.business_name.strip()
        if payload.project_name:
            project.project_name = payload.project_name.strip()
        project.business_description = payload.business_description.strip()
        project.industry = payload.industry.strip()
        project.target_audience = payload.target_audience.strip()
        project.brand_style = payload.brand_style.strip()
        db.commit()
        db.refresh(project)
    else:
        project = project_service.create_project(
            db,
            ProjectCreate(
                project_name=(payload.project_name or payload.business_name).strip(),
                business_name=payload.business_name.strip(),
                industry=payload.industry.strip(),
                business_description=payload.business_description.strip(),
                target_audience=payload.target_audience.strip(),
                brand_style=payload.brand_style.strip(),
            ),
            user_id=current_user.user_id,
        )

    project, brand = ai_suite_service.ensure_studio_brand_for_project(
        db, project.id, user_id=current_user.user_id
    )
    brand.business_type = payload.brand_style.strip()
    brand.industry = payload.industry.strip()
    brand.target_audience = payload.target_audience.strip()
    brand.business_description = payload.business_description.strip()

    slogans_list = [s.strip() for s in payload.slogans if s and s.strip()]
    taglines_list = [t.strip() for t in payload.taglines if t and t.strip()]
    names_list = [n.strip() for n in payload.brand_names if n and n.strip()]
    if not names_list:
        names_list = [payload.business_name.strip()]

    if existing_identity is not None:
        identity = existing_identity
        identity.project_id = project.id
        identity.brand_id = brand.brand_id
        identity.language = payload.language
        identity.brand_name_suggestions = names_list
        identity.slogans = slogans_list
        identity.taglines = taglines_list
        identity.slogan = slogans_list[0] if slogans_list else None
        identity.tagline = taglines_list[0] if taglines_list else None
        identity.mission = payload.mission.strip()
        identity.vision = payload.vision.strip()
        identity.brand_story = (payload.brand_story or "").strip() or None
        identity.brand_personality = (payload.brand_personality or "").strip() or None
        identity.brand_positioning = (payload.brand_positioning or "").strip() or None
    else:
        identity = BrandIdentity(
            project_id=project.id,
            brand_id=brand.brand_id,
            language=payload.language,
            brand_name_suggestions=names_list,
            slogans=slogans_list,
            taglines=taglines_list,
            slogan=slogans_list[0] if slogans_list else None,
            tagline=taglines_list[0] if taglines_list else None,
            mission=payload.mission.strip(),
            vision=payload.vision.strip(),
            brand_story=(payload.brand_story or "").strip() or None,
            brand_personality=(payload.brand_personality or "").strip() or None,
            brand_positioning=(payload.brand_positioning or "").strip() or None,
        )
        db.add(identity)

    # Save/update BrandGuideline if voice, tone, personality, or guideline notes supplied
    if (
        payload.brand_voice
        or payload.tone
        or payload.guidelines_notes
        or payload.brand_personality
    ):
        guideline = (
            db.query(BrandGuideline)
            .filter(BrandGuideline.brand_id == brand.brand_id)
            .first()
        )
        voice_val = (payload.brand_voice or payload.brand_style or "Refined").strip()[:150]
        tone_val = (payload.tone or payload.brand_style or "Luxury Editorial").strip()[:120]
        personality_val = (
            payload.brand_personality or "Authentic, consistent, and customer-focused"
        ).strip()
        design_rules_val = {
            "notes": (payload.guidelines_notes or "").strip(),
            "brand_style": payload.brand_style.strip(),
            "brand_positioning": (payload.brand_positioning or "").strip(),
        }
        if guideline:
            guideline.brand_voice = voice_val
            guideline.tone = tone_val
            guideline.personality = personality_val
            guideline.design_rules = design_rules_val
        else:
            db.add(
                BrandGuideline(
                    brand_id=brand.brand_id,
                    brand_voice=voice_val,
                    tone=tone_val,
                    personality=personality_val,
                    design_rules=design_rules_val,
                )
            )

    # Replace colors if supplied
    if payload.colors:
        db.query(BrandColor).filter(BrandColor.brand_id == brand.brand_id).delete()
        for c in payload.colors:
            db.add(
                BrandColor(
                    brand_id=brand.brand_id,
                    color_name=c.color_name.strip(),
                    hex_code=c.hex_code.upper(),
                    color_type=c.color_type,
                )
            )

    # Replace fonts if supplied
    if payload.fonts:
        db.query(BrandFont).filter(BrandFont.brand_id == brand.brand_id).delete()
        for f in payload.fonts:
            db.add(
                BrandFont(
                    brand_id=brand.brand_id,
                    font_name=f.font_name.strip(),
                    font_type=f.font_type.strip(),
                    usage_type=f.usage_type,
                )
            )

    db.commit()
    db.refresh(project)
    db.refresh(brand)
    return _build_project_dossier(db, project, brand)


@router.post("/generate", response_model=BrandGenerateResponse, status_code=status.HTTP_200_OK)
def generate_brand(
    payload: BrandGenerateRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Generate brand names, slogans, taglines, mission, vision, personality, and positioning."""
    linked_brand_id: Optional[int] = None
    if payload.project_id is not None:
        _, brand = ai_suite_service.ensure_studio_brand_for_project(
            db, payload.project_id, user_id=current_user.user_id
        )
        linked_brand_id = brand.brand_id

    result = groq_service.generate_brand_identity(
        business_name=payload.business_name,
        business_description=payload.business_description,
        industry=payload.industry,
        target_audience=payload.target_audience,
        brand_style=payload.brand_style,
        language=payload.language,
    )

    slogans_list = list(result.get("slogans", []))
    taglines_list = list(result.get("taglines", []))

    identity = BrandIdentity(
        project_id=payload.project_id,
        brand_id=linked_brand_id,
        language=payload.language,
        brand_name_suggestions=list(result.get("brand_names", [])),
        slogans=slogans_list,
        taglines=taglines_list,
        slogan=slogans_list[0] if slogans_list else None,
        tagline=taglines_list[0] if taglines_list else None,
        mission=str(result.get("mission", "")),
        vision=str(result.get("vision", "")),
        brand_story=str(result.get("brand_story", "")) or None,
        brand_personality=str(result.get("brand_personality", "")),
        brand_positioning=str(result.get("brand_positioning", "")),
    )
    db.add(identity)
    db.commit()
    db.refresh(identity)

    return BrandGenerateResponse(
        identity_id=identity.id,
        brand_id=identity.brand_id,
        project_id=identity.project_id,
        language=identity.language,
        brand_names=identity.brand_names,
        slogans=identity.slogans,
        taglines=identity.taglines,
        mission=identity.mission,
        vision=identity.vision,
        brand_personality=identity.brand_personality or "",
        brand_positioning=identity.brand_positioning or "",
        brand_story=identity.brand_story,
        brand_descriptions=list(result.get("brand_descriptions", [])),
        marketing_suggestions=list(result.get("marketing_suggestions", [])),
    )


@router.post("/save", response_model=ProjectBrandDossierOut, status_code=status.HTTP_201_CREATED)
def save_full_brand_identity(
    payload: BrandSaveRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Save or update complete brand identity, guidelines, voice, colors, and typography to SQLite."""
    existing: Optional[BrandIdentity] = None
    if payload.identity_id is not None:
        existing = _get_owned_identity_or_404(
            db, payload.identity_id, current_user.user_id
        )
    return _persist_brand_dossier(db, current_user, payload, existing_identity=existing)


@router.put("/{identity_id}", response_model=ProjectBrandDossierOut)
def update_saved_brand_identity(
    identity_id: int,
    payload: BrandSaveRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Update an existing owned brand identity record and linked guidelines/palette/fonts."""
    existing = _get_owned_identity_or_404(db, identity_id, current_user.user_id)
    return _persist_brand_dossier(db, current_user, payload, existing_identity=existing)


@router.get("/history/{project_id}", response_model=ProjectBrandDossierOut)
def get_project_brand_dossier(
    project_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve all saved brand identities, guidelines, colors, and fonts for an owned project."""
    project = project_service.get_project_or_404(
        db, project_id, user_id=current_user.user_id
    )
    brand = (
        db.query(Brand)
        .filter(
            Brand.user_id == current_user.user_id,
            Brand.brand_name == project.business_name,
        )
        .first()
    )
    return _build_project_dossier(db, project, brand)


@router.delete("/{identity_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_saved_brand_identity(
    identity_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Delete an owned brand identity record from SQLite."""
    identity = _get_owned_identity_or_404(db, identity_id, current_user.user_id)
    db.delete(identity)
    db.commit()
    return None


@router.patch("/{identity_id}/assign", response_model=BrandIdentityOut)
def assign_brand_to_project(
    identity_id: int,
    payload: AssignProjectRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Attach a saved brand identity record to an existing owned project."""
    _, brand = ai_suite_service.ensure_studio_brand_for_project(
        db, payload.project_id, user_id=current_user.user_id
    )
    identity = _get_owned_identity_or_404(db, identity_id, current_user.user_id)
    identity.project_id = payload.project_id
    identity.brand_id = brand.brand_id
    db.commit()
    db.refresh(identity)
    return identity
