from datetime import datetime, timezone
from pathlib import Path
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.database import Base


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


# ============================================================================
# A. USER MANAGEMENT (Tables 1 - 2)
# ============================================================================


class User(Base):
    """Registered BrandCraft platform user."""

    __tablename__ = "users"

    user_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    name = Column(String(150), nullable=False)
    email = Column(String(255), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    profile = relationship(
        "UserProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    brands = relationship(
        "Brand",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    ai_generation_jobs = relationship(
        "AIGenerationJob",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class UserProfile(Base):
    """Extended profile preferences for a BrandCraft user."""

    __tablename__ = "user_profiles"

    profile_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    profile_image = Column(String(500), nullable=True)
    business_role = Column(String(120), nullable=True)
    preferred_language = Column(String(10), nullable=False, default="en")

    user = relationship("User", back_populates="profile")


# ============================================================================
# B. BRAND MANAGEMENT (Tables 3 - 7)
# ============================================================================


class Brand(Base):
    """Core brand entity belonging to a specific user."""

    __tablename__ = "brands"

    brand_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    brand_name = Column(String(200), nullable=False, index=True)
    business_type = Column(String(150), nullable=False)
    industry = Column(String(150), nullable=False, index=True)
    target_audience = Column(String(250), nullable=False)
    business_description = Column(Text, nullable=False)
    products = Column(JSON, nullable=True, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="brands")

    guidelines = relationship(
        "BrandGuideline",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    colors = relationship(
        "BrandColor",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    fonts = relationship(
        "BrandFont",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    identities = relationship(
        "BrandIdentity",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    assets = relationship(
        "BrandAsset",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    logo_concepts = relationship(
        "LogoConcept",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    moodboards = relationship(
        "Moodboard",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    competitors = relationship(
        "Competitor",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    competitor_analyses = relationship(
        "CompetitorAnalysis",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    consistency_checks = relationship(
        "ConsistencyCheck",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    campaigns = relationship(
        "Campaign",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    packaging_designs = relationship(
        "PackagingDesign",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    website_pages = relationship(
        "WebsitePage",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    customer_reviews = relationship(
        "CustomerReview",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    sentiment_analyses = relationship(
        "SentimentAnalysis",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    growth_recommendations = relationship(
        "GrowthRecommendation",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    brand_kits = relationship(
        "BrandKit",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    ai_generation_jobs = relationship(
        "AIGenerationJob",
        back_populates="brand",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class BrandGuideline(Base):
    """Brand voice, tone, personality, and design rules."""

    __tablename__ = "brand_guidelines"

    guideline_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    brand_voice = Column(String(150), nullable=False)
    tone = Column(String(120), nullable=False)
    personality = Column(Text, nullable=False)
    design_rules = Column(JSON, nullable=True)

    brand = relationship("Brand", back_populates="guidelines")


class BrandColor(Base):
    """Palette colors assigned to a brand."""

    __tablename__ = "brand_colors"

    color_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    color_name = Column(String(100), nullable=False)
    hex_code = Column(String(20), nullable=False)
    color_type = Column(String(50), nullable=False)  # primary, secondary, accent

    brand = relationship("Brand", back_populates="colors")


class BrandFont(Base):
    """Typography choices assigned to a brand."""

    __tablename__ = "brand_fonts"

    font_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    font_name = Column(String(120), nullable=False)
    font_type = Column(String(80), nullable=False)  # serif, cursive, sans-serif, display
    usage_type = Column(String(80), nullable=False)  # heading, body, accent

    brand = relationship("Brand", back_populates="fonts")


class BrandIdentity(Base):
    """Stores AI-generated brand identity records for brands (and legacy projects)."""

    __tablename__ = "brand_identities"

    identity_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    project_id = Column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    language = Column(String(10), nullable=False, default="en", index=True)
    brand_name_suggestions = Column(JSON, nullable=False, default=list)
    tagline = Column(Text, nullable=True)
    slogan = Column(Text, nullable=True)
    taglines = Column(JSON, nullable=False, default=list)
    slogans = Column(JSON, nullable=False, default=list)
    mission = Column(Text, nullable=False)
    vision = Column(Text, nullable=False)
    brand_story = Column(Text, nullable=True)
    brand_personality = Column(Text, nullable=True)
    brand_positioning = Column(Text, nullable=True)
    generated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="identities")
    project = relationship("Project", back_populates="brand_identities")

    @property
    def id(self) -> int:
        return self.identity_id

    @property
    def brand_names(self) -> list:
        return self.brand_name_suggestions or []

    @brand_names.setter
    def brand_names(self, value: list) -> None:
        self.brand_name_suggestions = value

    @property
    def created_at(self) -> datetime:
        return self.generated_at


# ============================================================================
# C. LOGO AND VISUAL ASSET MANAGEMENT (Tables 8 - 12)
# ============================================================================


class BrandAsset(Base):
    """Stores URLs and metadata for generated or uploaded brand visual assets."""

    __tablename__ = "brand_assets"

    asset_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    asset_type = Column(String(100), nullable=False, index=True)
    file_url = Column(String(500), nullable=False)
    file_format = Column(String(30), nullable=False, default="png")
    prompt = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="assets")
    logo_concepts = relationship("LogoConcept", back_populates="asset")
    moodboard_items = relationship("MoodboardItem", back_populates="asset")
    consistency_checks = relationship("ConsistencyCheck", back_populates="asset")
    campaign_contents = relationship("CampaignContent", back_populates="asset")
    packaging_designs = relationship("PackagingDesign", back_populates="asset")


class LogoConcept(Base):
    """Versioned logo concepts generated for a brand."""

    __tablename__ = "logo_concepts"

    logo_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    asset_id = Column(
        Integer,
        ForeignKey("brand_assets.asset_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    concept_name = Column(String(150), nullable=False)
    version = Column(Integer, nullable=False, default=1)
    design_prompt = Column(Text, nullable=False)
    selected = Column(Boolean, nullable=False, default=False, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="logo_concepts")
    asset = relationship("BrandAsset", back_populates="logo_concepts")
    refinements = relationship(
        "LogoRefinement",
        back_populates="logo",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class LogoRefinement(Base):
    """Iterative color, font, and symbol refinements on a logo concept."""

    __tablename__ = "logo_refinements"

    refinement_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    logo_id = Column(
        Integer,
        ForeignKey("logo_concepts.logo_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    color_changes = Column(Text, nullable=True)
    font_changes = Column(Text, nullable=True)
    symbol_changes = Column(Text, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    logo = relationship("LogoConcept", back_populates="refinements")


class Moodboard(Base):
    """Visual inspiration boards for a brand."""

    __tablename__ = "moodboards"

    moodboard_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="moodboards")
    items = relationship(
        "MoodboardItem",
        back_populates="moodboard",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class MoodboardItem(Base):
    """Individual visual assets or reference links within a moodboard."""

    __tablename__ = "moodboard_items"

    item_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    moodboard_id = Column(
        Integer,
        ForeignKey("moodboards.moodboard_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    asset_id = Column(
        Integer,
        ForeignKey("brand_assets.asset_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    item_type = Column(String(80), nullable=False)
    reference_url = Column(String(500), nullable=True)

    moodboard = relationship("Moodboard", back_populates="items")
    asset = relationship("BrandAsset", back_populates="moodboard_items")


# ============================================================================
# D. COMPETITOR ANALYSIS (Tables 13 - 15)
# ============================================================================


class Competitor(Base):
    """Tracked market competitors for a brand."""

    __tablename__ = "competitors"

    competitor_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    competitor_name = Column(String(200), nullable=False)
    website_url = Column(String(500), nullable=True)

    brand = relationship("Brand", back_populates="competitors")
    analysis_items = relationship(
        "CompetitorAnalysisItem",
        back_populates="competitor",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class CompetitorAnalysis(Base):
    """AI-generated competitive landscape analysis for a brand."""

    __tablename__ = "competitor_analyses"

    analysis_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    analysis_summary = Column(Text, nullable=False)
    positioning_comparison = Column(Text, nullable=True)
    marketing_comparison = Column(Text, nullable=True)
    competitors_json = Column(JSON, nullable=True, default=list)
    pricing_comparison = Column(Text, nullable=True)
    opportunities_threats = Column(JSON, nullable=True, default=dict)
    recommendations = Column(JSON, nullable=True, default=list)
    verified_facts = Column(JSON, nullable=True, default=list)
    retrieval_date = Column(DateTime(timezone=True), default=utcnow, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="competitor_analyses")
    items = relationship(
        "CompetitorAnalysisItem",
        back_populates="analysis",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class CompetitorAnalysisItem(Base):
    """Per-competitor breakdown inside a competitor analysis report."""

    __tablename__ = "competitor_analysis_items"

    item_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    analysis_id = Column(
        Integer,
        ForeignKey("competitor_analyses.analysis_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    competitor_id = Column(
        Integer,
        ForeignKey("competitors.competitor_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    strengths = Column(JSON, nullable=True)
    weaknesses = Column(JSON, nullable=True)
    branding_strategy = Column(Text, nullable=True)

    analysis = relationship("CompetitorAnalysis", back_populates="items")
    competitor = relationship("Competitor", back_populates="analysis_items")


# ============================================================================
# E. BRAND CONSISTENCY CHECKER (Tables 16 - 17)
# ============================================================================


class ConsistencyCheck(Base):
    """Evaluates whether an asset matches brand guidelines."""

    __tablename__ = "consistency_checks"

    check_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    asset_id = Column(
        Integer,
        ForeignKey("brand_assets.asset_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    consistency_score = Column(Float, nullable=False)
    overall_feedback = Column(Text, nullable=False)
    checked_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="consistency_checks")
    asset = relationship("BrandAsset", back_populates="consistency_checks")
    findings = relationship(
        "ConsistencyFinding",
        back_populates="check",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class ConsistencyFinding(Base):
    """Detailed compliance finding for a consistency check."""

    __tablename__ = "consistency_findings"

    finding_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    check_id = Column(
        Integer,
        ForeignKey("consistency_checks.check_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    category = Column(String(100), nullable=False)
    severity = Column(String(50), nullable=False)
    description = Column(Text, nullable=False)
    suggestion = Column(Text, nullable=True)

    check = relationship("ConsistencyCheck", back_populates="findings")


# ============================================================================
# F. MARKETING CAMPAIGN MANAGEMENT (Tables 18 - 19)
# ============================================================================


class Campaign(Base):
    """Marketing campaign belonging to a brand."""

    __tablename__ = "campaigns"

    campaign_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    campaign_name = Column(String(200), nullable=False)
    campaign_topic = Column(String(250), nullable=False)
    campaign_type = Column(String(100), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="campaigns")
    contents = relationship(
        "CampaignContent",
        back_populates="campaign",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class CampaignContent(Base):
    """Multilingual marketing copy & hashtags within a campaign."""

    __tablename__ = "campaign_contents"

    content_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    campaign_id = Column(
        Integer,
        ForeignKey("campaigns.campaign_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    content_type = Column(String(120), nullable=False)
    language = Column(String(10), nullable=False, default="en", index=True)
    content_text = Column(Text, nullable=False)
    asset_id = Column(
        Integer,
        ForeignKey("brand_assets.asset_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    hashtags = Column(JSON, nullable=True, default=list)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    campaign = relationship("Campaign", back_populates="contents")
    asset = relationship("BrandAsset", back_populates="campaign_contents")


# ============================================================================
# G. PACKAGING DESIGNER (Table 20)
# ============================================================================


class PackagingDesign(Base):
    """AI-assisted product packaging design specs & generated visuals."""

    __tablename__ = "packaging_designs"

    packaging_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_name = Column(String(200), nullable=False)
    packaging_type = Column(String(120), nullable=False)
    dimensions = Column(String(120), nullable=True)
    colors = Column(String(200), nullable=True)
    brand_style = Column(String(100), nullable=True)
    front_label_copy = Column(Text, nullable=True)
    back_label_copy = Column(Text, nullable=True)
    material_specs = Column(Text, nullable=True)
    design_prompt = Column(Text, nullable=False)
    asset_id = Column(
        Integer,
        ForeignKey("brand_assets.asset_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="packaging_designs")
    asset = relationship("BrandAsset", back_populates="packaging_designs")


# ============================================================================
# H. WEBSITE CONTENT GENERATOR (Tables 21 - 22)
# ============================================================================


class WebsitePage(Base):
    """Generated website page metadata in supported languages."""

    __tablename__ = "website_pages"

    page_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    page_name = Column(String(150), nullable=False)
    language = Column(String(10), nullable=False, default="en", index=True)
    meta_title = Column(String(200), nullable=True)
    meta_description = Column(Text, nullable=True)
    keywords = Column(JSON, nullable=True, default=list)
    page_description = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="website_pages")
    sections = relationship(
        "WebsiteSection",
        back_populates="page",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class WebsiteSection(Base):
    """Ordered content sections for a generated website page."""

    __tablename__ = "website_sections"

    section_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    page_id = Column(
        Integer,
        ForeignKey("website_pages.page_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    section_type = Column(String(100), nullable=False)
    heading = Column(String(250), nullable=False)
    content = Column(Text, nullable=False)
    display_order = Column(Integer, nullable=False, default=1)

    page = relationship("WebsitePage", back_populates="sections")


# ============================================================================
# I. SENTIMENT ANALYSIS (Tables 23 - 25)
# ============================================================================


class CustomerReview(Base):
    """Customer feedback collected for a brand."""

    __tablename__ = "customer_reviews"

    review_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    customer_name = Column(String(150), nullable=False)
    review_text = Column(Text, nullable=False)
    source = Column(String(100), nullable=False)
    source_url = Column(String(500), nullable=True)
    rating = Column(Float, nullable=True)
    review_date = Column(String(60), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="customer_reviews")
    sentiment_results = relationship(
        "SentimentResult",
        back_populates="review",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class SentimentAnalysis(Base):
    """Aggregated sentiment report across a brand's customer reviews."""

    __tablename__ = "sentiment_analyses"

    sentiment_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    total_reviews = Column(Integer, nullable=False, default=0)
    positive_count = Column(Integer, nullable=False, default=0)
    negative_count = Column(Integer, nullable=False, default=0)
    neutral_count = Column(Integer, nullable=False, default=0)
    overall_summary = Column(Text, nullable=False)
    keywords_positive = Column(JSON, nullable=True, default=list)
    keywords_negative = Column(JSON, nullable=True, default=list)
    complaints = Column(JSON, nullable=True, default=list)
    improvements = Column(JSON, nullable=True, default=list)
    platform_breakdown = Column(JSON, nullable=True, default=dict)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="sentiment_analyses")
    results = relationship(
        "SentimentResult",
        back_populates="sentiment_analysis",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class SentimentResult(Base):
    """Per-review sentiment classification linked to an analysis run."""

    __tablename__ = "sentiment_results"
    __table_args__ = (
        UniqueConstraint("sentiment_id", "review_id", name="uq_sentiment_review"),
    )

    result_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    sentiment_id = Column(
        Integer,
        ForeignKey("sentiment_analyses.sentiment_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    review_id = Column(
        Integer,
        ForeignKey("customer_reviews.review_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    sentiment = Column(String(40), nullable=False)  # positive, negative, neutral
    confidence_score = Column(Float, nullable=False)
    detected_themes = Column(JSON, nullable=True, default=list)

    sentiment_analysis = relationship("SentimentAnalysis", back_populates="results")
    review = relationship("CustomerReview", back_populates="sentiment_results")


# ============================================================================
# J. BRAND GROWTH ADVISOR (Table 26)
# ============================================================================


class GrowthRecommendation(Base):
    """AI strategic growth recommendations tailored to a brand."""

    __tablename__ = "growth_recommendations"

    recommendation_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    business_stage = Column(String(100), nullable=False)
    target_audience = Column(String(250), nullable=False)
    category = Column(String(100), nullable=False, default="Brand Strategy")
    expected_impact = Column(Text, nullable=True)
    recommendation = Column(Text, nullable=False)
    priority = Column(String(40), nullable=False, default="medium")
    status = Column(String(40), nullable=False, default="pending")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="growth_recommendations")


# ============================================================================
# K. BRAND KIT EXPORT (Table 27)
# ============================================================================


class BrandKit(Base):
    """Exported PDF and ZIP brand kit records."""

    __tablename__ = "brand_kits"

    kit_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    kit_name = Column(String(200), nullable=False)
    pdf_url = Column(String(500), nullable=True)
    zip_url = Column(String(500), nullable=True)
    status = Column(String(50), nullable=False, default="pending")
    generated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    brand = relationship("Brand", back_populates="brand_kits")


# ============================================================================
# L. AI GENERATION TRACKING (Table 28)
# ============================================================================


class AIGenerationJob(Base):
    """Audit log of AI generation jobs across text, image, and analysis modules."""

    __tablename__ = "ai_generation_jobs"

    job_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    brand_id = Column(
        Integer,
        ForeignKey("brands.brand_id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    feature_type = Column(String(100), nullable=False, index=True)
    input_data = Column(JSON, nullable=False, default=dict)
    status = Column(String(50), nullable=False, default="pending", index=True)
    model_name = Column(String(150), nullable=True)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)

    user = relationship("User", back_populates="ai_generation_jobs")
    brand = relationship("Brand", back_populates="ai_generation_jobs")


# ============================================================================
# EXISTING STUDIO PROJECT TABLES (Preserved for existing frontend & API routes)
# ============================================================================


class Project(Base):
    """Stores a user's branding project and business profile for existing studio routes."""

    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.user_id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    project_name = Column(String(200), nullable=False)
    business_name = Column(String(200), nullable=False)
    business_description = Column(Text, nullable=False)
    industry = Column(String(150), nullable=False)
    target_audience = Column(String(250), nullable=False)
    brand_style = Column(String(100), nullable=False)
    location = Column(String(200), nullable=True)
    website_url = Column(String(500), nullable=True)
    reputation_status = Column(String(60), nullable=False, default="Pending Evaluation")
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    brand_identities = relationship(
        "BrandIdentity", back_populates="project", cascade="all, delete-orphan"
    )
    generated_contents = relationship(
        "GeneratedContent", back_populates="project", cascade="all, delete-orphan"
    )
    generated_assets = relationship(
        "GeneratedAsset", back_populates="project", cascade="all, delete-orphan"
    )
    uploaded_documents = relationship(
        "UploadedDocument", back_populates="project", cascade="all, delete-orphan"
    )
    evaluations = relationship(
        "BrandEvaluation", back_populates="project", cascade="all, delete-orphan"
    )
    social_posts = relationship(
        "SocialPost", back_populates="project", cascade="all, delete-orphan"
    )


class GeneratedContent(Base):
    """Stores AI-generated marketing copy tied to a studio project."""

    __tablename__ = "generated_contents"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True)
    content_type = Column(String(120), nullable=False)
    generated_text = Column(Text, nullable=False)
    tone = Column(String(80), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    project = relationship("Project", back_populates="generated_contents")


class GeneratedAsset(Base):
    """Stores metadata and file paths for AI-generated visual assets."""

    __tablename__ = "generated_assets"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True)
    asset_type = Column(String(100), nullable=False)
    file_path = Column(String(500), nullable=False)
    prompt = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    project = relationship("Project", back_populates="generated_assets")

    @property
    def image_url(self) -> str:
        """Public static path where the generated asset is served."""
        path_obj = Path(self.file_path)
        if "visuals" in path_obj.parts and "uploads" in path_obj.parts:
            return f"/uploads/visuals/{path_obj.name}"
        return f"/generated_assets/{path_obj.name}"


class UploadedDocument(Base):
    """Tracks uploaded brand guideline documents indexed in ChromaDB."""

    __tablename__ = "uploaded_documents"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    project = relationship("Project", back_populates="uploaded_documents")


# ============================================================================
# AUTH RESET, OFFICIAL SOCIAL PUBLISHING & BRAND REPUTATION TABLES
# ============================================================================


class PasswordResetToken(Base):
    """Stores hashed single-use password reset tokens."""

    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash = Column(String(128), nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False)
    used = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class SocialAccount(Base):
    """Authorized OAuth social media accounts (Facebook Pages / Instagram Professional)."""

    __tablename__ = "social_accounts"

    account_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    platform = Column(String(50), nullable=False, index=True)  # facebook | instagram
    account_name = Column(String(200), nullable=False)
    external_account_id = Column(String(150), nullable=False)
    page_id = Column(String(150), nullable=True)
    access_token = Column(Text, nullable=False)
    token_expires_at = Column(DateTime(timezone=True), nullable=True)
    connected_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class SocialPost(Base):
    """Drafts and published social media posts with platform post IDs."""

    __tablename__ = "social_posts"

    post_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=True, index=True
    )
    account_id = Column(
        Integer,
        ForeignKey("social_accounts.account_id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    platform = Column(String(50), nullable=False)
    caption = Column(Text, nullable=False)
    image_url = Column(String(500), nullable=False)
    asset_id = Column(Integer, nullable=True)
    status = Column(String(40), nullable=False, default="draft")  # draft | published | failed
    platform_post_id = Column(String(200), nullable=True)
    error_message = Column(Text, nullable=True)
    confirmed_by_user = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    published_at = Column(DateTime(timezone=True), nullable=True)

    project = relationship("Project", back_populates="social_posts")


class BrandEvaluation(Base):
    """Google Search + Qwen sentiment reputation evaluation for a brand project."""

    __tablename__ = "brand_evaluations"

    evaluation_id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    project_id = Column(
        Integer, ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True
    )
    user_id = Column(
        Integer, ForeignKey("users.user_id", ondelete="CASCADE"), nullable=False, index=True
    )
    brand_name = Column(String(200), nullable=False)
    industry = Column(String(150), nullable=False)
    location = Column(String(200), nullable=True)
    website_url = Column(String(500), nullable=True)
    product_description = Column(Text, nullable=False)
    search_provider = Column(String(80), nullable=False)
    total_reviews = Column(Integer, nullable=False, default=0)
    positive_count = Column(Integer, nullable=False, default=0)
    negative_count = Column(Integer, nullable=False, default=0)
    neutral_count = Column(Integer, nullable=False, default=0)
    positive_pct = Column(Float, nullable=False, default=0.0)
    negative_pct = Column(Float, nullable=False, default=0.0)
    neutral_pct = Column(Float, nullable=False, default=0.0)
    decision = Column(String(80), nullable=False)  # Approved for Promotion | Not Approved for Promotion | Needs Manual Review
    decision_explanation = Column(Text, nullable=False)
    corrective_recommendations = Column(JSON, nullable=True, default=list)
    evaluated_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    project = relationship("Project", back_populates="evaluations")
    reviews = relationship(
        "BrandEvaluationReview",
        back_populates="evaluation",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class BrandEvaluationReview(Base):
    """Individual verified review or search snippet stored during brand reputation evaluation."""

    __tablename__ = "brand_evaluation_reviews"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    evaluation_id = Column(
        Integer,
        ForeignKey("brand_evaluations.evaluation_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    source_name = Column(String(150), nullable=False)
    source_url = Column(String(600), nullable=False)
    review_date = Column(String(60), nullable=True)
    review_text = Column(Text, nullable=False)
    sentiment = Column(String(40), nullable=False)  # positive | negative | neutral
    confidence_score = Column(Float, nullable=False, default=0.0)
    is_verified_brand_match = Column(Boolean, nullable=False, default=True)
    is_test_fixture = Column(Boolean, nullable=False, default=False)

    evaluation = relationship("BrandEvaluation", back_populates="reviews")
