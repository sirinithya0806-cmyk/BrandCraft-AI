import os
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app import crud, models
from app.config import get_settings
from app.database import get_db

bearer_scheme = HTTPBearer(auto_error=False)


def _get_jwt_config() -> tuple[str, str, int]:
    """Read JWT signing secret, algorithm, and expiration minutes from environment/settings."""
    settings = get_settings()
    secret = (os.getenv("JWT_SECRET_KEY") or settings.jwt_secret_key or "").strip()
    algorithm = (os.getenv("JWT_ALGORITHM") or settings.jwt_algorithm or "HS256").strip()
    expire_raw = os.getenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES")
    expire_minutes = (
        int(expire_raw) if expire_raw else int(settings.jwt_access_token_expire_minutes or 60)
    )

    if not secret:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="JWT_SECRET_KEY is not configured in backend/.env.",
        )
    return secret, algorithm, expire_minutes


def create_access_token(user_id: int, email: str) -> str:
    """Create a signed JWT access token for an authenticated user."""
    secret, algorithm, expire_minutes = _get_jwt_config()
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "email": email,
        "iat": now,
        "exp": now + timedelta(minutes=expire_minutes),
    }
    return jwt.encode(payload, secret, algorithm=algorithm)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT access token."""
    secret, algorithm, _ = _get_jwt_config()
    try:
        return jwt.decode(token, secret, algorithms=[algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Access token has expired.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> models.User:
    """FastAPI dependency returning the authenticated User from a Bearer JWT."""
    if not credentials or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication credentials were not provided.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_access_token(credentials.credentials)
    subject = payload.get("sub")
    if not subject or not str(subject).isdigit():
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token subject.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = (
        db.query(models.User)
        .filter(models.User.user_id == int(subject))
        .first()
    )
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User associated with this token no longer exists.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user
