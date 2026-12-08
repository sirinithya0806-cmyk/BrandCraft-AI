from typing import Optional
from fastapi import APIRouter, Depends, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session, joinedload

from app import auth, models
from app.database import get_db
from app.schemas import BrandStyleType, SupportedLanguage, ToneOption
from app.services import ai_suite_service

router = APIRouter(
    prefix="/api/ai",
    tags=["AI Branding Suite"],
    dependencies=[Depends(auth.get_current_user)],
)


# ---------- Request Schemas ----------

class LogoRefineRequest(BaseModel):
    project_id: int = Field(..., gt=0)
    concept_name: str = Field(..., min_length=2, max_length=150)
    base_prompt: str = Field(..., min_length=5, max_length=1500)
    color_changes: str = Field(default="", max_length=300)
    font_changes: str = Field(default="", max_length=300)
    symbol_changes: str = Field(default="", max_length=300)
    brand_style: BrandStyleType = "Luxury"
    generate_image: bool = False


class MoodboardRequest(BaseModel):
    project_id: int = Field(..., gt=0)
    theme_direction: str = Field(..., min_length=5, max_length=1000)
    brand_style: BrandStyleType = "Luxury"
    generate_image: bool = False


class CompetitorInput(BaseModel):
    competitor_name: str = Field(..., min_length=2, max_length=200)
    website_url: Optional[str] = Field(None, max_length=500)


class CompetitorAnalysisRequest(BaseModel):
    project_id: int = Field(..., gt=0)
    competitors: list[CompetitorInput] = Field(..., min_length=1, max_length=10)


class ConsistencyCheckRequest(BaseModel):
    project_id: int = Field(..., gt=0)
    content_or_asset_description: str = Field(..., min_length=10, max_length=4000)
    brand_voice: str = Field(default="Refined and authoritative", max_length=200)
    target_colors: str = Field(default="Burgundy, Gold, and Black", max_length=200)
    target_fonts: str = Field(default="Bodoni MT Bold and Cursive", max_length=200)


class CampaignGenerateRequest(BaseModel):
    project_id: int = Field(..., gt=0)
    campaign_name: str = Field(..., min_length=2, max_length=200)
    campaign_topic: str = Field(..., min_length=3, max_length=250)
    campaign_type: str = Field(default="Product Launch", min_length=2, max_length=100)
    language: SupportedLanguage = "en"


class PackagingDesignRequest(BaseModel):
    project_id: int = Field(..., gt=0)
    product_name: str = Field(..., min_length=2, max_length=200)
    packaging_type: str = Field(..., min_length=2, max_length=120)
    color_preferences: str = Field(default="Burgundy, Gold, and Black", max_length=200)
    material_preferences: str = Field(default="Matte textured box with gold foil", max_length=250)
    generate_image: bool = False


class WebsiteContentRequest(BaseModel):
    project_id: int = Field(..., gt=0)
    page_name: str = Field(..., min_length=2, max_length=150)
    language: SupportedLanguage = "en"
    tone: ToneOption = "Luxury"


class ReviewItemInput(BaseModel):
    customer_name: str = Field(..., min_length=1, max_length=150)
    review_text: str = Field(..., min_length=3, max_length=2000)
    source: str = Field(default="direct", max_length=100)


class SentimentAnalysisRequest(BaseModel):
    project_id: int = Field(..., gt=0)
    reviews: list[ReviewItemInput] = Field(..., min_length=1, max_length=25)


class GrowthAdvisorRequest(BaseModel):
    project_id: int = Field(..., gt=0)
    business_stage: str = Field(..., min_length=2, max_length=100)
    target_audience: str = Field(..., min_length=2, max_length=250)
    current_challenges: str = Field(default="", max_length=1000)


class MultilingualRequest(BaseModel):
    project_id: Optional[int] = Field(None, gt=0)
    source_text: str = Field(..., min_length=3, max_length=3000)
    target_language: SupportedLanguage = "te"
    content_goal: str = Field(default="Brand slogan and introduction", max_length=200)


# ---------- Endpoints ----------


@router.post("/logo-refine", status_code=status.HTTP_201_CREATED)
def refine_logo(payload: LogoRefineRequest, db: Session = Depends(get_db)):
    return ai_suite_service.generate_logo_refinement(
        db=db,
        project_id=payload.project_id,
        concept_name=payload.concept_name,
        base_prompt=payload.base_prompt,
        color_changes=payload.color_changes,
        font_changes=payload.font_changes,
        symbol_changes=payload.symbol_changes,
        brand_style=payload.brand_style,
        generate_image=payload.generate_image,
    )


