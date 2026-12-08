import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
from fastapi import HTTPException, status
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, joinedload

from app import models, schemas


# ============================================================================
# PASSWORD HASHING UTILITIES (Never store plain-text passwords)
# ============================================================================


def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password cannot exceed 72 bytes.",
        )
    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, stored_hash: str) -> bool:
    """Verify a plain-text password against its stored bcrypt (or legacy PBKDF2) hash."""
    if not stored_hash:
        return False

    if stored_hash.startswith(("$2a$", "$2b$", "$2y$")):
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"), stored_hash.encode("utf-8")
            )
        except ValueError:
            return False

    if stored_hash.startswith("pbkdf2_sha256$"):
        try:
            _algo, salt, hex_digest = stored_hash.split("$", 2)
        except ValueError:
            return False
        candidate = hashlib.pbkdf2_hmac(
            "sha256", plain_password.encode("utf-8"), salt.encode("utf-8"), 100_000
        ).hex()
        return hmac.compare_digest(candidate, hex_digest)

    return False


def _commit_transaction(db: Session) -> None:
    """Commit the current SQLAlchemy transaction and roll back cleanly on failure."""
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Database transaction failed: {exc}",
        ) from exc


# ============================================================================
# USER & PROFILE CRUD
# ============================================================================


def get_user_by_email(db: Session, email: str) -> Optional[models.User]:
    return db.query(models.User).filter(models.User.email == email.lower().strip()).first()


def get_user_by_id(db: Session, user_id: int) -> models.User:
    user = (
        db.query(models.User)
        .options(joinedload(models.User.profile))
        .filter(models.User.user_id == user_id)
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"User with user_id {user_id} was not found.",
        )
    return user


def create_user(db: Session, payload: schemas.UserRegister) -> models.User:
    """Register a new user and initialize their UserProfile."""
    normalized_email = payload.email.lower().strip()
    if get_user_by_email(db, normalized_email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"An account with email '{normalized_email}' already exists.",
        )

    user = models.User(
        name=payload.name.strip(),
        email=normalized_email,
        password_hash=hash_password(payload.password),
    )
    try:
        db.add(user)
        db.flush()

        profile = models.UserProfile(
            user_id=user.user_id,
            business_role=payload.business_role,
            preferred_language=payload.preferred_language,
        )
        db.add(profile)

        # Claim any legacy projects without a user_id when the first real user registers
        if normalized_email != "studio@brandcraft.local":
            other_real_users = (
                db.query(models.User)
                .filter(
                    models.User.email != "studio@brandcraft.local",
                    models.User.user_id != user.user_id,
                )
                .count()
            )
            if other_real_users == 0:
                db.query(models.Project).filter(models.Project.user_id.is_(None)).update(
                    {"user_id": user.user_id}
                )

        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to register user: {exc}",
        ) from exc

    db.refresh(user)
    return user


def create_password_reset_token(db: Session, email: str) -> tuple[str, int]:
    """Generate a single-use SHA-256 hashed password reset token valid for 15 minutes."""
    user = get_user_by_email(db, email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No account found with that email address.",
        )

    raw_token = secrets.token_urlsafe(12)
    token_hash = hashlib.sha256(raw_token.encode("utf-8")).hexdigest()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=15)

    # Invalidate previous unused tokens for this user
    db.query(models.PasswordResetToken).filter(
        models.PasswordResetToken.user_id == user.user_id,
        models.PasswordResetToken.used.is_(False),
    ).update({"used": True})

    record = models.PasswordResetToken(
        user_id=user.user_id,
        token_hash=token_hash,
        expires_at=expires_at,
        used=False,
    )
    db.add(record)
    _commit_transaction(db)
    return raw_token, 15


def reset_password_with_token(
    db: Session, email: str, reset_token: str, new_password: str
) -> None:
    """Validate a single-use reset token and update the user's bcrypt password hash."""
    user = get_user_by_email(db, email)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Invalid email or reset token.",
        )

    token_hash = hashlib.sha256(reset_token.strip().encode("utf-8")).hexdigest()
    record = (
        db.query(models.PasswordResetToken)
        .filter(
            models.PasswordResetToken.user_id == user.user_id,
            models.PasswordResetToken.token_hash == token_hash,
            models.PasswordResetToken.used.is_(False),
        )
        .order_by(models.PasswordResetToken.created_at.desc())
        .first()
    )

    if not record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used password reset token.",
        )

    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token has expired. Please request a new one.",
        )

    user.password_hash = hash_password(new_password)
    record.used = True
    _commit_transaction(db)


