import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Optional
from urllib.parse import urlencode

import httpx
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app import models, schemas
from app.config import BASE_DIR, get_settings
from app.services import project_service

META_GRAPH_BASE = "https://graph.facebook.com/v20.0"
META_OAUTH_DIALOG = "https://www.facebook.com/v20.0/dialog/oauth"
META_OAUTH_SCOPES = (
    "pages_show_list,pages_read_engagement,pages_manage_posts,"
    "pages_read_user_content,instagram_basic,instagram_content_publish"
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _sign_oauth_state(user_id: int) -> str:
    settings = get_settings()
    secret = (settings.jwt_secret_key or "brandcraft-local-state").encode("utf-8")
    nonce = secrets.token_hex(8)
    ts = str(int(_utcnow().timestamp()))
    payload = f"{user_id}:{nonce}:{ts}"
    sig = hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return f"{payload}:{sig}"


def _verify_oauth_state(state: str) -> int:
    settings = get_settings()
    secret = (settings.jwt_secret_key or "brandcraft-local-state").encode("utf-8")
    parts = (state or "").split(":")
    if len(parts) != 4:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid OAuth state parameter.",
        )
    user_id_str, nonce, ts_str, sig = parts
    payload = f"{user_id_str}:{nonce}:{ts_str}"
    expected_sig = hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    if not hmac.compare_digest(sig, expected_sig):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth state signature verification failed.",
        )
    try:
        ts = int(ts_str)
        user_id = int(user_id_str)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed OAuth state payload.",
        ) from exc

    if int(_utcnow().timestamp()) - ts > 1800:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="OAuth authorization request expired. Please start again.",
        )
    return user_id


def _require_meta_config() -> tuple[str, str, str]:
    settings = get_settings()
    app_id = (settings.meta_app_id or "").strip()
    app_secret = (settings.meta_app_secret or "").strip()
    redirect_uri = (
        settings.meta_redirect_uri or "http://127.0.0.1:8000/api/social/oauth/callback"
    ).strip()

    if not app_id or not app_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Official Meta OAuth is not configured on the backend. "
                "Add META_APP_ID and META_APP_SECRET in backend/.env to connect "
                "Facebook Pages and Instagram Professional accounts via official OAuth."
            ),
        )
    return app_id, app_secret, redirect_uri


def get_meta_oauth_url(user_id: int) -> dict:
    """Build the official Meta OAuth authorization URL."""
    app_id, _, redirect_uri = _require_meta_config()
    state = _sign_oauth_state(user_id)
    query = urlencode(
        {
            "client_id": app_id,
            "redirect_uri": redirect_uri,
            "state": state,
            "scope": META_OAUTH_SCOPES,
            "response_type": "code",
        }
    )
    return {
        "platform": "meta",
        "authorization_url": f"{META_OAUTH_DIALOG}?{query}",
        "scopes": META_OAUTH_SCOPES.split(","),
        "redirect_uri": redirect_uri,
    }


def _upsert_social_account(
    db: Session,
    user_id: int,
    platform: str,
    account_name: str,
    external_account_id: str,
    access_token: str,
    page_id: Optional[str],
    expires_in_seconds: Optional[int],
) -> models.SocialAccount:
    expires_at = (
        _utcnow() + timedelta(seconds=expires_in_seconds)
        if expires_in_seconds and expires_in_seconds > 0
        else None
    )
    existing = (
        db.query(models.SocialAccount)
        .filter(
            models.SocialAccount.user_id == user_id,
            models.SocialAccount.platform == platform,
            models.SocialAccount.external_account_id == external_account_id,
        )
        .first()
    )
    if existing:
        existing.account_name = account_name
        existing.access_token = access_token
        existing.page_id = page_id
        existing.token_expires_at = expires_at
        existing.connected_at = _utcnow()
        db.flush()
        return existing

    account = models.SocialAccount(
        user_id=user_id,
        platform=platform,
        account_name=account_name,
        external_account_id=external_account_id,
        page_id=page_id,
        access_token=access_token,
        token_expires_at=expires_at,
    )
    db.add(account)
    db.flush()
    return account


