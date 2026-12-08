import hashlib
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import get_settings
from app.database import Base, engine
from app.main import app


@pytest.fixture(autouse=True)
def reset_env_and_db(tmp_path, monkeypatch):
    """Use an isolated temporary SQLite database, uploads, assets, and ChromaDB per test."""
    db_file = tmp_path / "test_brandcraft.db"
    uploads_dir = tmp_path / "uploads"
    assets_dir = tmp_path / "generated_assets"
    chroma_dir = tmp_path / "chroma_db"

    monkeypatch.setenv("GROQ_API_KEY", "")
    monkeypatch.setenv("IMAGE_PROVIDER", "")
    monkeypatch.setenv("IMAGE_API_KEY", "")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")

    settings = get_settings()
    monkeypatch.setattr(settings, "groq_api_key", "")
    monkeypatch.setattr(settings, "image_provider", "")
    monkeypatch.setattr(settings, "image_api_key", "")
    monkeypatch.setattr(settings, "upload_dir", str(uploads_dir))
    monkeypatch.setattr(settings, "generated_assets_dir", str(assets_dir))
    monkeypatch.setattr(settings, "chroma_db_dir", str(chroma_dir))

    # Clear cached Chroma client between tests
    from app.rag import vector_store

    vector_store.get_chroma_collection.cache_clear()

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield
    vector_store.get_chroma_collection.cache_clear()