def authenticate_user(db: Session, payload: schemas.UserLogin) -> models.User:
    """Verify user email and password."""
    user = get_user_by_email(db, payload.email)
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )
    return user


def update_user_profile(
    db: Session, user_id: int, payload: schemas.UserProfileUpdate
) -> models.UserProfile:
    user = get_user_by_id(db, user_id)
    profile = user.profile
    if not profile:
        profile = models.UserProfile(user_id=user_id)
        db.add(profile)

    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(profile, key, value)
    db.commit()
    db.refresh(profile)
    return profile


# ============================================================================
# BRAND CRUD
# ============================================================================


def create_brand(db: Session, payload: schemas.BrandCreate) -> models.Brand:
    get_user_by_id(db, payload.user_id)
    brand = models.Brand(**payload.model_dump())
    db.add(brand)
    db.commit()
    db.refresh(brand)
    return brand


def get_brand(db: Session, brand_id: int, include_relations: bool = False) -> models.Brand:
    query = db.query(models.Brand)
    if include_relations:
        query = query.options(
            joinedload(models.Brand.guidelines),
            joinedload(models.Brand.colors),
            joinedload(models.Brand.fonts),
            joinedload(models.Brand.identities),
            joinedload(models.Brand.assets),
            joinedload(models.Brand.logo_concepts).joinedload(models.LogoConcept.refinements),
            joinedload(models.Brand.campaigns).joinedload(models.Campaign.contents),
            joinedload(models.Brand.brand_kits),
        )
    brand = query.filter(models.Brand.brand_id == brand_id).first()
    if not brand:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Brand with brand_id {brand_id} was not found.",
        )
    return brand


def list_brands_by_user(db: Session, user_id: int) -> list[models.Brand]:
    get_user_by_id(db, user_id)
    return (
        db.query(models.Brand)
        .filter(models.Brand.user_id == user_id)
        .order_by(models.Brand.updated_at.desc(), models.Brand.created_at.desc())
        .all()
    )


def update_brand(db: Session, brand_id: int, payload: schemas.BrandUpdate) -> models.Brand:
    brand = get_brand(db, brand_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one field to update.",
        )
    for key, value in updates.items():
        setattr(brand, key, value)
    db.commit()
    db.refresh(brand)
    return brand


def delete_brand(db: Session, brand_id: int) -> None:
    brand = get_brand(db, brand_id)
    db.delete(brand)
    _commit_transaction(db)


def get_owned_brand(
    db: Session,
    brand_id: int,
    user_id: int,
    include_relations: bool = False,
) -> models.Brand:
    """Fetch a brand and verify it belongs to the authenticated user."""
    brand = get_brand(db, brand_id, include_relations=include_relations)
    if brand.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this brand.",
        )
    return brand


def get_owned_logo(db: Session, logo_id: int, user_id: int) -> models.LogoConcept:
    """Fetch a logo concept and verify its parent brand belongs to the authenticated user."""
    concept = (
        db.query(models.LogoConcept)
        .options(
            joinedload(models.LogoConcept.brand),
            joinedload(models.LogoConcept.refinements),
        )
        .filter(models.LogoConcept.logo_id == logo_id)
        .first()
    )
    if not concept:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Logo concept {logo_id} was not found.",
        )
    if not concept.brand or concept.brand.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to access this logo concept.",
        )
    return concept


def update_logo_concept(
    db: Session,
    logo_id: int,
    user_id: int,
    payload: schemas.LogoConceptUpdate,
) -> models.LogoConcept:
    """Update fields or selection state of an owned logo concept inside a transaction."""
    concept = get_owned_logo(db, logo_id, user_id)
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Provide at least one logo field to update.",
        )
    if updates.get("selected") is True:
        db.query(models.LogoConcept).filter(
            models.LogoConcept.brand_id == concept.brand_id,
            models.LogoConcept.logo_id != concept.logo_id,
        ).update({"selected": False})
    for key, value in updates.items():
        setattr(concept, key, value)
    _commit_transaction(db)
    db.refresh(concept)
    return concept


def delete_logo_concept(db: Session, logo_id: int, user_id: int) -> None:
    """Delete an owned logo concept and its refinements."""
    concept = get_owned_logo(db, logo_id, user_id)
    db.delete(concept)
    _commit_transaction(db)


# ============================================================================
# BRAND GUIDELINES, COLORS & FONTS CRUD
# ============================================================================