def handle_meta_oauth_callback(db: Session, code: str, state: str) -> list[models.SocialAccount]:
    """Exchange Meta OAuth authorization code and store Pages / Instagram Professional accounts."""
    app_id, app_secret, redirect_uri = _require_meta_config()
    user_id = _verify_oauth_state(state)

    try:
        with httpx.Client(timeout=20.0) as client:
            token_resp = client.get(
                f"{META_GRAPH_BASE}/oauth/access_token",
                params={
                    "client_id": app_id,
                    "redirect_uri": redirect_uri,
                    "client_secret": app_secret,
                    "code": code,
                },
            )
            token_data = token_resp.json()
            if token_resp.status_code >= 400 or "access_token" not in token_data:
                msg = token_data.get("error", {}).get("message") or "Failed to exchange Meta OAuth code."
                raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=msg)

            user_token = token_data["access_token"]
            expires_in = token_data.get("expires_in")

            pages_resp = client.get(
                f"{META_GRAPH_BASE}/me/accounts",
                params={
                    "fields": "id,name,access_token,instagram_business_account{id,username}",
                    "access_token": user_token,
                },
            )
            pages_data = pages_resp.json()
            if pages_resp.status_code >= 400:
                msg = pages_data.get("error", {}).get("message") or "Failed to fetch Meta Pages."
                raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=msg)
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Network error contacting Meta Graph API: {exc}",
        ) from exc

    saved_accounts: list[models.SocialAccount] = []
    for page in pages_data.get("data", []):
        page_id = str(page.get("id") or "")
        page_name = str(page.get("name") or f"Facebook Page {page_id}")
        page_token = str(page.get("access_token") or user_token)
        if page_id:
            saved_accounts.append(
                _upsert_social_account(
                    db=db,
                    user_id=user_id,
                    platform="facebook",
                    account_name=page_name,
                    external_account_id=page_id,
                    access_token=page_token,
                    page_id=page_id,
                    expires_in_seconds=expires_in,
                )
            )
        ig_biz = page.get("instagram_business_account")
        if isinstance(ig_biz, dict) and ig_biz.get("id"):
            ig_id = str(ig_biz["id"])
            ig_name = f"@{ig_biz.get('username') or ig_id}"
            saved_accounts.append(
                _upsert_social_account(
                    db=db,
                    user_id=user_id,
                    platform="instagram",
                    account_name=ig_name,
                    external_account_id=ig_id,
                    access_token=page_token,
                    page_id=page_id,
                    expires_in_seconds=expires_in,
                )
            )

    db.commit()
    for acc in saved_accounts:
        db.refresh(acc)
    return saved_accounts


def to_account_out(account: models.SocialAccount) -> schemas.SocialAccountOut:
    now = _utcnow()
    expires = account.token_expires_at
    if expires and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    is_expired = bool(expires and expires <= now)
    return schemas.SocialAccountOut(
        account_id=account.account_id,
        user_id=account.user_id,
        platform=account.platform,
        account_name=account.account_name,
        external_account_id=account.external_account_id,
        page_id=account.page_id,
        token_expires_at=account.token_expires_at,
        connected_at=account.connected_at,
        is_expired=is_expired,
    )


def list_social_accounts(db: Session, user_id: int) -> list[schemas.SocialAccountOut]:
    rows = (
        db.query(models.SocialAccount)
        .filter(models.SocialAccount.user_id == user_id)
        .order_by(models.SocialAccount.connected_at.desc())
        .all()
    )
    return [to_account_out(r) for r in rows]


def get_owned_social_account(
    db: Session, user_id: int, account_id: int
) -> models.SocialAccount:
    acc = (
        db.query(models.SocialAccount)
        .filter(models.SocialAccount.account_id == account_id)
        .first()
    )
    if not acc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Connected social account {account_id} was not found.",
        )
    if acc.user_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You do not have permission to use this social account.",
        )
    return acc


def disconnect_social_account(db: Session, user_id: int, account_id: int) -> None:
    acc = get_owned_social_account(db, user_id, account_id)
    db.delete(acc)
    db.commit()


def _resolve_local_asset_file(image_url: str) -> Optional[Path]:
    clean = (image_url or "").split("?")[0].strip()
    if clean.startswith("/uploads/visuals/"):
        candidate = BASE_DIR / "uploads" / "visuals" / Path(clean).name
        if candidate.exists():
            return candidate
    if clean.startswith("/generated_assets/"):
        candidate = BASE_DIR / "generated_assets" / Path(clean).name
        if candidate.exists():
            return candidate
    return None


def save_social_draft(
    db: Session, user_id: int, payload: schemas.SocialDraftCreateRequest
) -> models.SocialPost:
    if payload.project_id is not None:
        project_service.get_project_or_404(db, payload.project_id, user_id=user_id)

    platform = payload.platform
    if payload.account_id is not None:
        acc = get_owned_social_account(db, user_id, payload.account_id)
        platform = acc.platform

    draft = models.SocialPost(
        user_id=user_id,
        project_id=payload.project_id,
        account_id=payload.account_id,
        platform=platform,
        caption=payload.caption.strip(),
        image_url=payload.image_url.strip(),
        asset_id=payload.asset_id,
        status="draft",
        confirmed_by_user=False,
    )
    db.add(draft)
    db.commit()
    db.refresh(draft)
    return draft


