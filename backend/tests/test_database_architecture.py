import sqlite3

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker

from app import crud, models, schemas
from app.database import Base, enable_sqlite_foreign_keys, get_db
from app.main import app


EXPECTED_28_TABLES = {
    "users",
    "user_profiles",
    "brands",
    "brand_guidelines",
    "brand_colors",
    "brand_fonts",
    "brand_identities",
    "brand_assets",
    "logo_concepts",
    "logo_refinements",
    "moodboards",
    "moodboard_items",
    "competitors",
    "competitor_analyses",
    "competitor_analysis_items",
    "consistency_checks",
    "consistency_findings",
    "campaigns",
    "campaign_contents",
    "packaging_designs",
    "website_pages",
    "website_sections",
    "customer_reviews",
    "sentiment_analyses",
    "sentiment_results",
    "growth_recommendations",
    "brand_kits",
    "ai_generation_jobs",
}


@pytest.fixture()
def temp_db(tmp_path):
    """Create an isolated temporary SQLite database for schema and CRUD verification."""
    db_file = tmp_path / "test_brandcraft_28.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    enable_sqlite_foreign_keys(test_engine)
    Base.metadata.create_all(bind=test_engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)

    session = TestingSession()
    try:
        yield db_file, test_engine, session
    finally:
        session.close()
        test_engine.dispose()


def test_sqlite_file_created_and_all_28_tables_exist(temp_db):
    db_file, test_engine, session = temp_db

    # 1. Verify SQLite file exists
    assert db_file.is_file()

    # 2. Verify all 28 tables exist
    inspector = inspect(test_engine)
    actual_tables = set(inspector.get_table_names())
    missing = EXPECTED_28_TABLES - actual_tables
    assert not missing, f"Missing tables: {missing}"

    # 3. Verify SQLite foreign_keys pragma is ON
    fk_pragma = session.execute(text("PRAGMA foreign_keys")).scalar()
    assert fk_pragma == 1

    # Verify key primary & foreign keys via SQLAlchemy inspector
    brand_fks = inspector.get_foreign_keys("brands")
    assert any(fk["referred_table"] == "users" for fk in brand_fks)

    logo_fks = inspector.get_foreign_keys("logo_concepts")
    assert {fk["referred_table"] for fk in logo_fks} >= {"brands", "brand_assets"}

    refinement_fks = inspector.get_foreign_keys("logo_refinements")
    assert any(fk["referred_table"] == "logo_concepts" for fk in refinement_fks)


