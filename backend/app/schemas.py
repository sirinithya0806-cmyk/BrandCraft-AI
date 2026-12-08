from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, ConfigDict, Field


SupportedLanguage = Literal["en", "te", "hi"]


BrandStyleType = Literal[
    "Modern",
    "Minimalistic",
    "Luxury",
    "Vintage",
    "Professional",
    "Creative",
]

ContentTypeOption = Literal[
    "Instagram captions",
    "Instagram post content",
    "Product descriptions",
    "Hashtag suggestions",
    "Advertisement copywriting",
    "Social media marketing content",
]

ToneOption = Literal[
    "Professional",
    "Friendly",
    "Luxury",
    "Creative",
    "Minimalistic",
    "Vintage",
    "Persuasive",
]

VisualAssetType = Literal[
    "Brand logo",
    "Promotional poster",
    "Instagram post",
    "Social media banner",
    "Product promotional image",
]


# ---------- Project Schemas ----------

class ProjectCreate(BaseModel):
    project_name: str = Field(..., min_length=2, max_length=200)
    business_name: str = Field(..., min_length=2, max_length=200)
    business_description: str = Field(..., min_length=10)
    industry: str = Field(..., min_length=2, max_length=150)
    target_audience: str = Field(..., min_length=2, max_length=250)
    brand_style: str = Field(..., min_length=2, max_length=100)
    location: Optional[str] = Field(None, max_length=200)
    website_url: Optional[str] = Field(None, max_length=500)


class ProjectUpdate(BaseModel):
    project_name: Optional[str] = Field(None, min_length=2, max_length=200)
    business_name: Optional[str] = Field(None, min_length=2, max_length=200)
    business_description: Optional[str] = Field(None, min_length=10)
    industry: Optional[str] = Field(None, min_length=2, max_length=150)
    target_audience: Optional[str] = Field(None, min_length=2, max_length=250)
    brand_style: Optional[str] = Field(None, min_length=2, max_length=100)
    location: Optional[str] = Field(None, max_length=200)
    website_url: Optional[str] = Field(None, max_length=500)


class BrandIdentityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: Optional[int] = None
    language: str = "en"
    brand_names: list[str]
    slogans: list[str]
    taglines: list[str]
    mission: str
    vision: str
    brand_story: Optional[str] = None
    brand_personality: Optional[str] = None
    brand_positioning: Optional[str] = None
    created_at: datetime


class GeneratedContentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: Optional[int] = None
    content_type: str
    generated_text: str
    tone: str
    created_at: datetime


class GeneratedAssetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: Optional[int] = None
    asset_type: str
    file_path: str
    image_url: Optional[str] = None
    prompt: str
    created_at: datetime


class UploadedDocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    project_id: int
    filename: str
    file_path: str
    created_at: datetime


class ProjectOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: Optional[int] = None
    project_name: str
    business_name: str
    business_description: str
    industry: str
    target_audience: str
    brand_style: str
    location: Optional[str] = None
    website_url: Optional[str] = None
    reputation_status: str = "Pending Evaluation"
    created_at: datetime
    updated_at: datetime


class ProjectDetailOut(ProjectOut):
    brand_identities: list[BrandIdentityOut] = []
    generated_contents: list[GeneratedContentOut] = []
    generated_assets: list[GeneratedAssetOut] = []
    uploaded_documents: list[UploadedDocumentOut] = []


class ActivityItemOut(BaseModel):
    activity_type: str
    title: str
    detail: str
    timestamp: datetime


class DashboardStatsOut(BaseModel):
    total_projects: int
    total_brands: int = 0
    total_brand_identities: int
    total_generated_contents: int
    total_generated_assets: int
    total_uploaded_documents: int
    active_campaigns: int = 0
    recent_projects: list[ProjectOut] = []
    recent_activities: list[ActivityItemOut] = []


class AssignProjectRequest(BaseModel):
    project_id: int = Field(..., gt=0)


# ---------- Brand Identity Generation Schemas ----------