def publish_social_post(
    db: Session, user_id: int, payload: schemas.SocialPublishRequest
) -> models.SocialPost:
    """Publish a visual asset via official Meta Graph API ONLY after explicit user confirmation."""
    if not payload.confirmed_by_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Explicit user confirmation is required before publishing to social media.",
        )

    if payload.project_id is not None:
        project_service.get_project_or_404(db, payload.project_id, user_id=user_id)

    acc = get_owned_social_account(db, user_id, payload.account_id)
    post = models.SocialPost(
        user_id=user_id,
        project_id=payload.project_id,
        account_id=acc.account_id,
        platform=acc.platform,
        caption=payload.caption.strip(),
        image_url=payload.image_url.strip(),
        asset_id=payload.asset_id,
        status="failed",
        confirmed_by_user=True,
    )
    db.add(post)

    # Check token expiry
    now = _utcnow()
    expires = acc.token_expires_at
    if expires and expires.tzinfo is None:
        expires = expires.replace(tzinfo=timezone.utc)
    if expires and expires <= now:
        post.error_message = "OAuth access token expired. Reconnect your account via Meta OAuth."
        db.commit()
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=post.error_message)

    public_url = (payload.public_image_url or "").strip()
    if not public_url and payload.image_url.startswith("https://"):
        public_url = payload.image_url.strip()

    try:
        with httpx.Client(timeout=30.0) as client:
            if acc.platform == "facebook":
                local_file = _resolve_local_asset_file(payload.image_url)
                endpoint = f"{META_GRAPH_BASE}/{acc.external_account_id}/photos"
                if local_file:
                    with open(local_file, "rb") as img_fp:
                        resp = client.post(
                            endpoint,
                            data={"caption": payload.caption.strip(), "access_token": acc.access_token},
                            files={"source": (local_file.name, img_fp, "image/png")},
                        )
                elif public_url:
                    resp = client.post(
                        endpoint,
                        data={
                            "url": public_url,
                            "caption": payload.caption.strip(),
                            "access_token": acc.access_token,
                        },
                    )
                else:
                    post.error_message = "Image file not found on server and no HTTPS URL provided."
                    db.commit()
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST, detail=post.error_message
                    )

                body = resp.json()
                if resp.status_code >= 400 or not (body.get("post_id") or body.get("id")):
                    err_msg = (
                        body.get("error", {}).get("message")
                        or f"Facebook API error ({resp.status_code})."
                    )
                    post.error_message = err_msg
                    db.commit()
                    raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=err_msg)

                post.platform_post_id = str(body.get("post_id") or body.get("id"))

            elif acc.platform == "instagram":
                if not public_url.startswith("https://"):
                    post.error_message = (
                        "Instagram Content Publishing API requires a publicly reachable HTTPS image_url. "
                        "Save as a Draft or provide a public HTTPS URL for the asset."
                    )
                    db.commit()
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST, detail=post.error_message
                    )

                create_resp = client.post(
                    f"{META_GRAPH_BASE}/{acc.external_account_id}/media",
                    data={
                        "image_url": public_url,
                        "caption": payload.caption.strip(),
                        "access_token": acc.access_token,
                    },
                )
                create_body = create_resp.json()
                creation_id = create_body.get("id")
                if create_resp.status_code >= 400 or not creation_id:
                    err_msg = (
                        create_body.get("error", {}).get("message")
                        or "Instagram container creation failed."
                    )
                    post.error_message = err_msg
                    db.commit()
                    raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=err_msg)

                pub_resp = client.post(
                    f"{META_GRAPH_BASE}/{acc.external_account_id}/media_publish",
                    data={"creation_id": creation_id, "access_token": acc.access_token},
                )
                pub_body = pub_resp.json()
                if pub_resp.status_code >= 400 or not pub_body.get("id"):
                    err_msg = (
                        pub_body.get("error", {}).get("message")
                        or "Instagram media publish failed."
                    )
                    post.error_message = err_msg
                    db.commit()
                    raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail=err_msg)

                post.platform_post_id = str(pub_body["id"])

            else:
                post.error_message = f"Unsupported social publishing platform: {acc.platform}."
                db.commit()
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST, detail=post.error_message
                )

    except HTTPException:
        raise
    except httpx.RequestError as exc:
        post.error_message = f"Network error contacting Meta Graph API: {exc}"
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY, detail=post.error_message
        ) from exc

    post.status = "published"
    post.error_message = None
    post.published_at = _utcnow()
    db.commit()
    db.refresh(post)
    return post


def list_social_posts(
    db: Session, user_id: int, project_id: Optional[int] = None
) -> list[models.SocialPost]:
    query = db.query(models.SocialPost).filter(models.SocialPost.user_id == user_id)
    if project_id is not None:
        project_service.get_project_or_404(db, project_id, user_id=user_id)
        query = query.filter(models.SocialPost.project_id == project_id)
    return query.order_by(models.SocialPost.created_at.desc()).all()
