from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app import auth, models
from app.database import get_db
from app.models import GeneratedAsset
from app.schemas import (
    AssignProjectRequest,
    BannerGenerateRequest,
    GeneratedAssetOut,
    LogoGenerateRequest,
    PackagingAssetGenerateRequest,
    PosterGenerateRequest,
    SocialPostGenerateRequest,
    VisualAssetDetailResponse,
    VisualGenerateRequest,
    VisualGenerateResponse,
    VisualRegenerateRequest,
)
from app.services import ai_suite_service, groq_service, image_service, project_service

router = APIRouter(prefix="/api/visual", tags=["Visual Assets"])


def _resolve_brand_context(
    db: Session, payload, user_id: int
) -> tuple[str, str, str, dict]:
    """Resolve full grounded brand context (identity, colors, fonts, guidelines, products) from SQLite."""
    if payload.project_id is not None:
        project = project_service.get_project_or_404(db, payload.project_id, user_id=user_id)
        brand = (
            db.query(models.Brand)
            .filter(
                models.Brand.user_id == user_id,
                models.Brand.brand_name == project.business_name,
            )
            .first()
        )
        identity = (
            db.query(models.BrandIdentity)
            .filter(models.BrandIdentity.project_id == project.id)
            .order_by(models.BrandIdentity.generated_at.desc())
            .first()
        )
        colors = (
            [
                f"{c.color_name} ({c.hex_code})"
                for c in db.query(models.BrandColor)
                .filter(models.BrandColor.brand_id == brand.brand_id)
                .all()
            ]
            if brand
            else []
        )
        fonts = (
            [
                f"{f.font_name} ({f.usage_type})"
                for f in db.query(models.BrandFont)
                .filter(models.BrandFont.brand_id == brand.brand_id)
                .all()
            ]
            if brand
            else []
        )
        guideline = (
            db.query(models.BrandGuideline)
            .filter(models.BrandGuideline.brand_id == brand.brand_id)
            .first()
            if brand
            else None
        )
        brand_context = {
            "target_audience": project.target_audience,
            "tagline": identity.tagline if identity else None,
            "slogan": identity.slogan if identity else None,
            "personality": (
                (identity.brand_personality if identity else None)
                or (guideline.personality if guideline else None)
            ),
            "brand_voice": guideline.brand_voice if guideline else None,
            "products": (brand.products or []) if brand else [],
            "colors": colors,
            "fonts": ", ".join(fonts) if fonts else None,
        }
        return (
            payload.brand_name or project.business_name,
            payload.industry or project.industry,
            payload.business_description or project.business_description,
            brand_context,
        )

    if not payload.brand_name:
        raise HTTPException(
            status_code=422,
            detail="Provide either project_id or brand_name to generate a brand visual.",
        )

    return (
        payload.brand_name,
        payload.industry or "General Business",
        payload.business_description or payload.prompt,
        {},
    )


def _run_qwen_and_stability(
    db: Session,
    payload,
    user_id: int,
    asset_type: str,
    aspect_ratio: str = "square",
    width: int | None = None,
    height: int | None = None,
    product_name: str | None = None,
    promo_text: str | None = None,
    packaging_type: str | None = None,
) -> VisualAssetDetailResponse:
    """Orchestrate grounded Qwen prompt engineering -> Stability AI image generation -> SQLite persistence."""
    brand_name, industry, business_desc, brand_context = _resolve_brand_context(
        db, payload, user_id=user_id
    )

    qwen_prompt = groq_service.generate_visual_prompt_with_qwen(
        asset_type=asset_type,
        brand_name=brand_name,
        industry=industry,
        business_description=business_desc,
        user_prompt=payload.prompt,
        brand_style=payload.brand_style,
        color_preferences=payload.color_preferences,
        aspect_ratio=aspect_ratio,
        product_name=product_name,
        promo_text=promo_text,
        packaging_type=packaging_type,
        brand_context=brand_context,
    )

    img_result = image_service.generate_visual_asset(
        asset_type=asset_type,
        prompt=qwen_prompt["image_prompt"],
        brand_style=payload.brand_style,
        color_preferences=payload.color_preferences,
        negative_prompt=qwen_prompt["negative_prompt"],
        aspect_ratio=aspect_ratio,
        width=width,
        height=height,
        already_engineered=True,
    )

    asset = GeneratedAsset(
        project_id=payload.project_id,
        asset_type=asset_type,
        file_path=img_result["file_path"],
        prompt=img_result["prompt"],
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)

    # Also sync into normalized 28-table BrandAsset (+ LogoConcept / PackagingDesign) when linked
    if payload.project_id is not None:
        _, brand = ai_suite_service.ensure_studio_brand_for_project(
            db, payload.project_id, user_id=user_id
        )
        brand_asset = models.BrandAsset(
            brand_id=brand.brand_id,
            asset_type=asset_type,
            file_url=img_result["image_url"],
            file_format="png",
            prompt=img_result["prompt"],
        )
        db.add(brand_asset)
        db.flush()

        if asset_type == "Brand logo":
            existing = (
                db.query(models.LogoConcept)
                .filter(models.LogoConcept.brand_id == brand.brand_id)
                .count()
            )
            db.add(
                models.LogoConcept(
                    brand_id=brand.brand_id,
                    asset_id=brand_asset.asset_id,
                    concept_name=f"{brand_name} Logo v{existing + 1}",
                    version=existing + 1,
                    design_prompt=img_result["prompt"],
                    selected=existing == 0,
                )
            )
        elif asset_type == "Product promotional image" and product_name:
            db.add(
                models.PackagingDesign(
                    brand_id=brand.brand_id,
                    product_name=product_name,
                    packaging_type=packaging_type or "Custom Packaging",
                    design_prompt=img_result["prompt"],
                    asset_id=brand_asset.asset_id,
                )
            )
        db.commit()

    return VisualAssetDetailResponse(
        asset_id=asset.id,
        project_id=asset.project_id,
        generation_status="completed",
        asset_type=asset.asset_type,
        brand_style=payload.brand_style,
        color_preferences=payload.color_preferences,
        user_prompt=payload.prompt,
        engineered_prompt=img_result["prompt"],
        design_notes=qwen_prompt["design_notes"],
        file_path=asset.file_path,
        image_url=img_result["image_url"],
        width=img_result["width"],
        height=img_result["height"],
        provider=img_result["provider"],
        model=img_result["model"],
        created_at=asset.created_at,
    )


