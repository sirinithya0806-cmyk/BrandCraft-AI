from functools import lru_cache
from pathlib import Path
from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent
ENV_FILE = BASE_DIR / ".env"

# Load backend/.env explicitly without overriding test/shell environment variables.
load_dotenv(dotenv_path=ENV_FILE, override=False)


class Settings(BaseSettings):
    """Application settings loaded from backend/.env and environment variables."""

    app_title: str = "BrandCraft API"
    app_version: str = "1.0.0"

    groq_api_key: str = ""
    groq_model: str = "qwen/qwen3.8-27b"

    image_provider: str = ""
    image_api_key: str = ""
    stability_api_key: str = ""
    image_model: str = ""

    database_url: str = f"sqlite:///{(BASE_DIR / 'brandcraft.db').as_posix()}"
    frontend_url: str = "http://localhost:5173"

    jwt_secret_key: str = ""
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60

    google_cse_api_key: str = ""
    google_cse_cx: str = ""
    serper_api_key: str = ""

    meta_app_id: str = ""
    meta_app_secret: str = ""
    meta_redirect_uri: str = "http://127.0.0.1:8000/api/social/oauth/callback"

    reputation_min_reviews: int = 3
    reputation_approval_threshold: float = 60.0

    upload_dir: str = str(BASE_DIR / "uploads")
    generated_assets_dir: str = str(BASE_DIR / "generated_assets")
    chroma_db_dir: str = str(BASE_DIR / "chroma_db")

    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"

    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