def test_user_brand_identity_logos_crud_and_cascade_delete(temp_db):
    _db_file, _test_engine, db = temp_db

    # 4. Create user (password must be hashed, never plain text)
    user = crud.create_user(
        db,
        schemas.UserRegister(
            name="Aarav Sharma",
            email="aarav@brandcraft.ai",
            password="SuperSecretPassword123!",
            business_role="Founder",
            preferred_language="te",
        ),
    )
    assert user.user_id is not None
    assert user.password_hash != "SuperSecretPassword123!"
    assert user.password_hash.startswith(("$2a$", "$2b$", "$2y$"))
    assert user.profile.preferred_language == "te"

    authenticated = crud.authenticate_user(
        db,
        schemas.UserLogin(email="aarav@brandcraft.ai", password="SuperSecretPassword123!"),
    )
    assert authenticated.user_id == user.user_id

    # 5. Create brand for that user
    brand = crud.create_brand(
        db,
        schemas.BrandCreate(
            user_id=user.user_id,
            brand_name="Velvet Aurelia",
            business_type="D2C Skincare",
            industry="Luxury Skincare",
            target_audience="Eco-luxury consumers aged 25-45",
            business_description="Botanical luxury skincare crafted with heritage formulations.",
            products=["Night Serum", "Silk Cream"],
        ),
    )
    assert brand.brand_id is not None
    assert brand.user_id == user.user_id

    # 6. Retrieve brands by user ID
    user_brands = crud.list_brands_by_user(db, user.user_id)
    assert len(user_brands) == 1
    assert user_brands[0].brand_name == "Velvet Aurelia"

    # 7. Save brand identity (testing multilingual support en / te / hi)
    identity_en = crud.create_brand_identity(
        db,
        schemas.BrandIdentityCreate(
            brand_id=brand.brand_id,
            language="en",
            brand_name_suggestions=["Velvet Aurelia", "Aurelia Botanica"],
            tagline="Timeless Botanical Luxury",
            slogan="Crafted in Gold, Rooted in Nature",
            mission="Deliver clean, timeless botanical skincare.",
            vision="Become the world's most trusted luxury botanical atelier.",
            brand_story="Born in an artisanal botanical studio.",
        ),
    )
    identity_te = crud.create_brand_identity(
        db,
        schemas.BrandIdentityCreate(
            brand_id=brand.brand_id,
            language="te",
            brand_name_suggestions=["అరేలియా బొటానికల్"],
            tagline="సహజ సౌందర్యం",
            slogan="ప్రకృతి స్పర్శ",
            mission="స్వచ్ఛమైన చర్మ సంరక్షణ అందించడం.",
            vision="ప్రపంచవ్యాప్త విశ్వసనీయ బ్రాండ్‌గా ఎదగడం.",
        ),
    )
    assert identity_en.identity_id != identity_te.identity_id
    assert len(crud.list_brand_identities_by_brand(db, brand.brand_id)) == 2

    # 8. Save multiple logo concepts, select one, and refine it
    asset = crud.create_brand_asset(
        db,
        schemas.BrandAssetCreate(
            brand_id=brand.brand_id,
            asset_type="Brand logo",
            file_url="/generated_assets/aurelia_logo_v1.png",
            file_format="png",
            prompt="Gold crown botanical crest on burgundy background",
        ),
    )
    logo1 = crud.create_logo_concept(
        db,
        schemas.LogoConceptCreate(
            brand_id=brand.brand_id,
            asset_id=asset.asset_id,
            concept_name="Royal Crest V1",
            version=1,
            design_prompt="Minimalist crown crest in gold",
            selected=False,
        ),
    )
    logo2 = crud.create_logo_concept(
        db,
        schemas.LogoConceptCreate(
            brand_id=brand.brand_id,
            asset_id=asset.asset_id,
            concept_name="Botanical Monogram V2",
            version=2,
            design_prompt="Burgundy and gold monogram VA",
            selected=True,
        ),
    )
    assert len(crud.list_logo_concepts_by_brand(db, brand.brand_id)) == 2

    # Switch selection to logo1 and add refinement
    crud.select_logo_concept(db, logo1.logo_id)
    db.refresh(logo1)
    db.refresh(logo2)
    assert logo1.selected is True
    assert logo2.selected is False

    refinement = crud.create_logo_refinement(
        db,
        schemas.LogoRefinementCreate(
            logo_id=logo1.logo_id,
            color_changes="Deeper burgundy #731430",
            font_changes="Switch heading to Bodoni MT Bold",
            symbol_changes="Sharpen botanical leaf outline",
        ),
    )
    assert refinement.refinement_id is not None

    # Create additional related records (campaign, kit, AI job, review) to verify full cascade
    campaign = crud.create_campaign(
        db,
        schemas.CampaignCreate(
            brand_id=brand.brand_id,
            campaign_name="Winter Launch",
            campaign_topic="Holiday Skincare",
            campaign_type="Social Media",
        ),
    )
    crud.create_campaign_content(
        db,
        schemas.CampaignContentCreate(
            campaign_id=campaign.campaign_id,
            content_type="Instagram captions",
            language="hi",
            content_text="शुद्ध वनस्पति सौंदर्य का अनुभव करें।",
            asset_id=asset.asset_id,
            hashtags=["#VelvetAurelia", "#LuxurySkincare"],
        ),
    )
    crud.create_brand_kit(
        db,
        schemas.BrandKitCreate(
            brand_id=brand.brand_id,
            kit_name="Velvet Aurelia Kit",
            pdf_url="/api/export/1/pdf",
            status="completed",
        ),
    )
    job = crud.create_ai_job(
        db,
        schemas.AIGenerationJobCreate(
            user_id=user.user_id,
            brand_id=brand.brand_id,
            feature_type="brand_identity",
            input_data={"language": "en"},
            model_name="llama-3.3-70b-versatile",
        ),
    )
    crud.complete_ai_job(db, job.job_id, status_value="completed")

    # 9. Update & Delete records
    updated_brand = crud.update_brand(
        db,
        brand.brand_id,
        schemas.BrandUpdate(industry="Organic Luxury Skincare"),
    )
    assert updated_brand.industry == "Organic Luxury Skincare"

    updated_identity = crud.update_brand_identity(
        db,
        identity_en.identity_id,
        schemas.BrandIdentityUpdate(tagline="Pure Botanical Elegance"),
    )
    assert updated_identity.tagline == "Pure Botanical Elegance"

    # 10. Delete brand and verify ZERO orphan records remain across child tables
    crud.delete_brand(db, brand.brand_id)

    assert db.query(models.Brand).count() == 0
    assert db.query(models.BrandIdentity).count() == 0
    assert db.query(models.BrandAsset).count() == 0
    assert db.query(models.LogoConcept).count() == 0
    assert db.query(models.LogoRefinement).count() == 0
    assert db.query(models.Campaign).count() == 0
    assert db.query(models.CampaignContent).count() == 0
    assert db.query(models.BrandKit).count() == 0
    assert db.query(models.AIGenerationJob).count() == 0


def test_api_db_test_and_platform_endpoints(tmp_path):
    """Verify /api/db-test and normalized user/brand routes via FastAPI TestClient."""
    db_file = tmp_path / "api_db_test.db"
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
            db_res = client.get("/api/db-test")
            assert db_res.status_code == 200
            data = db_res.json()
            assert data["status"] == "ok"
            assert data["foreign_keys_enabled"] is True
            assert EXPECTED_28_TABLES.issubset(set(data["tables"]))

            reg = client.post(
                "/api/users/register",
                json={
                    "name": "Meera",
                    "email": "meera@brandcraft.ai",
                    "password": "Password123!",
                    "preferred_language": "hi",
                },
            )
            assert reg.status_code == 201
            assert "password_hash" not in reg.json()

            login = client.post(
                "/api/users/login",
                json={"email": "meera@brandcraft.ai", "password": "Password123!"},
            )
            assert login.status_code == 200
            token = login.json()["access_token"]
            headers = {"Authorization": f"Bearer {token}"}

            b_res = client.post(
                "/api/brands/",
                headers=headers,
                json={
                    "brand_name": "Kesar Atelier",
                    "business_type": "Fragrance",
                    "industry": "Perfumery",
                    "target_audience": "Luxury buyers",
                    "business_description": "Artisanal saffron and sandalwood perfumery.",
                    "products": ["Extrait de Parfum"],
                },
            )
            assert b_res.status_code == 201
            bid = b_res.json()["brand_id"]

            list_res = client.get("/api/brands/", headers=headers)
            assert list_res.status_code == 200
            assert len(list_res.json()) == 1

            del_res = client.delete(f"/api/brands/{bid}", headers=headers)
            assert del_res.status_code == 204
    finally:
        app.dependency_overrides.clear()
        test_engine.dispose()