def create_brand_guideline(
    db: Session, payload: schemas.BrandGuidelineCreate
) -> models.BrandGuideline:
    get_brand(db, payload.brand_id)
    guideline = models.BrandGuideline(**payload.model_dump())
    db.add(guideline)
    db.commit()
    db.refresh(guideline)
    return guideline


def add_brand_color(db: Session, payload: schemas.BrandColorCreate) -> models.BrandColor:
    get_brand(db, payload.brand_id)
    color = models.BrandColor(**payload.model_dump())
    db.add(color)
    db.commit()
    db.refresh(color)
    return color


def add_brand_font(db: Session, payload: schemas.BrandFontCreate) -> models.BrandFont:
    get_brand(db, payload.brand_id)
    font = models.BrandFont(**payload.model_dump())
    db.add(font)
    db.commit()
    db.refresh(font)
    return font


# ============================================================================
# BRAND IDENTITY CRUD
# ============================================================================


def create_brand_identity(
    db: Session, payload: schemas.BrandIdentityCreate
) -> models.BrandIdentity:
    get_brand(db, payload.brand_id)
    identity = models.BrandIdentity(
        brand_id=payload.brand_id,
        language=payload.language,
        brand_name_suggestions=payload.brand_name_suggestions,
        tagline=payload.tagline,
        slogan=payload.slogan,
        taglines=[payload.tagline] if payload.tagline else [],
        slogans=[payload.slogan] if payload.slogan else [],
        mission=payload.mission,
        vision=payload.vision,
        brand_story=payload.brand_story,
    )
    db.add(identity)
    db.commit()
    db.refresh(identity)
    return identity


def list_brand_identities_by_brand(db: Session, brand_id: int) -> list[models.BrandIdentity]:
    get_brand(db, brand_id)
    return (
        db.query(models.BrandIdentity)
        .filter(models.BrandIdentity.brand_id == brand_id)
        .order_by(models.BrandIdentity.generated_at.desc())
        .all()
    )


def update_brand_identity(
    db: Session, identity_id: int, payload: schemas.BrandIdentityUpdate
) -> models.BrandIdentity:
    identity = (
        db.query(models.BrandIdentity)
        .filter(models.BrandIdentity.identity_id == identity_id)
        .first()
    )
    if not identity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Brand identity {identity_id} was not found.",
        )
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(identity, key, value)
    db.commit()
    db.refresh(identity)
    return identity


def delete_brand_identity(db: Session, identity_id: int) -> None:
    identity = (
        db.query(models.BrandIdentity)
        .filter(models.BrandIdentity.identity_id == identity_id)
        .first()
    )
    if not identity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Brand identity {identity_id} was not found.",
        )
    db.delete(identity)
    db.commit()


# ============================================================================
# BRAND ASSETS, LOGO CONCEPTS & REFINEMENTS CRUD
# ============================================================================


def create_brand_asset(db: Session, payload: schemas.BrandAssetCreate) -> models.BrandAsset:
    get_brand(db, payload.brand_id)
    asset = models.BrandAsset(**payload.model_dump())
    db.add(asset)
    db.commit()
    db.refresh(asset)
    return asset


def list_brand_assets_by_brand(db: Session, brand_id: int) -> list[models.BrandAsset]:
    get_brand(db, brand_id)
    return (
        db.query(models.BrandAsset)
        .filter(models.BrandAsset.brand_id == brand_id)
        .order_by(models.BrandAsset.created_at.desc())
        .all()
    )


def create_logo_concept(db: Session, payload: schemas.LogoConceptCreate) -> models.LogoConcept:
    get_brand(db, payload.brand_id)
    if payload.selected:
        db.query(models.LogoConcept).filter(
            models.LogoConcept.brand_id == payload.brand_id
        ).update({"selected": False})
    concept = models.LogoConcept(**payload.model_dump())
    db.add(concept)
    db.commit()
    db.refresh(concept)
    return concept


def list_logo_concepts_by_brand(db: Session, brand_id: int) -> list[models.LogoConcept]:
    get_brand(db, brand_id)
    return (
        db.query(models.LogoConcept)
        .options(joinedload(models.LogoConcept.refinements))
        .filter(models.LogoConcept.brand_id == brand_id)
        .order_by(models.LogoConcept.version.asc(), models.LogoConcept.created_at.desc())
        .all()
    )


def select_logo_concept(db: Session, logo_id: int) -> models.LogoConcept:
    concept = (
        db.query(models.LogoConcept).filter(models.LogoConcept.logo_id == logo_id).first()
    )
    if not concept:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Logo concept {logo_id} was not found.",
        )
    db.query(models.LogoConcept).filter(
        models.LogoConcept.brand_id == concept.brand_id
    ).update({"selected": False})
    concept.selected = True
    db.commit()
    db.refresh(concept)
    return concept