@router.post("/generate", response_model=VisualGenerateResponse, status_code=status.HTTP_201_CREATED)
def generate_visual(
    payload: VisualGenerateRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Generate a visual branding asset using Stable Diffusion and record it in SQLite."""
    if payload.project_id is not None:
        project_service.get_project_or_404(
            db, payload.project_id, user_id=current_user.user_id
        )

    result = image_service.generate_visual_asset(
        asset_type=payload.asset_type,
        prompt=payload.prompt,
        brand_style=payload.brand_style,
        color_preferences=payload.color_preferences,
    )

    asset = GeneratedAsset(
        project_id=payload.project_id,
        asset_type=payload.asset_type,
        file_path=result["file_path"],
        prompt=result["prompt"],
    )
    db.add(asset)
    db.commit()
    db.refresh(asset)

    return VisualGenerateResponse(
        asset_id=asset.id,
        project_id=asset.project_id,
        generation_status="completed",
        asset_type=asset.asset_type,
        brand_style=payload.brand_style,
        file_path=asset.file_path,
        image_url=result["image_url"],
        prompt=asset.prompt,
        provider=result["provider"],
        model=result["model"],
    )


@router.post("/logo", response_model=VisualAssetDetailResponse, status_code=status.HTTP_201_CREATED)
def generate_logo(
    payload: LogoGenerateRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Engineer a logo prompt with Groq Qwen and render the logo via Stability AI."""
    return _run_qwen_and_stability(
        db, payload, user_id=current_user.user_id, asset_type="Brand logo", aspect_ratio="square"
    )


@router.post("/poster", response_model=VisualAssetDetailResponse, status_code=status.HTTP_201_CREATED)
def generate_poster(
    payload: PosterGenerateRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Engineer a promotional poster prompt with Groq Qwen and render via Stability AI."""
    return _run_qwen_and_stability(
        db,
        payload,
        user_id=current_user.user_id,
        asset_type="Promotional poster",
        aspect_ratio="portrait",
        product_name=payload.product_name,
        promo_text=payload.promo_text,
    )


@router.post(
    "/social-post",
    response_model=VisualAssetDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_social_post(
    payload: SocialPostGenerateRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Engineer a social media post prompt with Groq Qwen and render via Stability AI."""
    return _run_qwen_and_stability(
        db,
        payload,
        user_id=current_user.user_id,
        asset_type="Instagram post",
        aspect_ratio=payload.aspect_ratio,
        promo_text=f"{payload.platform} {payload.aspect_ratio} post",
    )


@router.post("/banner", response_model=VisualAssetDetailResponse, status_code=status.HTTP_201_CREATED)
def generate_banner(
    payload: BannerGenerateRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Engineer a web/ad banner prompt with Groq Qwen and render via Stability AI."""
    return _run_qwen_and_stability(
        db,
        payload,
        user_id=current_user.user_id,
        asset_type="Social media banner",
        aspect_ratio=payload.aspect_ratio,
        width=payload.width,
        height=payload.height,
    )


@router.post(
    "/packaging",
    response_model=VisualAssetDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def generate_packaging_visual(
    payload: PackagingAssetGenerateRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Engineer a packaging concept prompt with Groq Qwen and render via Stability AI."""
    return _run_qwen_and_stability(
        db,
        payload,
        user_id=current_user.user_id,
        asset_type="Product promotional image",
        aspect_ratio="square",
        product_name=payload.product_name,
        packaging_type=payload.packaging_type,
    )


@router.post(
    "/regenerate",
    response_model=VisualAssetDetailResponse,
    status_code=status.HTTP_201_CREATED,
)
def regenerate_visual(
    payload: VisualRegenerateRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Regenerate an alternative visual design while preserving brand identity."""
    return _run_qwen_and_stability(
        db,
        payload,
        user_id=current_user.user_id,
        asset_type=payload.asset_type,
        aspect_ratio=payload.aspect_ratio,
        product_name=payload.product_name,
        promo_text=payload.promo_text,
        packaging_type=payload.packaging_type,
    )


@router.get("/history/{project_id}", response_model=list[GeneratedAssetOut])
def get_visual_history(
    project_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """List saved generated visual assets for an owned project from SQLite."""
    project_service.get_project_or_404(db, project_id, user_id=current_user.user_id)
    return (
        db.query(GeneratedAsset)
        .filter(GeneratedAsset.project_id == project_id)
        .order_by(GeneratedAsset.created_at.desc())
        .all()
    )


@router.patch("/{asset_id}/assign", response_model=GeneratedAssetOut)
def assign_asset_to_project(
    asset_id: int,
    payload: AssignProjectRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Attach a generated visual asset to an existing owned project."""
    project_service.get_project_or_404(
        db, payload.project_id, user_id=current_user.user_id
    )
    asset = db.query(GeneratedAsset).filter(GeneratedAsset.id == asset_id).first()
    if not asset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Generated asset with id {asset_id} was not found.",
        )
    asset.project_id = payload.project_id
    db.commit()
    db.refresh(asset)
    return asset