@router.get("/logo-refine/{project_id}")
def get_logo_refinements(project_id: int, db: Session = Depends(get_db)):
    _, brand = ai_suite_service.ensure_studio_brand_for_project(db, project_id)
    concepts = (
        db.query(models.LogoConcept)
        .options(joinedload(models.LogoConcept.refinements))
        .filter(models.LogoConcept.brand_id == brand.brand_id)
        .order_by(models.LogoConcept.created_at.desc())
        .all()
    )
    return [
        {
            "logo_id": c.logo_id,
            "concept_name": c.concept_name,
            "version": c.version,
            "design_prompt": c.design_prompt,
            "selected": c.selected,
            "refinements": [
                {
                    "refinement_id": r.refinement_id,
                    "color_changes": r.color_changes,
                    "font_changes": r.font_changes,
                    "symbol_changes": r.symbol_changes,
                }
                for r in c.refinements
            ],
        }
        for c in concepts
    ]


@router.post("/moodboard", status_code=status.HTTP_201_CREATED)
def create_moodboard(payload: MoodboardRequest, db: Session = Depends(get_db)):
    return ai_suite_service.generate_moodboard(
        db=db,
        project_id=payload.project_id,
        theme_direction=payload.theme_direction,
        brand_style=payload.brand_style,
        generate_image=payload.generate_image,
    )


@router.get("/moodboard/{project_id}")
def list_moodboards(project_id: int, db: Session = Depends(get_db)):
    _, brand = ai_suite_service.ensure_studio_brand_for_project(db, project_id)
    boards = (
        db.query(models.Moodboard)
        .options(joinedload(models.Moodboard.items))
        .filter(models.Moodboard.brand_id == brand.brand_id)
        .order_by(models.Moodboard.created_at.desc())
        .all()
    )
    return [
        {
            "moodboard_id": b.moodboard_id,
            "title": b.title,
            "description": b.description,
            "created_at": b.created_at,
            "items": [
                {"item_type": it.item_type, "reference_url": it.reference_url}
                for it in b.items
            ],
        }
        for b in boards
    ]


@router.post("/competitor-analysis", status_code=status.HTTP_201_CREATED)
def run_competitor_analysis(payload: CompetitorAnalysisRequest, db: Session = Depends(get_db)):
    return ai_suite_service.analyze_competitors(
        db=db,
        project_id=payload.project_id,
        competitors=[c.model_dump() for c in payload.competitors],
    )


@router.get("/competitor-analysis/{project_id}")
def list_competitor_analyses(project_id: int, db: Session = Depends(get_db)):
    _, brand = ai_suite_service.ensure_studio_brand_for_project(db, project_id)
    rows = (
        db.query(models.CompetitorAnalysis)
        .filter(models.CompetitorAnalysis.brand_id == brand.brand_id)
        .order_by(models.CompetitorAnalysis.created_at.desc())
        .all()
    )
    return rows


@router.post("/consistency-check", status_code=status.HTTP_201_CREATED)
def run_consistency_check(payload: ConsistencyCheckRequest, db: Session = Depends(get_db)):
    return ai_suite_service.check_brand_consistency(
        db=db,
        project_id=payload.project_id,
        content_or_asset_description=payload.content_or_asset_description,
        brand_voice=payload.brand_voice,
        target_colors=payload.target_colors,
        target_fonts=payload.target_fonts,
    )


@router.get("/consistency-check/{project_id}")
def list_consistency_checks(project_id: int, db: Session = Depends(get_db)):
    _, brand = ai_suite_service.ensure_studio_brand_for_project(db, project_id)
    checks = (
        db.query(models.ConsistencyCheck)
        .options(joinedload(models.ConsistencyCheck.findings))
        .filter(models.ConsistencyCheck.brand_id == brand.brand_id)
        .order_by(models.ConsistencyCheck.checked_at.desc())
        .all()
    )
    return [
        {
            "check_id": c.check_id,
            "consistency_score": c.consistency_score,
            "overall_feedback": c.overall_feedback,
            "checked_at": c.checked_at,
            "findings": [
                {
                    "category": f.category,
                    "severity": f.severity,
                    "description": f.description,
                    "suggestion": f.suggestion,
                }
                for f in c.findings
            ],
        }
        for c in checks
    ]


@router.post("/campaign", status_code=status.HTTP_201_CREATED)
def create_ai_campaign(payload: CampaignGenerateRequest, db: Session = Depends(get_db)):
    return ai_suite_service.generate_campaign(
        db=db,
        project_id=payload.project_id,
        campaign_name=payload.campaign_name,
        campaign_topic=payload.campaign_topic,
        campaign_type=payload.campaign_type,
        language=payload.language,
    )


