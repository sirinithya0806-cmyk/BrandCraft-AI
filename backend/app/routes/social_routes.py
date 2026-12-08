from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app import auth, models, schemas
from app.database import get_db
from app.services import social_service

router = APIRouter(prefix="/api/social", tags=["Social Media Publishing"])


@router.get("/oauth/url")
def get_meta_oauth_authorization_url(
    current_user: models.User = Depends(auth.get_current_user),
):
    """Generate an official Meta OAuth URL for connecting Facebook Pages & Instagram accounts."""
    return social_service.get_meta_oauth_url(current_user.user_id)


@router.get("/oauth/callback", response_class=HTMLResponse)
def meta_oauth_callback(
    code: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    error_description: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """Receive Meta OAuth authorization callback and persist connected Pages / IG accounts."""
    if error_description:
        return HTMLResponse(
            content=f"<h3>Meta Authorization Cancelled</h3><p>{error_description}</p><p>You may close this window and return to BrandCraft.</p>",
            status_code=400,
        )
    if not code or not state:
        return HTMLResponse(
            content="<h3>Invalid OAuth Callback</h3><p>Missing code or state parameter.</p>",
            status_code=400,
        )

    accounts = social_service.handle_meta_oauth_callback(db, code=code, state=state)
    names = ", ".join(f"{a.account_name} ({a.platform})" for a in accounts) or "No Pages/IG accounts found"
    return HTMLResponse(
        content=(
            "<html><body style='font-family:sans-serif;padding:2rem;background:#0b0a0d;color:#f7f1e3;'>"
            "<h2 style='color:#d4af37;'>Meta Account Connected</h2>"
            f"<p>Connected: {names}</p>"
            "<p>Return to <strong>BrandCraft Visual Studio</strong> and refresh Connected Accounts.</p>"
            "</body></html>"
        )
    )


@router.get("/accounts", response_model=list[schemas.SocialAccountOut])
def list_connected_social_accounts(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """List OAuth-connected social media accounts for the current user (tokens redacted)."""
    return social_service.list_social_accounts(db, current_user.user_id)


@router.delete("/accounts/{account_id}", status_code=status.HTTP_204_NO_CONTENT)
def disconnect_social_account(
    account_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Disconnect a user-owned social account."""
    social_service.disconnect_social_account(db, current_user.user_id, account_id)
    return None


@router.post("/drafts", response_model=schemas.SocialPostOut, status_code=status.HTTP_201_CREATED)
def create_social_draft(
    payload: schemas.SocialDraftCreateRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Save a visual post caption + image as a draft in SQLite without publishing."""
    return social_service.save_social_draft(db, current_user.user_id, payload)


@router.post("/publish", response_model=schemas.SocialPostOut, status_code=status.HTTP_201_CREATED)
def publish_social_post(
    payload: schemas.SocialPublishRequest,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """Publish a visual asset to Facebook Page or Instagram Professional after user confirmation."""
    return social_service.publish_social_post(db, current_user.user_id, payload)


@router.get("/posts", response_model=list[schemas.SocialPostOut])
def list_social_post_history(
    project_id: Optional[int] = Query(None, gt=0),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    """List drafts and publishing history with platform post IDs for the current user."""
    return social_service.list_social_posts(db, current_user.user_id, project_id=project_id)