def create_logo_refinement(
    db: Session, payload: schemas.LogoRefinementCreate
) -> models.LogoRefinement:
    concept = (
        db.query(models.LogoConcept).filter(models.LogoConcept.logo_id == payload.logo_id).first()
    )
    if not concept:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Logo concept {payload.logo_id} was not found.",
        )
    refinement = models.LogoRefinement(**payload.model_dump())
    db.add(refinement)
    db.commit()
    db.refresh(refinement)
    return refinement


# ============================================================================
# CAMPAIGNS, REVIEWS, BRAND KITS & PREVIOUS GENERATIONS
# ============================================================================


def create_campaign(db: Session, payload: schemas.CampaignCreate) -> models.Campaign:
    get_brand(db, payload.brand_id)
    campaign = models.Campaign(**payload.model_dump())
    db.add(campaign)
    db.commit()
    db.refresh(campaign)
    return campaign


def list_campaigns_by_brand(db: Session, brand_id: int) -> list[models.Campaign]:
    get_brand(db, brand_id)
    return (
        db.query(models.Campaign)
        .options(joinedload(models.Campaign.contents))
        .filter(models.Campaign.brand_id == brand_id)
        .order_by(models.Campaign.created_at.desc())
        .all()
    )


def create_campaign_content(
    db: Session, payload: schemas.CampaignContentCreate
) -> models.CampaignContent:
    campaign = (
        db.query(models.Campaign)
        .filter(models.Campaign.campaign_id == payload.campaign_id)
        .first()
    )
    if not campaign:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Campaign {payload.campaign_id} was not found.",
        )
    content = models.CampaignContent(**payload.model_dump())
    db.add(content)
    db.commit()
    db.refresh(content)
    return content


def create_customer_review(
    db: Session, payload: schemas.CustomerReviewCreate
) -> models.CustomerReview:
    get_brand(db, payload.brand_id)
    review = models.CustomerReview(**payload.model_dump())
    db.add(review)
    db.commit()
    db.refresh(review)
    return review


def list_reviews_by_brand(db: Session, brand_id: int) -> list[models.CustomerReview]:
    get_brand(db, brand_id)
    return (
        db.query(models.CustomerReview)
        .filter(models.CustomerReview.brand_id == brand_id)
        .order_by(models.CustomerReview.created_at.desc())
        .all()
    )


def create_brand_kit(db: Session, payload: schemas.BrandKitCreate) -> models.BrandKit:
    get_brand(db, payload.brand_id)
    kit = models.BrandKit(**payload.model_dump())
    db.add(kit)
    db.commit()
    db.refresh(kit)
    return kit


def list_brand_kits_by_brand(db: Session, brand_id: int) -> list[models.BrandKit]:
    get_brand(db, brand_id)
    return (
        db.query(models.BrandKit)
        .filter(models.BrandKit.brand_id == brand_id)
        .order_by(models.BrandKit.generated_at.desc())
        .all()
    )


def create_ai_job(db: Session, payload: schemas.AIGenerationJobCreate) -> models.AIGenerationJob:
    get_user_by_id(db, payload.user_id)
    if payload.brand_id is not None:
        get_brand(db, payload.brand_id)
    job = models.AIGenerationJob(**payload.model_dump(), status="running")
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def complete_ai_job(
    db: Session, job_id: int, status_value: str = "completed", error_message: Optional[str] = None
) -> models.AIGenerationJob:
    job = (
        db.query(models.AIGenerationJob)
        .filter(models.AIGenerationJob.job_id == job_id)
        .first()
    )
    if not job:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"AI generation job {job_id} was not found.",
        )
    job.status = status_value
    job.error_message = error_message
    job.completed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(job)
    return job


def get_previous_generations_by_brand(db: Session, brand_id: int) -> dict:
    """Retrieve all previously generated identities, logos, campaigns, kits, and AI jobs for a brand."""
    brand = get_brand(db, brand_id, include_relations=True)
    jobs = (
        db.query(models.AIGenerationJob)
        .filter(models.AIGenerationJob.brand_id == brand_id)
        .order_by(models.AIGenerationJob.created_at.desc())
        .all()
    )
    return {
        "brand": brand,
        "identities": brand.identities,
        "assets": brand.assets,
        "logo_concepts": brand.logo_concepts,
        "campaigns": brand.campaigns,
        "brand_kits": brand.brand_kits,
        "ai_jobs": jobs,
    }