@router.get("/campaign/{project_id}")
def list_ai_campaigns(project_id: int, db: Session = Depends(get_db)):
    _, brand = ai_suite_service.ensure_studio_brand_for_project(db, project_id)
    campaigns = (
        db.query(models.Campaign)
        .options(joinedload(models.Campaign.contents))
        .filter(models.Campaign.brand_id == brand.brand_id)
        .order_by(models.Campaign.created_at.desc())
        .all()
    )
    return [
        {
            "campaign_id": c.campaign_id,
            "campaign_name": c.campaign_name,
            "campaign_topic": c.campaign_topic,
            "campaign_type": c.campaign_type,
            "created_at": c.created_at,
            "deliverables": [
                {
                    "content_id": item.content_id,
                    "content_type": item.content_type,
                    "language": item.language,
                    "content_text": item.content_text,
                    "hashtags": item.hashtags,
                }
                for item in c.contents
            ],
        }
        for c in campaigns
    ]


@router.post("/packaging", status_code=status.HTTP_201_CREATED)
def create_packaging_design(payload: PackagingDesignRequest, db: Session = Depends(get_db)):
    return ai_suite_service.generate_packaging_design(
        db=db,
        project_id=payload.project_id,
        product_name=payload.product_name,
        packaging_type=payload.packaging_type,
        color_preferences=payload.color_preferences,
        material_preferences=payload.material_preferences,
        generate_image=payload.generate_image,
    )


@router.get("/packaging/{project_id}")
def list_packaging_designs(project_id: int, db: Session = Depends(get_db)):
    _, brand = ai_suite_service.ensure_studio_brand_for_project(db, project_id)
    return (
        db.query(models.PackagingDesign)
        .filter(models.PackagingDesign.brand_id == brand.brand_id)
        .order_by(models.PackagingDesign.created_at.desc())
        .all()
    )


@router.post("/website", status_code=status.HTTP_201_CREATED)
def create_website_content(payload: WebsiteContentRequest, db: Session = Depends(get_db)):
    return ai_suite_service.generate_website_page(
        db=db,
        project_id=payload.project_id,
        page_name=payload.page_name,
        language=payload.language,
        tone=payload.tone,
    )


@router.get("/website/{project_id}")
def list_website_pages(project_id: int, db: Session = Depends(get_db)):
    _, brand = ai_suite_service.ensure_studio_brand_for_project(db, project_id)
    pages = (
        db.query(models.WebsitePage)
        .options(joinedload(models.WebsitePage.sections))
        .filter(models.WebsitePage.brand_id == brand.brand_id)
        .order_by(models.WebsitePage.created_at.desc())
        .all()
    )
    return [
        {
            "page_id": p.page_id,
            "page_name": p.page_name,
            "language": p.language,
            "meta_title": p.meta_title,
            "meta_description": p.meta_description,
            "sections": [
                {
                    "section_type": s.section_type,
                    "heading": s.heading,
                    "content": s.content,
                    "display_order": s.display_order,
                }
                for s in sorted(p.sections, key=lambda x: x.display_order)
            ],
        }
        for p in pages
    ]


@router.post("/sentiment", status_code=status.HTTP_201_CREATED)
def run_sentiment_analysis(payload: SentimentAnalysisRequest, db: Session = Depends(get_db)):
    return ai_suite_service.analyze_customer_sentiment(
        db=db,
        project_id=payload.project_id,
        reviews=[r.model_dump() for r in payload.reviews],
    )


@router.get("/sentiment/{project_id}")
def list_sentiment_analyses(project_id: int, db: Session = Depends(get_db)):
    _, brand = ai_suite_service.ensure_studio_brand_for_project(db, project_id)
    return (
        db.query(models.SentimentAnalysis)
        .filter(models.SentimentAnalysis.brand_id == brand.brand_id)
        .order_by(models.SentimentAnalysis.created_at.desc())
        .all()
    )


@router.post("/growth", status_code=status.HTTP_201_CREATED)
def create_growth_advice(payload: GrowthAdvisorRequest, db: Session = Depends(get_db)):
    return ai_suite_service.generate_growth_advice(
        db=db,
        project_id=payload.project_id,
        business_stage=payload.business_stage,
        target_audience=payload.target_audience,
        current_challenges=payload.current_challenges,
    )


@router.get("/growth/{project_id}")
def list_growth_advice(project_id: int, db: Session = Depends(get_db)):
    _, brand = ai_suite_service.ensure_studio_brand_for_project(db, project_id)
    return (
        db.query(models.GrowthRecommendation)
        .filter(models.GrowthRecommendation.brand_id == brand.brand_id)
        .order_by(models.GrowthRecommendation.created_at.desc())
        .all()
    )


@router.post("/multilingual")
def run_multilingual_assistant(payload: MultilingualRequest, db: Session = Depends(get_db)):
    return ai_suite_service.generate_multilingual_branding(
        db=db,
        project_id=payload.project_id,
        source_text=payload.source_text,
        target_language=payload.target_language,
        content_goal=payload.content_goal,
    )