class BrandGenerateRequest(BaseModel):
    project_id: Optional[int] = None
    business_name: str = Field(..., min_length=2, max_length=200)
    business_description: str = Field(..., min_length=10)
    industry: str = Field(..., min_length=2, max_length=150)
    target_audience: str = Field(..., min_length=2, max_length=250)
    brand_style: str = Field(..., min_length=2, max_length=100)
    language: SupportedLanguage = "en"


class BrandGenerateResponse(BaseModel):
    identity_id: Optional[int] = None
    brand_id: Optional[int] = None
    project_id: Optional[int] = None
    language: str = "en"
    brand_names: list[str]
    slogans: list[str]
    taglines: list[str]
    mission: str
    vision: str
    brand_personality: str
    brand_positioning: str
    brand_story: Optional[str] = None
    brand_descriptions: list[str] = []
    marketing_suggestions: list[str] = []


class BrandColorInput(BaseModel):
    color_name: str = Field(..., min_length=1, max_length=100)
    hex_code: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    color_type: Literal["primary", "secondary", "accent"] = "primary"


class BrandFontInput(BaseModel):
    font_name: str = Field(..., min_length=1, max_length=120)
    font_type: str = Field(default="serif", min_length=2, max_length=80)
    usage_type: Literal["heading", "body", "accent"] = "heading"


class BrandSaveRequest(BaseModel):
    identity_id: Optional[int] = Field(None, gt=0)
    project_id: Optional[int] = Field(None, gt=0)
    project_name: Optional[str] = Field(None, min_length=2, max_length=200)
    business_name: str = Field(..., min_length=2, max_length=200)
    business_description: str = Field(..., min_length=10)
    industry: str = Field(..., min_length=2, max_length=150)
    target_audience: str = Field(..., min_length=2, max_length=250)
    brand_style: str = Field(default="Luxury", min_length=2, max_length=100)
    language: SupportedLanguage = "en"
    brand_names: list[str] = Field(default_factory=list)
    slogans: list[str] = Field(default_factory=list)
    taglines: list[str] = Field(default_factory=list)
    mission: str = Field(..., min_length=5)
    vision: str = Field(..., min_length=5)
    brand_story: Optional[str] = None
    brand_personality: Optional[str] = None
    brand_positioning: Optional[str] = None
    brand_voice: Optional[str] = Field(None, max_length=150)
    tone: Optional[str] = Field(None, max_length=120)
    guidelines_notes: Optional[str] = None
    colors: list[BrandColorInput] = Field(default_factory=list)
    fonts: list[BrandFontInput] = Field(default_factory=list)


class BrandIdentitySavedOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    identity_id: int
    brand_id: Optional[int] = None
    project_id: Optional[int] = None
    language: str
    brand_names: list[str] = []
    slogans: list[str] = []
    taglines: list[str] = []
    mission: str
    vision: str
    brand_story: Optional[str] = None
    brand_personality: Optional[str] = None
    brand_positioning: Optional[str] = None
    generated_at: datetime


# ---------- Marketing Content Generation Schemas ----------

class ContentGenerateRequest(BaseModel):
    project_id: Optional[int] = None
    content_type: ContentTypeOption
    product_or_business_description: str = Field(..., min_length=10)
    target_audience: str = Field(..., min_length=2, max_length=250)
    tone: ToneOption
    keywords: list[str] = Field(default_factory=list)
    language: str = Field(default="English", min_length=2, max_length=60)


class ContentGenerateResponse(BaseModel):
    content_id: int
    project_id: Optional[int] = None
    content_type: str
    tone: str
    language: str
    generated_text: str
    hashtags: list[str] = []
    call_to_action: Optional[str] = None


# ---------- Visual Asset Generation Schemas ----------

class VisualGenerateRequest(BaseModel):
    project_id: Optional[int] = None
    asset_type: VisualAssetType
    prompt: str = Field(..., min_length=5, max_length=1500)
    brand_style: BrandStyleType
    color_preferences: str = Field(default="Burgundy, Gold, and Black", max_length=200)