def _create_sample_project(client: TestClient, headers: dict, name: str = "Velvet Aurelia") -> dict:
    response = client.post(
        "/api/projects/",
        headers=headers,
        json={
            "project_name": f"{name} Launch",
            "business_name": name,
            "business_description": "Artisanal luxury skincare crafted with botanical extracts.",
            "industry": "Luxury Skincare",
            "target_audience": "Design-conscious skincare enthusiasts aged 25-45",
            "brand_style": "Luxury",
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


def _get_auth_headers(client: TestClient, email: str = "tester@brandcraft.ai") -> dict:
    client.post(
        "/api/users/register",
        json={"name": "Tester", "email": email, "password": "Password123!"},
    )
    login = client.post("/api/users/login", json={"email": email, "password": "Password123!"})
    assert login.status_code == 200, login.text
    return {"Authorization": f"Bearer {login.json()['access_token']}"}


def test_root_and_health_endpoints():
    with TestClient(app) as client:
        root_res = client.get("/")
        assert root_res.status_code == 200
        assert root_res.json()["application"] == "BrandCraft API"
        assert root_res.json()["status"] == "running"

        health_res = client.get("/health")
        assert health_res.status_code == 200
        data = health_res.json()
        assert data["status"] == "healthy"
        assert data["database"] == "connected"
        assert data["groq_configured"] is False
        assert data["image_provider_configured"] is False


def test_project_crud_flow():
    with TestClient(app) as client:
        headers = _get_auth_headers(client)
        created = _create_sample_project(client, headers, "Aurelia Atelier")
        project_id = created["id"]

        list_res = client.get("/api/projects/", headers=headers)
        assert list_res.status_code == 200
        assert len(list_res.json()) == 1

        detail_res = client.get(f"/api/projects/{project_id}", headers=headers)
        assert detail_res.status_code == 200
        assert detail_res.json()["business_name"] == "Aurelia Atelier"

        update_res = client.put(
            f"/api/projects/{project_id}",
            headers=headers,
            json={"brand_style": "Minimalistic"},
        )
        assert update_res.status_code == 200
        assert update_res.json()["brand_style"] == "Minimalistic"

        delete_res = client.delete(f"/api/projects/{project_id}", headers=headers)
        assert delete_res.status_code == 204

        missing_res = client.get(f"/api/projects/{project_id}", headers=headers)
        assert missing_res.status_code == 404


def test_brand_generation_validation_and_missing_groq():
    with TestClient(app) as client:
        headers = _get_auth_headers(client)
        # Invalid short input should trigger FastAPI validation (422)
        invalid_res = client.post(
            "/api/brand/generate",
            headers=headers,
            json={
                "business_name": "A",
                "business_description": "short",
                "industry": "X",
                "target_audience": "Y",
                "brand_style": "Z",
            },
        )
        assert invalid_res.status_code == 422

        # Valid input without GROQ_API_KEY should fail cleanly with 503
        missing_key_res = client.post(
            "/api/brand/generate",
            headers=headers,
            json={
                "business_name": "Velvet Aurelia",
                "business_description": "Luxury botanical skincare brand focused on clean formulas.",
                "industry": "Skincare",
                "target_audience": "Eco-luxury shoppers",
                "brand_style": "Luxury",
            },
        )
        assert missing_key_res.status_code == 503
        assert "GROQ_API_KEY" in missing_key_res.json()["detail"]


def test_content_generation_handles_missing_groq_credentials():
    with TestClient(app) as client:
        headers = _get_auth_headers(client)
        res = client.post(
            "/api/content/generate",
            headers=headers,
            json={
                "content_type": "Instagram captions",
                "product_or_business_description": "Botanical night serum in frosted burgundy glass.",
                "target_audience": "Luxury skincare buyers",
                "tone": "Luxury",
                "keywords": ["skincare", "botanical"],
                "language": "English",
            },
        )
        assert res.status_code == 503
        assert "GROQ_API_KEY" in res.json()["detail"]


def test_visual_generation_handles_missing_provider_credentials():
    with TestClient(app) as client:
        headers = _get_auth_headers(client)
        res = client.post(
            "/api/visual/generate",
            headers=headers,
            json={
                "asset_type": "Brand logo",
                "prompt": "Minimalist monogram emblem with a golden crown",
                "brand_style": "Luxury",
                "color_preferences": "Burgundy, Gold, and Black",
            },
        )
        assert res.status_code == 503
        assert "IMAGE_PROVIDER" in res.json()["detail"]


def test_rag_document_upload_validates_file_type():
    with TestClient(app) as client:
        headers = _get_auth_headers(client)
        project = _create_sample_project(client, headers)
        res = client.post(
            "/api/rag/upload",
            headers=headers,
            data={"project_id": str(project["id"])},
            files={"file": ("malware.exe", b"not-a-document", "application/octet-stream")},
        )
        assert res.status_code == 400
        assert "Unsupported file type" in res.json()["detail"]


def test_rag_retrieval_isolated_per_project(monkeypatch):
    """Verify ChromaDB retrieval returns chunks strictly for the requested project_id."""
    from app.rag import embedding_service, rag_pipeline

    def deterministic_embed(texts: list[str]) -> list[list[float]]:
        vectors: list[list[float]] = []
        for text in texts:
            digest = hashlib.sha256(text.encode("utf-8")).digest()
            vec = [b / 255.0 for b in digest[:16]]
            vectors.append(vec)
        return vectors

    monkeypatch.setattr(embedding_service, "embed_texts", deterministic_embed)

    with TestClient(app) as client:
        headers = _get_auth_headers(client)
        project_a = _create_sample_project(client, headers, "Brand Alpha")
        project_b = _create_sample_project(client, headers, "Brand Beta")

        upload_a = client.post(
            "/api/rag/upload",
            headers=headers,
            data={"project_id": str(project_a["id"])},
            files={
                "file": (
                    "alpha_guidelines.txt",
                    b"Brand Alpha primary color is Crimson Burgundy #731430 with Gold foil.",
                    "text/plain",
                )
            },
        )
        assert upload_a.status_code == 201, upload_a.text
        assert upload_a.json()["chunks_indexed"] >= 1

        upload_b = client.post(
            "/api/rag/upload",
            headers=headers,
            data={"project_id": str(project_b["id"])},
            files={
                "file": (
                    "beta_guidelines.txt",
                    b"Brand Beta primary color is Ocean Cobalt #0047AB with Silver accents.",
                    "text/plain",
                )
            },
        )
        assert upload_b.status_code == 201, upload_b.text

        matches_a = rag_pipeline.retrieve_project_context(
            project_id=project_a["id"],
            query="What is Brand Alpha primary color?",
            top_k=4,
        )
        assert len(matches_a) == 1
        assert "Crimson Burgundy" in matches_a[0]["text"]
        assert matches_a[0]["filename"].endswith("alpha_guidelines.txt")

        docs_a = client.get(f"/api/rag/documents/{project_a['id']}", headers=headers)
        assert docs_a.status_code == 200
        assert len(docs_a.json()) == 1

        doc_id = docs_a.json()[0]["id"]
        del_res = client.delete(f"/api/rag/documents/{doc_id}", headers=headers)
        assert del_res.status_code == 204

        docs_a_after = client.get(f"/api/rag/documents/{project_a['id']}", headers=headers)
        assert docs_a_after.json() == []


def test_pdf_export_for_existing_project():
    with TestClient(app) as client:
        headers = _get_auth_headers(client)
        project = _create_sample_project(client, headers, "Sovereign Roast")
        pdf_res = client.get(f"/api/export/{project['id']}/pdf", headers=headers)
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert pdf_res.content.startswith(b"%PDF-")

        missing_pdf = client.get("/api/export/9999/pdf", headers=headers)
        assert missing_pdf.status_code == 404


def test_dashboard_stats_returns_real_counts():
    with TestClient(app) as client:
        headers = _get_auth_headers(client)
        empty_stats = client.get("/api/dashboard/stats", headers=headers)
        assert empty_stats.status_code == 200
        assert empty_stats.json()["total_projects"] == 0
        assert empty_stats.json()["recent_projects"] == []

        project = _create_sample_project(client, headers, "Maison Royale")
        stats_res = client.get("/api/dashboard/stats", headers=headers)
        assert stats_res.status_code == 200
        payload = stats_res.json()
        assert payload["total_projects"] == 1
        assert len(payload["recent_projects"]) == 1
        assert payload["recent_projects"][0]["id"] == project["id"]
