from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.config import get_settings
from app.database import Base, enable_sqlite_foreign_keys, get_db
from app.main import app
from app.services import groq_service, image_service


@pytest.fixture(autouse=True)
def isolate_test_env(tmp_path, monkeypatch):
    """Use an isolated temporary SQLite database so brandcraft.db is never touched."""
    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("IMAGE_PROVIDER", "")
    monkeypatch.setenv("IMAGE_API_KEY", "")
    monkeypatch.setenv("STABILITY_API_KEY", "")

    settings = get_settings()
    monkeypatch.setattr(settings, "groq_api_key", "")
    monkeypatch.setattr(settings, "image_provider", "")
    monkeypatch.setattr(settings, "image_api_key", "")
    monkeypatch.setattr(settings, "stability_api_key", "")
    monkeypatch.setattr(settings, "upload_dir", str(tmp_path / "uploads"))

    db_file = tmp_path / "test_visual.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    enable_sqlite_foreign_keys(test_engine)
    Base.metadata.create_all(bind=test_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        yield
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def _auth_headers(client: TestClient) -> dict:
    client.post(
        "/api/users/register",
        json={"name": "VisualTester", "email": "visual@brandcraft.ai", "password": "Password123!"},
    )
    login = client.post("/api/users/login", json={"email": "visual@brandcraft.ai", "password": "Password123!"})
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def _create_project(client: TestClient, headers: dict) -> int:
    res = client.post(
        "/api/projects/",
        headers=headers,
        json={
            "project_name": "Visual Suite Test",
            "business_name": "Aurelia Atelier",
            "business_description": "Artisanal luxury skincare crafted in burgundy and gold.",
            "industry": "Luxury Skincare",
            "target_audience": "Luxury buyers",
            "brand_style": "Luxury",
        },
    )
    assert res.status_code == 201
    return res.json()["id"]


def test_visual_endpoints_require_project_or_brand_name():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        res = client.post(
            "/api/visual/logo",
            headers=headers,
            json={"prompt": "Minimalist crown crest"},
        )
        assert res.status_code == 422


def test_visual_endpoints_handle_missing_credentials():
    with TestClient(app) as client:
        headers = _auth_headers(client)
        pid = _create_project(client, headers)
        res = client.post(
            "/api/visual/logo",
            headers=headers,
            json={
                "project_id": pid,
                "prompt": "Minimalist crown crest",
                "brand_style": "Luxury",
                "color_preferences": "Burgundy, Gold, and Black",
            },
        )
        assert res.status_code == 503


def test_dimension_validation_for_sdxl():
    assert image_service.resolve_dimensions("square") == (1024, 1024)
    assert image_service.resolve_dimensions("portrait") == (896, 1152)
    assert image_service.resolve_dimensions("landscape") == (1344, 768)

    with pytest.raises(Exception) as exc:
        image_service.resolve_dimensions("custom", width=555, height=555)
    assert exc.value.status_code == 400


def test_visual_endpoints_qwen_stability_pipeline_and_history(tmp_path, monkeypatch):
    monkeypatch.setattr(
        groq_service,
        "generate_visual_prompt_with_qwen",
        lambda **_kwargs: {
            "image_prompt": "Luxury burgundy and gold crest emblem, studio lighting",
            "negative_prompt": "blurry, watermark",
            "design_notes": "Reflects heritage luxury brand identity.",
        },
    )

    def fake_stability(
        asset_type: str,
        prompt: str,
        brand_style: str,
        color_preferences: str,
        negative_prompt: str = "",
        aspect_ratio: str = "square",
        width=None,
        height=None,
        already_engineered: bool = False,
    ):
        w, h = image_service.resolve_dimensions(aspect_ratio, width, height)
        out_dir = tmp_path / "uploads" / "visuals"
        out_dir.mkdir(parents=True, exist_ok=True)
        fname = f"test_{asset_type.lower().replace(' ', '_')}.png"
        fpath = out_dir / fname
        fpath.write_bytes(b"\x89PNG\r\n\x1a\nFAKEPNGDATA")
        return {
            "file_path": str(fpath),
            "image_url": f"/uploads/visuals/{fname}",
            "prompt": prompt,
            "provider": "stability",
            "model": "stable-diffusion-xl-1024-v1-0",
            "width": w,
            "height": h,
        }

    monkeypatch.setattr(image_service, "generate_visual_asset", fake_stability)

    with TestClient(app) as client:
        headers = _auth_headers(client)
        pid = _create_project(client, headers)

        for endpoint, extra in [
            ("/api/visual/logo", {}),
            ("/api/visual/poster", {"product_name": "Night Serum", "promo_text": "Winter Gold"}),
            ("/api/visual/social-post", {"platform": "Instagram", "aspect_ratio": "portrait"}),
            ("/api/visual/banner", {"aspect_ratio": "landscape"}),
            ("/api/visual/packaging", {"product_name": "Elixir", "packaging_type": "Rigid Box"}),
            ("/api/visual/regenerate", {"asset_type": "Brand logo", "aspect_ratio": "square"}),
        ]:
            r = client.post(
                endpoint,
                headers=headers,
                json={
                    "project_id": pid,
                    "prompt": "Luxury botanical emblem in burgundy and gold",
                    "brand_style": "Luxury",
                    "color_preferences": "Burgundy, Gold, and Black",
                    **extra,
                },
            )
            assert r.status_code == 201, r.text
            body = r.json()
            assert body["image_url"].startswith("/uploads/visuals/")
            assert Path(body["file_path"]).is_file()

        hist = client.get(f"/api/visual/history/{pid}", headers=headers)
        assert hist.status_code == 200
        assert len(hist.json()) == 6
