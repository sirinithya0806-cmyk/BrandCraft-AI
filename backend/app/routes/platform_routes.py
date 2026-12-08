from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app import auth, crud, models, schemas
from app.database import get_db

router = APIRouter(prefix="/api", tags=["Users, Brands, Identities, Logos & Campaigns"])


# ============================================================================
# USER MANAGEMENT
# ============================================================================


@router.post("/users/register", response_model=schemas.UserOut, status_code=status.HTTP_201_CREATED)
def register_user(payload: schemas.UserRegister, db: Session = Depends(get_db)):
    """Register a new user with bcrypt password hashing (never returns password_hash)."""
    return crud.create_user(db, payload)


@router.post("/users/login", response_model=schemas.UserLoginResponse)
def login_user(payload: schemas.UserLogin, db: Session = Depends(get_db)):
    """Authenticate a user and issue a signed JWT access token."""
    user = crud.authenticate_user(db, payload)
    token = auth.create_access_token(user_id=user.user_id, email=user.email)
    return schemas.UserLoginResponse(
        authenticated=True,
        access_token=token,
        token_type="bearer",
        user=user,
        message="Login successful.",
    )


@router.get("/users/me", response_model=schemas.UserOut)
def get_current_user_profile(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Return the currently authenticated user's details and profile."""
    return crud.get_user_by_id(db, current_user.user_id)


@router.post("/users/forgot-password", response_model=schemas.ForgotPasswordResponse)
def forgot_password(payload: schemas.ForgotPasswordRequest, db: Session = Depends(get_db)):
    """Create a single-use password reset token (15 min expiry) for local reset flow."""
    raw_token, ttl = crud.create_password_reset_token(db, payload.email)
    return schemas.ForgotPasswordResponse(
        message="Single-use password reset token generated. Enter it below to reset your password.",
        reset_token=raw_token,
        expires_in_minutes=ttl,
    )


@router.post("/users/reset-password")
def reset_password(payload: schemas.ResetPasswordRequest, db: Session = Depends(get_db)):
    """Verify reset token and update password using bcrypt."""
    crud.reset_password_with_token(
        db=db,
        email=payload.email,
        reset_token=payload.reset_token,
        new_password=payload.new_password,
    )
    return {"message": "Password has been reset successfully. You can now log in."}


@router.put("/users/{user_id}/profile", response_model=schemas.UserProfileOut)
def update_profile(
    user_id: int,
    payload: schemas.UserProfileUpdate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Update the authenticated user's profile preferences."""
    if user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only update your own profile.",
        )
    return crud.update_user_profile(db, user_id, payload)


# ============================================================================
# BRAND MANAGEMENT (Authenticated & Ownership-Scoped)
# ============================================================================


@router.post("/brands/", response_model=schemas.BrandOut, status_code=status.HTTP_201_CREATED)
def create_brand(
    payload: schemas.BrandCreate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Create a brand owned by the authenticated user."""
    if payload.user_id is not None and payload.user_id != current_user.user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot create a brand for another user.",
        )
    scoped_payload = payload.model_copy(update={"user_id": current_user.user_id})
    return crud.create_brand(db, scoped_payload)


@router.get("/brands/", response_model=list[schemas.BrandOut])
def list_my_brands(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """List all brands owned by the authenticated user."""
    return crud.list_brands_by_user(db, current_user.user_id)


@router.get("/brands/{brand_id}", response_model=schemas.BrandDetailOut)
def get_brand_detail(
    brand_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve full details for an owned brand."""
    return crud.get_owned_brand(db, brand_id, current_user.user_id, include_relations=True)


@router.put("/brands/{brand_id}", response_model=schemas.BrandOut)
def update_brand(
    brand_id: int,
    payload: schemas.BrandUpdate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Update an owned brand."""
    crud.get_owned_brand(db, brand_id, current_user.user_id)
    return crud.update_brand(db, brand_id, payload)


@router.delete("/brands/{brand_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_brand(
    brand_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Delete an owned brand and cascade-delete all related records."""
    crud.get_owned_brand(db, brand_id, current_user.user_id)
    crud.delete_brand(db, brand_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ============================================================================
# BRAND IDENTITY (Scoped to Owned Brand)
# ============================================================================


@router.post(
    "/brands/{brand_id}/identity",
    response_model=schemas.BrandIdentityRecordOut,
    status_code=status.HTTP_201_CREATED,
)
def save_brand_identity(
    brand_id: int,
    payload: schemas.BrandIdentityBody,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Save a brand identity record for an owned brand (en, te, or hi)."""
    crud.get_owned_brand(db, brand_id, current_user.user_id)
    identity_payload = schemas.BrandIdentityCreate(brand_id=brand_id, **payload.model_dump())
    return crud.create_brand_identity(db, identity_payload)


@router.get("/brands/{brand_id}/identity", response_model=list[schemas.BrandIdentityRecordOut])
def get_brand_identities(
    brand_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """List saved brand identities for an owned brand."""
    crud.get_owned_brand(db, brand_id, current_user.user_id)
    return crud.list_brand_identities_by_brand(db, brand_id)


# ============================================================================
# LOGO MANAGEMENT (Scoped to Owned Brand)
# ============================================================================


@router.post(
    "/brands/{brand_id}/logos",
    response_model=schemas.LogoConceptOut,
    status_code=status.HTTP_201_CREATED,
)
def create_brand_logo(
    brand_id: int,
    payload: schemas.LogoConceptBody,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Create a logo concept for an owned brand."""
    crud.get_owned_brand(db, brand_id, current_user.user_id)
    logo_payload = schemas.LogoConceptCreate(brand_id=brand_id, **payload.model_dump())
    return crud.create_logo_concept(db, logo_payload)


@router.get("/brands/{brand_id}/logos", response_model=list[schemas.LogoConceptOut])
def list_brand_logos(
    brand_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """List all logo concepts for an owned brand."""
    crud.get_owned_brand(db, brand_id, current_user.user_id)
    return crud.list_logo_concepts_by_brand(db, brand_id)


@router.put("/logos/{logo_id}", response_model=schemas.LogoConceptOut)
def update_logo(
    logo_id: int,
    payload: schemas.LogoConceptUpdate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Update or select an owned logo concept."""
    return crud.update_logo_concept(db, logo_id, current_user.user_id, payload)


@router.delete("/logos/{logo_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_logo(
    logo_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Delete an owned logo concept and its refinements."""
    crud.delete_logo_concept(db, logo_id, current_user.user_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/brands/logos/refine",
    response_model=schemas.LogoRefinementOut,
    status_code=status.HTTP_201_CREATED,
)
def refine_logo(
    payload: schemas.LogoRefinementCreate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Save refinement notes for an owned logo concept."""
    crud.get_owned_logo(db, payload.logo_id, current_user.user_id)
    return crud.create_logo_refinement(db, payload)


# ============================================================================
# CAMPAIGN MANAGEMENT (Scoped to Owned Brand)
# ============================================================================


@router.post(
    "/brands/{brand_id}/campaigns",
    response_model=schemas.CampaignOut,
    status_code=status.HTTP_201_CREATED,
)
def create_brand_campaign(
    brand_id: int,
    payload: schemas.CampaignBody,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Create a marketing campaign for an owned brand."""
    crud.get_owned_brand(db, brand_id, current_user.user_id)
    campaign_payload = schemas.CampaignCreate(brand_id=brand_id, **payload.model_dump())
    return crud.create_campaign(db, campaign_payload)


@router.get("/brands/{brand_id}/campaigns", response_model=list[schemas.CampaignOut])
def list_brand_campaigns(
    brand_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """List all marketing campaigns for an owned brand."""
    crud.get_owned_brand(db, brand_id, current_user.user_id)
    return crud.list_campaigns_by_brand(db, brand_id)
