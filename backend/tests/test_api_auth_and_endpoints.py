import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, enable_sqlite_foreign_keys, get_db
from app.main import app


@pytest.fixture()
def auth_client(tmp_path, monkeypatch):
    """Provide a TestClient backed by an isolated temporary SQLite database and test JWT key."""
    monkeypatch.setenv("JWT_SECRET_KEY", "test-only-ephemeral-secret-key-for-pytest-32bytes")
    db_file = tmp_path / "test_api_endpoints.db"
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
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()


def _register_and_login(client: TestClient, name: str, email: str, password: str) -> tuple[dict, dict]:
    reg = client.post(
        "/api/users/register",
        json={
            "name": name,
            "email": email,
            "password": password,
            "business_role": "Founder",
            "preferred_language": "en",
        },
    )
    assert reg.status_code == 201, reg.text
    user_data = reg.json()
    assert "password_hash" not in user_data
    assert "password" not in user_data

    login = client.post("/api/users/login", json={"email": email, "password": password})
    assert login.status_code == 200, login.text
    login_data = login.json()
    assert login_data["authenticated"] is True
    assert login_data["token_type"] == "bearer"
    assert "password_hash" not in login_data["user"]

    headers = {"Authorization": f"Bearer {login_data['access_token']}"}
    return user_data, headers


