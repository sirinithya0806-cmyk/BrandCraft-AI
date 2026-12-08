from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import Depends, FastAPI, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import check_db_connection, get_db, init_db
from app.routes import (
    ai_suite_routes,
    brand_routes,
    chatbot_routes,
    content_routes,
    dashboard_routes,
    export_routes,
    platform_routes,
    project_routes,
    rag_routes,
    social_routes,
    visual_routes,
)
from app.services import groq_service

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize required folders and SQLite tables when FastAPI starts."""
    for folder in (settings.upload_dir, settings.generated_assets_dir, settings.chroma_db_dir):
        Path(folder).mkdir(parents=True, exist_ok=True)
    init_db()
    yield


app = FastAPI(
    title=settings.app_title,
    version=settings.app_version,
    description="Generative AI-Powered Branding Automation System Backend",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

allowed_origins = list(
    {
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        settings.frontend_url.rstrip("/"),
    }
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

Path(settings.generated_assets_dir).mkdir(parents=True, exist_ok=True)
app.mount(
    "/generated_assets",
    StaticFiles(directory=settings.generated_assets_dir),
    name="generated_assets",
)
Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
app.mount(
    "/uploads",
    StaticFiles(directory=settings.upload_dir),
    name="uploads",
)

app.include_router(dashboard_routes.router)
app.include_router(platform_routes.router)
app.include_router(project_routes.router)
app.include_router(brand_routes.router)
app.include_router(content_routes.router)
app.include_router(visual_routes.router)
app.include_router(chatbot_routes.router)
app.include_router(rag_routes.router)
app.include_router(export_routes.router)
app.include_router(ai_suite_routes.router)
app.include_router(social_routes.router)


@app.get("/", tags=["Root"])
def read_root():
    """Root API status endpoint."""
    return {
        "application": settings.app_title,
        "version": settings.app_version,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health", tags=["Health"])
def health_check():
    """Health check endpoint verifying API and SQLite database connectivity."""
    try:
        db_ok = check_db_connection()
    except Exception as exc:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy", "database": "disconnected", "error": str(exc)},
        )

    groq_key = (
        os.environ["GROQ_API_KEY"].strip()
        if "GROQ_API_KEY" in os.environ
        else settings.groq_api_key.strip()
    )
    img_provider = (
        os.environ["IMAGE_PROVIDER"].strip()
        if "IMAGE_PROVIDER" in os.environ
        else settings.image_provider.strip()
    )
    img_key = (
        os.environ["IMAGE_API_KEY"].strip()
        if "IMAGE_API_KEY" in os.environ and os.environ["IMAGE_API_KEY"].strip()
        else (
            os.environ["STABILITY_API_KEY"].strip()
            if "STABILITY_API_KEY" in os.environ
            else (settings.image_api_key.strip() or settings.stability_api_key.strip())
        )
    )

    return {
        "status": "healthy",
        "database": "connected" if db_ok else "unknown",
        "groq_configured": bool(groq_key),
        "groq_model": (
            os.environ.get("GROQ_MODEL") or settings.groq_model or "qwen/qwen3.8-27b"
        ).strip(),
        "image_provider_configured": bool(img_provider and img_key),
    }


@app.get("/api/groq/test", tags=["Health"])
def groq_connectivity_test():
    """Verify Groq Cloud API connectivity without exposing secrets."""
    return groq_service.test_groq_connection()


@app.get("/api/db-test", tags=["Health"])
def database_test(db: Session = Depends(get_db)):
    """Verify SQLite connection, foreign key pragma enforcement, and initialized tables."""
    fk_enabled = db.execute(text("PRAGMA foreign_keys")).scalar()
    rows = db.execute(
        text("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
    ).fetchall()
    tables = [row[0] for row in rows if not row[0].startswith("sqlite_")]
    return {
        "status": "ok",
        "foreign_keys_enabled": bool(fk_enabled),
        "table_count": len(tables),
        "tables": tables,
    }