class VisualGenerateResponse(BaseModel):
    asset_id: int
    project_id: Optional[int] = None
    generation_status: str
    asset_type: str
    brand_style: str
    file_path: str
    image_url: str
    prompt: str
    provider: str
    model: str


class VisualStudioBaseRequest(BaseModel):
    project_id: Optional[int] = Field(None, gt=0)
    brand_name: Optional[str] = Field(None, min_length=2, max_length=200)
    industry: Optional[str] = Field(None, min_length=2, max_length=150)
    business_description: Optional[str] = Field(None, min_length=5)
    prompt: str = Field(..., min_length=3, max_length=1500)
    brand_style: BrandStyleType = "Luxury"
    color_preferences: str = Field(default="Burgundy, Gold, and Black", max_length=200)


class LogoGenerateRequest(VisualStudioBaseRequest):
    pass


class PosterGenerateRequest(VisualStudioBaseRequest):
    product_name: Optional[str] = Field(None, max_length=200)
    promo_text: Optional[str] = Field(None, max_length=300)


class SocialPostGenerateRequest(VisualStudioBaseRequest):
    platform: Literal["Instagram", "Facebook"] = "Instagram"
    aspect_ratio: Literal["square", "portrait"] = "square"


class BannerGenerateRequest(VisualStudioBaseRequest):
    aspect_ratio: Literal["landscape", "square"] = "landscape"
    width: Optional[int] = Field(None, ge=512, le=1536)
    height: Optional[int] = Field(None, ge=512, le=1536)


class PackagingAssetGenerateRequest(VisualStudioBaseRequest):
    product_name: str = Field(..., min_length=2, max_length=200)
    packaging_type: str = Field(default="Luxury Box & Bottle", min_length=2, max_length=120)


class VisualRegenerateRequest(VisualStudioBaseRequest):
    asset_type: VisualAssetType = "Brand logo"
    aspect_ratio: Literal["square", "portrait", "landscape"] = "square"
    product_name: Optional[str] = Field(None, max_length=200)
    promo_text: Optional[str] = Field(None, max_length=300)
    packaging_type: Optional[str] = Field(None, max_length=120)


class VisualAssetDetailResponse(BaseModel):
    asset_id: int
    project_id: Optional[int] = None
    generation_status: str
    asset_type: str
    brand_style: str
    color_preferences: str
    user_prompt: str
    engineered_prompt: str
    design_notes: str = ""
    file_path: str
    image_url: str
    width: int
    height: int
    provider: str
    model: str
    created_at: datetime


# ---------- Chatbot & RAG Schemas ----------

class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(..., min_length=1)


class ChatbotRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    project_id: Optional[int] = None
    language: SupportedLanguage = "en"
    conversation_history: list[ChatMessage] = Field(default_factory=list)


class ChatbotResponse(BaseModel):
    response: str
    rag_used: bool = False
    retrieved_sources: list[str] = []


class RagQueryRequest(BaseModel):
    project_id: int = Field(..., gt=0)
    query: str = Field(..., min_length=2, max_length=2000)
    top_k: int = Field(default=4, ge=1, le=10)
    language: SupportedLanguage = "en"


class RagChunkOut(BaseModel):
    text: str
    filename: str
    document_id: int
    distance: Optional[float] = None


class RagQueryResponse(BaseModel):
    project_id: int
    query: str
    answer: str
    sources: list[RagChunkOut] = []


class RagUploadResponse(BaseModel):
    document_id: int
    project_id: int
    filename: str
    chunks_indexed: int
    message: str


# ============================================================================
# NORMALIZED 28-TABLE ARCHITECTURE SCHEMAS
# ============================================================================


# ---------- User Registration, Login & Profiles ----------

class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$", max_length=255)
    password: str = Field(..., min_length=6, max_length=128)
    business_role: Optional[str] = Field(None, max_length=120)
    preferred_language: SupportedLanguage = "en"