def test_all_16_endpoints_validation_auth_and_ownership(auth_client: TestClient):
    client = auth_client

    # 1. Unauthorized access blocked (401)
    assert client.get("/api/users/me").status_code == 401
    assert client.get("/api/brands/").status_code == 401
    assert client.get("/api/users/me", headers={"Authorization": "Bearer invalid.jwt.token"}).status_code == 401

    # 2. Invalid registration & bad login
    bad_reg = client.post(
        "/api/users/register",
        json={"name": "A", "email": "not-an-email", "password": "123"},
    )
    assert bad_reg.status_code == 422

    user_a, headers_a = _register_and_login(client, "Aarav", "aarav@example.com", "StrongPass1!")
    user_b, headers_b = _register_and_login(client, "Diya", "diya@example.com", "StrongPass2!")

    # Duplicate email conflict (409)
    dup_reg = client.post(
        "/api/users/register",
        json={"name": "Aarav 2", "email": "aarav@example.com", "password": "StrongPass1!"},
    )
    assert dup_reg.status_code == 409

    # Wrong password (401)
    bad_login = client.post(
        "/api/users/login",
        json={"email": "aarav@example.com", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # GET /api/users/me
    me_res = client.get("/api/users/me", headers=headers_a)
    assert me_res.status_code == 200
    assert me_res.json()["user_id"] == user_a["user_id"]
    assert "password_hash" not in me_res.json()

    # 3. Brand CRUD
    bad_brand = client.post(
        "/api/brands/",
        headers=headers_a,
        json={"brand_name": "X"},
    )
    assert bad_brand.status_code == 422

    # Spoofed user_id forbidden (403)
    spoof_brand = client.post(
        "/api/brands/",
        headers=headers_a,
        json={
            "user_id": user_b["user_id"],
            "brand_name": "Spoof Brand",
            "business_type": "D2C",
            "industry": "Fashion",
            "target_audience": "Adults",
            "business_description": "A luxury apparel brand with heritage styling.",
        },
    )
    assert spoof_brand.status_code == 403

    create_brand_res = client.post(
        "/api/brands/",
        headers=headers_a,
        json={
            "brand_name": "Velvet Aurelia",
            "business_type": "D2C Skincare",
            "industry": "Luxury Skincare",
            "target_audience": "Eco-luxury buyers aged 25-45",
            "business_description": "Botanical luxury skincare crafted with clean formulas.",
            "products": ["Night Elixir", "Gold Serum"],
        },
    )
    assert create_brand_res.status_code == 201, create_brand_res.text
    brand_id = create_brand_res.json()["brand_id"]

    # List brands scoped to user
    assert len(client.get("/api/brands/", headers=headers_a).json()) == 1
    assert len(client.get("/api/brands/", headers=headers_b).json()) == 0

    # Cross-user access blocked (403)
    assert client.get(f"/api/brands/{brand_id}", headers=headers_b).status_code == 403
    assert client.put(f"/api/brands/{brand_id}", headers=headers_b, json={"brand_name": "Hacked"}).status_code == 403
    assert client.delete(f"/api/brands/{brand_id}", headers=headers_b).status_code == 403

    # Owner can view and update
    assert client.get(f"/api/brands/{brand_id}", headers=headers_a).status_code == 200
    upd_res = client.put(
        f"/api/brands/{brand_id}",
        headers=headers_a,
        json={"industry": "Organic Luxury Skincare"},
    )
    assert upd_res.status_code == 200
    assert upd_res.json()["industry"] == "Organic Luxury Skincare"

    # 4. Brand Identity endpoints
    assert (
        client.post(
            f"/api/brands/{brand_id}/identity",
            headers=headers_b,
            json={"mission": "Unauthorized mission", "vision": "Unauthorized vision"},
        ).status_code
        == 403
    )

    id_res = client.post(
        f"/api/brands/{brand_id}/identity",
        headers=headers_a,
        json={
            "language": "en",
            "brand_name_suggestions": ["Velvet Aurelia", "Aurelia Botanica"],
            "tagline": "Timeless Botanical Luxury",
            "slogan": "Crafted in Gold",
            "mission": "Deliver pure botanical skincare.",
            "vision": "Inspire conscious luxury globally.",
            "brand_story": "Founded in an artisanal studio.",
        },
    )
    assert id_res.status_code == 201, id_res.text

    get_id_res = client.get(f"/api/brands/{brand_id}/identity", headers=headers_a)
    assert get_id_res.status_code == 200
    assert len(get_id_res.json()) == 1
    assert get_id_res.json()[0]["tagline"] == "Timeless Botanical Luxury"

    # 5. Logo Management endpoints
    logo1 = client.post(
        f"/api/brands/{brand_id}/logos",
        headers=headers_a,
        json={
            "concept_name": "Imperial Crest",
            "version": 1,
            "design_prompt": "Gold crown emblem on deep burgundy background",
            "selected": False,
        },
    )
    assert logo1.status_code == 201, logo1.text
    logo1_id = logo1.json()["logo_id"]

    logo2 = client.post(
        f"/api/brands/{brand_id}/logos",
        headers=headers_a,
        json={
            "concept_name": "Botanical Monogram",
            "version": 2,
            "design_prompt": "Minimalist VA monogram in gold",
            "selected": True,
        },
    )
    assert logo2.status_code == 201
    logo2_id = logo2.json()["logo_id"]

    list_logos = client.get(f"/api/brands/{brand_id}/logos", headers=headers_a)
    assert list_logos.status_code == 200
    assert len(list_logos.json()) == 2

    # Cross-user logo update/delete blocked (403)
    assert client.put(f"/api/logos/{logo1_id}", headers=headers_b, json={"selected": True}).status_code == 403
    assert client.delete(f"/api/logos/{logo1_id}", headers=headers_b).status_code == 403

    # Owner updates & selects logo1
    upd_logo = client.put(
        f"/api/logos/{logo1_id}",
        headers=headers_a,
        json={"concept_name": "Imperial Crest Gold", "selected": True},
    )
    assert upd_logo.status_code == 200
    assert upd_logo.json()["selected"] is True
    assert upd_logo.json()["concept_name"] == "Imperial Crest Gold"

    # Delete logo2
    assert client.delete(f"/api/logos/{logo2_id}", headers=headers_a).status_code == 204
    assert len(client.get(f"/api/brands/{brand_id}/logos", headers=headers_a).json()) == 1

    # 6. Campaign Management endpoints
    assert (
        client.post(
            f"/api/brands/{brand_id}/campaigns",
            headers=headers_b,
            json={
                "campaign_name": "Hack",
                "campaign_topic": "Test",
                "campaign_type": "Social",
            },
        ).status_code
        == 403
    )

    camp_res = client.post(
        f"/api/brands/{brand_id}/campaigns",
        headers=headers_a,
        json={
            "campaign_name": "Autumn Radiance",
            "campaign_topic": "Botanical Night Serum Launch",
            "campaign_type": "Instagram & Digital",
        },
    )
    assert camp_res.status_code == 201, camp_res.text

    list_camp = client.get(f"/api/brands/{brand_id}/campaigns", headers=headers_a)
    assert list_camp.status_code == 200
    assert len(list_camp.json()) == 1
    assert list_camp.json()[0]["campaign_name"] == "Autumn Radiance"

    # 7. Delete Brand and confirm 404 afterward
    assert client.delete(f"/api/brands/{brand_id}", headers=headers_a).status_code == 204
    assert client.get(f"/api/brands/{brand_id}", headers=headers_a).status_code == 404


def test_password_reset_and_project_ownership(auth_client: TestClient):
    client = auth_client
    _, headers_a = _register_and_login(client, "Meera", "meera@example.com", "InitialPass1!")
    _, headers_b = _register_and_login(client, "Rohan", "rohan@example.com", "OtherPass2!")

    # Unknown email returns 404 without creating a token
    unknown_res = client.post("/api/users/forgot-password", json={"email": "nobody@example.com"})
    assert unknown_res.status_code == 404

    # Registered user gets reset token and can reset password
    forgot_res = client.post("/api/users/forgot-password", json={"email": "meera@example.com"})
    assert forgot_res.status_code == 200
    token = forgot_res.json().get("reset_token")
    assert token

    bad_reset = client.post(
        "/api/users/reset-password",
        json={"email": "meera@example.com", "reset_token": "invalid-token-123", "new_password": "UpdatedPass2!"},
    )
    assert bad_reset.status_code == 400

    ok_reset = client.post(
        "/api/users/reset-password",
        json={"email": "meera@example.com", "reset_token": token, "new_password": "UpdatedPass2!"},
    )
    assert ok_reset.status_code == 200

    # Token cannot be reused
    reuse_reset = client.post(
        "/api/users/reset-password",
        json={"email": "meera@example.com", "reset_token": token, "new_password": "AnotherPass3!"},
    )
    assert reuse_reset.status_code == 400

    # Old password fails, new password works
    assert client.post("/api/users/login", json={"email": "meera@example.com", "password": "InitialPass1!"}).status_code == 401
    relogin = client.post("/api/users/login", json={"email": "meera@example.com", "password": "UpdatedPass2!"})
    assert relogin.status_code == 200
    headers_a = {"Authorization": f"Bearer {relogin.json()['access_token']}"}

    # Project creation & strict cross-user 403 ownership isolation
    proj = client.post(
        "/api/projects",
        headers=headers_a,
        json={
            "project_name": "Atelier Silk",
            "business_name": "Atelier Silk",
            "industry": "Fashion",
            "business_description": "Handwoven luxury silk atelier",
            "target_audience": "Luxury fashion buyers",
            "brand_style": "Minimal Luxury",
        },
    )
    assert proj.status_code == 201, proj.text
    project_id = proj.json()["id"]

    assert client.get(f"/api/projects/{project_id}", headers=headers_b).status_code == 403
    assert client.put(f"/api/projects/{project_id}", headers=headers_b, json={"brand_name": "Hijacked"}).status_code == 403
    assert client.delete(f"/api/projects/{project_id}", headers=headers_b).status_code == 403

    # List projects is scoped per user
    assert any(p["id"] == project_id for p in client.get("/api/projects", headers=headers_a).json())
    assert all(p["id"] != project_id for p in client.get("/api/projects", headers=headers_b).json())


def test_brand_identity_save_edit_reopen_delete_and_dashboard_stats(auth_client: TestClient):
    client = auth_client
    _, headers_a = _register_and_login(client, "Ananya", "ananya@example.com", "BrandPass1!")
    _, headers_b = _register_and_login(client, "Vikram", "vikram@example.com", "BrandPass2!")

    save_payload = {
        "project_name": "Crochet Boutique",
        "business_name": "Crochet for Cuties",
        "business_description": "Handmade luxury crochet plushies and pastel knit accessories.",
        "industry": "Handmade & Artisanal",
        "target_audience": "Gift buyers and cozy decor enthusiasts",
        "brand_style": "Luxury",
        "language": "en",
        "brand_names": ["Crochet for Cuties", "Atelier Stitch"],
        "slogans": ["Stitched with Softness"],
        "taglines": ["Cozy Heirloom Crochet"],
        "mission": "Craft timeless handmade crochet keepsakes with ethically sourced yarn.",
        "vision": "Bring warmth and artisanal charm into modern homes.",
        "brand_story": "Founded in a family craft studio.",
        "brand_personality": "Warm, whimsical, artisanal",
        "brand_positioning": "Premium boutique handmade crochet gifts",
        "brand_voice": "Gentle and joyful",
        "tone": "Warm artisanal luxury",
        "guidelines_notes": "Always pair pastel photography with cream borders.",
        "colors": [
            {"color_name": "Rosewood", "hex_code": "#731430", "color_type": "primary"},
            {"color_name": "Champagne", "hex_code": "#D4AF37", "color_type": "secondary"},
        ],
        "fonts": [
            {"font_name": "Bodoni MT", "font_type": "serif", "usage_type": "heading"},
        ],
    }

    save_res = client.post("/api/brand/save", headers=headers_a, json=save_payload)
    assert save_res.status_code == 201, save_res.text
    dossier = save_res.json()
    project_id = dossier["project"]["id"]
    identity_id = dossier["identities"][0]["identity_id"]
    assert len(dossier["colors"]) == 2
    assert len(dossier["fonts"]) == 1
    assert dossier["guidelines"][0]["brand_voice"] == "Gentle and joyful"

    # Cross-user reopen/edit/delete blocked (403)
    assert client.get(f"/api/brand/history/{project_id}", headers=headers_b).status_code == 403
    assert client.put(f"/api/brand/{identity_id}", headers=headers_b, json=save_payload).status_code == 403
    assert client.delete(f"/api/brand/{identity_id}", headers=headers_b).status_code == 403

    # Reopen saved dossier and edit
    reopened = client.get(f"/api/brand/history/{project_id}", headers=headers_a)
    assert reopened.status_code == 200
    assert reopened.json()["identities"][0]["mission"] == save_payload["mission"]

    updated_payload = dict(save_payload)
    updated_payload["project_id"] = project_id
    updated_payload["mission"] = "Handcraft heirloom crochet creations with joy and precision."
    upd_res = client.put(f"/api/brand/{identity_id}", headers=headers_a, json=updated_payload)
    assert upd_res.status_code == 200, upd_res.text
    assert upd_res.json()["identities"][0]["mission"] == updated_payload["mission"]

    # Dashboard stats reflects real saved brand & project counts
    dash_res = client.get("/api/dashboard/stats", headers=headers_a)
    assert dash_res.status_code == 200
    stats = dash_res.json()
    assert stats["total_projects"] >= 1
    assert stats["total_brands"] >= 1
    assert stats["total_brand_identities"] >= 1
    assert len(stats["recent_activities"]) >= 1

    # Delete saved identity and confirm removal
    assert client.delete(f"/api/brand/{identity_id}", headers=headers_a).status_code == 204
    after_del = client.get(f"/api/brand/history/{project_id}", headers=headers_a).json()
    assert len(after_del["identities"]) == 0