class UserLogin(BaseModel):
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(..., min_length=1)


class UserProfileOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    profile_id: int
    user_id: int
    profile_image: Optional[str] = None
    business_role: Optional[str] = None
    preferred_language: str


class UserProfileUpdate(BaseModel):
    profile_image: Optional[str] = Field(None, max_length=500)
    business_role: Optional[str] = Field(None, max_length=120)
    preferred_language: Optional[SupportedLanguage] = None


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: int
    name: str
    email: str
    created_at: datetime
    updated_at: datetime
    profile: Optional[UserProfileOut] = None


class UserLoginResponse(BaseModel):
    authenticated: bool
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    message: str


class ForgotPasswordRequest(BaseModel):
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ForgotPasswordResponse(BaseModel):
    message: str
    reset_token: Optional[str] = None
    expires_in_minutes: int = 15


class ResetPasswordRequest(BaseModel):
    email: str = Field(..., pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    reset_token: str = Field(..., min_length=6)
    new_password: str = Field(..., min_length=6, max_length=72)


# ---------- Normalized Brand Schemas ----------

class BrandCreate(BaseModel):
    user_id: Optional[int] = Field(None, gt=0)
    brand_name: str = Field(..., min_length=2, max_length=200)
    business_type: str = Field(..., min_length=2, max_length=150)
    industry: str = Field(..., min_length=2, max_length=150)
    target_audience: str = Field(..., min_length=2, max_length=250)
    business_description: str = Field(..., min_length=10)
    products: list[str] = Field(default_factory=list)


class BrandUpdate(BaseModel):
    brand_name: Optional[str] = Field(None, min_length=2, max_length=200)
    business_type: Optional[str] = Field(None, min_length=2, max_length=150)
    industry: Optional[str] = Field(None, min_length=2, max_length=150)
    target_audience: Optional[str] = Field(None, min_length=2, max_length=250)
    business_description: Optional[str] = Field(None, min_length=10)
    products: Optional[list[str]] = None


class BrandGuidelineCreate(BaseModel):
    brand_id: int = Field(..., gt=0)
    brand_voice: str = Field(..., min_length=2, max_length=150)
    tone: str = Field(..., min_length=2, max_length=120)
    personality: str = Field(..., min_length=2)
    design_rules: Optional[dict[str, Any]] = None


class BrandGuidelineOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    guideline_id: int
    brand_id: int
    brand_voice: str
    tone: str
    personality: str
    design_rules: Optional[dict[str, Any]] = None


class BrandColorCreate(BaseModel):
    brand_id: int = Field(..., gt=0)
    color_name: str = Field(..., min_length=2, max_length=100)
    hex_code: str = Field(..., pattern=r"^#[0-9A-Fa-f]{6}$")
    color_type: Literal["primary", "secondary", "accent"] = "primary"


class BrandColorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    color_id: int
    brand_id: int
    color_name: str
    hex_code: str
    color_type: str


class BrandFontCreate(BaseModel):
    brand_id: int = Field(..., gt=0)
    font_name: str = Field(..., min_length=2, max_length=120)
    font_type: str = Field(..., min_length=2, max_length=80)
    usage_type: Literal["heading", "body", "accent"] = "heading"


class BrandFontOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    font_id: int
    brand_id: int
    font_name: str
    font_type: str
    usage_type: str


class BrandIdentityBody(BaseModel):
    language: SupportedLanguage = "en"
    brand_name_suggestions: list[str] = Field(default_factory=list)
    tagline: Optional[str] = None
    slogan: Optional[str] = None
    mission: str = Field(..., min_length=5)
    vision: str = Field(..., min_length=5)
    brand_story: Optional[str] = None


class BrandIdentityCreate(BrandIdentityBody):
    brand_id: int = Field(..., gt=0)


class BrandIdentityUpdate(BaseModel):
    language: Optional[SupportedLanguage] = None
    brand_name_suggestions: Optional[list[str]] = None
    tagline: Optional[str] = None
    slogan: Optional[str] = None
    mission: Optional[str] = Field(None, min_length=5)
    vision: Optional[str] = Field(None, min_length=5)
    brand_story: Optional[str] = None


class BrandIdentityRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    identity_id: int
    brand_id: Optional[int] = None
    language: str
    brand_name_suggestions: list[str] = []
    tagline: Optional[str] = None
    slogan: Optional[str] = None
    mission: str
    vision: str
    brand_story: Optional[str] = None
    generated_at: datetime


# ---------- Brand Assets & Logo Concepts ----------

class BrandAssetCreate(BaseModel):
    brand_id: int = Field(..., gt=0)
    asset_type: str = Field(..., min_length=2, max_length=100)
    file_url: str = Field(..., min_length=2, max_length=500)
    file_format: str = Field(default="png", min_length=2, max_length=30)
    prompt: Optional[str] = None


class BrandAssetRecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    asset_id: int
    brand_id: int
    asset_type: str
    file_url: str
    file_format: str
    prompt: Optional[str] = None
    created_at: datetime


class LogoConceptBody(BaseModel):
    asset_id: Optional[int] = Field(None, gt=0)
    concept_name: str = Field(..., min_length=2, max_length=150)
    version: int = Field(default=1, ge=1)
    design_prompt: str = Field(..., min_length=5)
    selected: bool = False


class LogoConceptCreate(LogoConceptBody):
    brand_id: int = Field(..., gt=0)


class LogoConceptUpdate(BaseModel):
    concept_name: Optional[str] = Field(None, min_length=2, max_length=150)
    version: Optional[int] = Field(None, ge=1)
    selected: Optional[bool] = None
    design_prompt: Optional[str] = Field(None, min_length=5)
    asset_id: Optional[int] = Field(None, gt=0)


class LogoRefinementCreate(BaseModel):
    logo_id: int = Field(..., gt=0)
    color_changes: Optional[str] = None
    font_changes: Optional[str] = None
    symbol_changes: Optional[str] = None


class LogoRefinementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    refinement_id: int
    logo_id: int
    color_changes: Optional[str] = None
    font_changes: Optional[str] = None
    symbol_changes: Optional[str] = None
    updated_at: datetime


class LogoConceptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    logo_id: int
    brand_id: int
    asset_id: Optional[int] = None
    concept_name: str
    version: int
    design_prompt: str
    selected: bool
    created_at: datetime
    refinements: list[LogoRefinementOut] = []


# ---------- Marketing Campaigns ----------

class CampaignBody(BaseModel):
    campaign_name: str = Field(..., min_length=2, max_length=200)
    campaign_topic: str = Field(..., min_length=2, max_length=250)
    campaign_type: str = Field(..., min_length=2, max_length=100)


class CampaignCreate(CampaignBody):
    brand_id: int = Field(..., gt=0)


class CampaignContentCreate(BaseModel):
    campaign_id: int = Field(..., gt=0)
    content_type: str = Field(..., min_length=2, max_length=120)
    language: SupportedLanguage = "en"
    content_text: str = Field(..., min_length=5)
    asset_id: Optional[int] = Field(None, gt=0)
    hashtags: list[str] = Field(default_factory=list)


class CampaignContentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    content_id: int
    campaign_id: int
    content_type: str
    language: str
    content_text: str
    asset_id: Optional[int] = None
    hashtags: list[str] = []
    created_at: datetime


class CampaignOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    campaign_id: int
    brand_id: int
    campaign_name: str
    campaign_topic: str
    campaign_type: str
    created_at: datetime
    contents: list[CampaignContentOut] = []


# ---------- Customer Reviews & Sentiment ----------

class CustomerReviewCreate(BaseModel):
    brand_id: int = Field(..., gt=0)
    customer_name: str = Field(..., min_length=2, max_length=150)
    review_text: str = Field(..., min_length=3)
    source: str = Field(default="direct", min_length=2, max_length=100)


class CustomerReviewOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    review_id: int
    brand_id: int
    customer_name: str
    review_text: str
    source: str
    created_at: datetime


class SentimentAnalysisOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sentiment_id: int
    brand_id: int
    total_reviews: int
    positive_count: int
    negative_count: int
    neutral_count: int
    overall_summary: str
    created_at: datetime


# ---------- Brand Kit Export & AI Jobs ----------

class BrandKitCreate(BaseModel):
    brand_id: int = Field(..., gt=0)
    kit_name: str = Field(..., min_length=2, max_length=200)
    pdf_url: Optional[str] = Field(None, max_length=500)
    zip_url: Optional[str] = Field(None, max_length=500)
    status: Literal["pending", "completed", "failed"] = "pending"


class BrandKitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    kit_id: int
    brand_id: int
    kit_name: str
    pdf_url: Optional[str] = None
    zip_url: Optional[str] = None
    status: str
    generated_at: datetime


class AIGenerationJobCreate(BaseModel):
    user_id: int = Field(..., gt=0)
    brand_id: Optional[int] = Field(None, gt=0)
    feature_type: str = Field(..., min_length=2, max_length=100)
    input_data: dict[str, Any] = Field(default_factory=dict)
    model_name: Optional[str] = Field(None, max_length=150)


class AIGenerationJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job_id: int
    user_id: int
    brand_id: Optional[int] = None
    feature_type: str
    input_data: dict[str, Any]
    status: str
    model_name: Optional[str] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None


class BrandOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    brand_id: int
    user_id: int
    brand_name: str
    business_type: str
    industry: str
    target_audience: str
    business_description: str
    products: list[str] = []
    created_at: datetime
    updated_at: datetime


class BrandDetailOut(BrandOut):
    guidelines: list[BrandGuidelineOut] = []
    colors: list[BrandColorOut] = []
    fonts: list[BrandFontOut] = []
    identities: list[BrandIdentityRecordOut] = []
    assets: list[BrandAssetRecordOut] = []
    logo_concepts: list[LogoConceptOut] = []
    campaigns: list[CampaignOut] = []
    brand_kits: list[BrandKitOut] = []


class ProjectBrandDossierOut(BaseModel):
    project: ProjectOut
    brand: Optional[BrandOut] = None
    identities: list[BrandIdentitySavedOut] = []
    guidelines: list[BrandGuidelineOut] = []
    colors: list[BrandColorOut] = []
    fonts: list[BrandFontOut] = []


# ---------- Official Social Media OAuth & Publishing Schemas ----------


class SocialAccountOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    account_id: int
    user_id: int
    platform: str
    account_name: str
    external_account_id: str
    page_id: Optional[str] = None
    token_expires_at: Optional[datetime] = None
    connected_at: datetime
    is_expired: bool = False


class SocialDraftCreateRequest(BaseModel):
    project_id: Optional[int] = Field(None, gt=0)
    account_id: Optional[int] = Field(None, gt=0)
    platform: Literal["facebook", "instagram"] = "instagram"
    caption: str = Field(..., min_length=1, max_length=2200)
    image_url: str = Field(..., min_length=2, max_length=500)
    asset_id: Optional[int] = Field(None, gt=0)


class SocialPublishRequest(BaseModel):
    project_id: Optional[int] = Field(None, gt=0)
    account_id: int = Field(..., gt=0)
    caption: str = Field(..., min_length=1, max_length=2200)
    image_url: str = Field(..., min_length=2, max_length=500)
    asset_id: Optional[int] = Field(None, gt=0)
    public_image_url: Optional[str] = Field(None, max_length=600)
    confirmed_by_user: bool = False


class SocialPostOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    post_id: int
    user_id: int
    project_id: Optional[int] = None
    account_id: Optional[int] = None
    platform: str
    caption: str
    image_url: str
    asset_id: Optional[int] = None
    status: str
    platform_post_id: Optional[str] = None
    error_message: Optional[str] = None
    confirmed_by_user: bool
    created_at: datetime
    published_at: Optional[datetime] = None
