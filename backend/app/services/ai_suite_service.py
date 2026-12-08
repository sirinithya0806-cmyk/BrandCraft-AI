from datetime import datetime, timezone
from typing import Optional

from sqlalchemy.orm import Session, joinedload

from app import crud, models, schemas
from app.services import groq_service, image_service, project_service


LANGUAGE_NAMES = {"en": "English", "te": "Telugu", "hi": "Hindi"}


def ensure_studio_brand_for_project(
    db: Session, project_id: int, user_id: Optional[int] = None
) -> tuple[models.Project, models.Brand]:
    """Ensure a normalized Brand (and owning User) exists for a Project so all 28 tables stay synced."""
    project = project_service.get_project_or_404(db, project_id, user_id=user_id)

    owner_id = user_id or project.user_id
    if owner_id:
        user = crud.get_user_by_id(db, owner_id)
    else:
        studio_email = "studio@brandcraft.local"
        user = crud.get_user_by_email(db, studio_email)
        if not user:
            user = crud.create_user(
                db,
                schemas.UserRegister(
                    name="BrandCraft Studio",
                    email=studio_email,
                    password="StudioInternalUser#2026",
                    business_role="Studio Owner",
                    preferred_language="en",
                ),
            )

    brand = (
        db.query(models.Brand)
        .filter(
            models.Brand.user_id == user.user_id,
            models.Brand.brand_name == project.business_name,
        )
        .first()
    )
    if not brand:
        brand = models.Brand(
            user_id=user.user_id,
            brand_name=project.business_name,
            business_type=project.brand_style,
            industry=project.industry,
            target_audience=project.target_audience,
            business_description=project.business_description,
            products=[],
        )
        db.add(brand)
        db.commit()
        db.refresh(brand)

    return project, brand


def _log_ai_job_start(
    db: Session, user_id: int, brand_id: Optional[int], feature_type: str, input_data: dict
) -> models.AIGenerationJob:
    _, model = groq_service._get_groq_credentials()
    job = models.AIGenerationJob(
        user_id=user_id,
        brand_id=brand_id,
        feature_type=feature_type,
        input_data=input_data,
        status="running",
        model_name=model,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return job


def _finish_ai_job(
    db: Session, job: models.AIGenerationJob, status_value: str = "completed", error_message: Optional[str] = None
) -> None:
    job.status = status_value
    job.error_message = error_message
    job.completed_at = datetime.now(timezone.utc)
    db.commit()


# ============================================================================
# 4. AI LOGO REFINEMENT
# ============================================================================


def generate_logo_refinement(
    db: Session,
    project_id: int,
    concept_name: str,
    base_prompt: str,
    color_changes: str,
    font_changes: str,
    symbol_changes: str,
    brand_style: str,
    generate_image: bool = False,
) -> dict:
    project, brand = ensure_studio_brand_for_project(db, project_id)
    job = _log_ai_job_start(
        db,
        brand.user_id,
        brand.brand_id,
        "logo_refinement",
        {"concept_name": concept_name, "brand_style": brand_style},
    )
    try:
        data = groq_service.request_structured_json(
            system_prompt="You are a senior logo & brand identity designer. Return strictly valid JSON only.",
            user_prompt=f"""
Refine this logo concept for '{project.business_name}' ({project.industry}) and return ONLY valid JSON:
{{
  "refined_prompt": "string (detailed Stable Diffusion logo prompt applying all changes)",
  "design_rationale": "string (explanation of visual improvements)",
  "color_palette_hex": ["#hex1", "#hex2", "#hex3"],
  "typography_recommendation": "string"
}}

Concept Name: {concept_name}
Original Prompt: {base_prompt}
Brand Style: {brand_style}
Requested Color Changes: {color_changes or 'None'}
Requested Font Changes: {font_changes or 'None'}
Requested Symbol Changes: {symbol_changes or 'None'}
""".strip(),
            temperature=0.65,
        )

        refined_prompt = str(data.get("refined_prompt") or base_prompt)
        asset_id = None
        image_url = None
        if generate_image:
            img_res = image_service.generate_visual_asset(
                asset_type="Brand logo",
                prompt=refined_prompt,
                brand_style=brand_style,
                color_preferences=color_changes or "Burgundy, Gold, and Black",
            )
            asset = models.BrandAsset(
                brand_id=brand.brand_id,
                asset_type="Brand logo",
                file_url=img_res["image_url"],
                file_format="png",
                prompt=img_res["prompt"],
            )
            db.add(asset)
            db.flush()
            asset_id = asset.asset_id
            image_url = img_res["image_url"]

        existing_count = (
            db.query(models.LogoConcept)
            .filter(models.LogoConcept.brand_id == brand.brand_id)
            .count()
        )
        concept = models.LogoConcept(
            brand_id=brand.brand_id,
            asset_id=asset_id,
            concept_name=concept_name,
            version=existing_count + 1,
            design_prompt=refined_prompt,
            selected=True,
        )
        db.query(models.LogoConcept).filter(
            models.LogoConcept.brand_id == brand.brand_id
        ).update({"selected": False})
        db.add(concept)
        db.flush()

        refinement = models.LogoRefinement(
            logo_id=concept.logo_id,
            color_changes=color_changes,
            font_changes=font_changes,
            symbol_changes=symbol_changes,
        )
        db.add(refinement)
        db.commit()
        db.refresh(concept)
        db.refresh(refinement)
        _finish_ai_job(db, job, "completed")

        return {
            "logo_id": concept.logo_id,
            "refinement_id": refinement.refinement_id,
            "brand_id": brand.brand_id,
            "concept_name": concept.concept_name,
            "version": concept.version,
            "refined_prompt": refined_prompt,
            "design_rationale": str(data.get("design_rationale", "")),
            "color_palette_hex": list(data.get("color_palette_hex", [])),
            "typography_recommendation": str(data.get("typography_recommendation", "")),
            "image_url": image_url,
            "created_at": concept.created_at,
        }
    except Exception as exc:
        _finish_ai_job(db, job, "failed", str(exc))
        raise


# ============================================================================
# 5. AI MOODBOARD GENERATOR
# ============================================================================


def generate_moodboard(
    db: Session,
    project_id: int,
    theme_direction: str,
    brand_style: str,
    generate_image: bool = False,
) -> dict:
    project, brand = ensure_studio_brand_for_project(db, project_id)
    job = _log_ai_job_start(
        db, brand.user_id, brand.brand_id, "moodboard", {"theme_direction": theme_direction}
    )
    try:
        data = groq_service.request_structured_json(
            system_prompt="You are an art director designing luxury brand moodboards. Return strictly valid JSON only.",
            user_prompt=f"""
Create a curated brand moodboard for '{project.business_name}' ({project.industry}) and return ONLY valid JSON:
{{
  "title": "string",
  "description": "string",
  "color_palette": [{{"name": "string", "hex": "#XXXXXX", "role": "primary|secondary|accent"}}],
  "typography_pairing": {{"heading_font": "string", "body_font": "string", "accent_font": "string"}},
  "items": [
    {{"item_type": "texture|photography|typography|pattern", "visual_direction": "string", "image_prompt": "string"}}
  ]
}}

Description: {project.business_description}
Target Audience: {project.target_audience}
Brand Style: {brand_style}
Theme Direction: {theme_direction}
""".strip(),
            temperature=0.7,
        )

        moodboard = models.Moodboard(
            brand_id=brand.brand_id,
            title=str(data.get("title") or f"{project.business_name} Moodboard"),
            description=str(data.get("description") or theme_direction),
        )
        db.add(moodboard)
        db.flush()

        asset_image_url = None
        if generate_image and data.get("items"):
            first_prompt = str(data["items"][0].get("image_prompt") or theme_direction)
            img_res = image_service.generate_visual_asset(
                asset_type="Product promotional image",
                prompt=first_prompt,
                brand_style=brand_style,
                color_preferences=", ".join(
                    c.get("name", "") for c in data.get("color_palette", [])
                )
                or "Burgundy, Gold, and Black",
            )
            asset = models.BrandAsset(
                brand_id=brand.brand_id,
                asset_type="Moodboard Visual",
                file_url=img_res["image_url"],
                file_format="png",
                prompt=img_res["prompt"],
            )
            db.add(asset)
            db.flush()
            asset_image_url = img_res["image_url"]
            db.add(
                models.MoodboardItem(
                    moodboard_id=moodboard.moodboard_id,
                    asset_id=asset.asset_id,
                    item_type="generated_visual",
                    reference_url=asset_image_url,
                )
            )

        saved_items = []
        for item in data.get("items", []):
            mb_item = models.MoodboardItem(
                moodboard_id=moodboard.moodboard_id,
                item_type=str(item.get("item_type", "inspiration")),
                reference_url=str(item.get("visual_direction", "")),
            )
            db.add(mb_item)
            saved_items.append(
                {
                    "item_type": mb_item.item_type,
                    "visual_direction": str(item.get("visual_direction", "")),
                    "image_prompt": str(item.get("image_prompt", "")),
                }
            )

        db.commit()
        db.refresh(moodboard)
        _finish_ai_job(db, job, "completed")

        return {
            "moodboard_id": moodboard.moodboard_id,
            "brand_id": brand.brand_id,
            "title": moodboard.title,
            "description": moodboard.description,
            "color_palette": list(data.get("color_palette", [])),
            "typography_pairing": dict(data.get("typography_pairing", {})),
            "items": saved_items,
            "generated_image_url": asset_image_url,
            "created_at": moodboard.created_at,
        }
    except Exception as exc:
        _finish_ai_job(db, job, "failed", str(exc))
        raise


# ============================================================================
# 6. AI COMPETITOR ANALYSIS
# ============================================================================


def analyze_competitors(
    db: Session,
    project_id: int,
    competitors: list[dict],
) -> dict:
    project, brand = ensure_studio_brand_for_project(db, project_id)
    job = _log_ai_job_start(
        db, brand.user_id, brand.brand_id, "competitor_analysis", {"competitors": competitors}
    )
    try:
        comp_lines = "\n".join(
            f"- {c['competitor_name']} ({c.get('website_url') or 'no URL'})"
            for c in competitors
        )
        data = groq_service.request_structured_json(
            system_prompt="You are a competitive brand intelligence analyst. Return strictly valid JSON only.",
            user_prompt=f"""
Compare '{project.business_name}' ({project.industry}) against these competitors and return ONLY valid JSON:
{{
  "analysis_summary": "string",
  "positioning_comparison": "string",
  "marketing_comparison": "string",
  "items": [
    {{
      "competitor_name": "string",
      "strengths": ["string"],
      "weaknesses": ["string"],
      "branding_strategy": "string"
    }}
  ]
}}

Our Business Description: {project.business_description}
Target Audience: {project.target_audience}
Brand Style: {project.brand_style}
Competitors:
{comp_lines}
""".strip(),
            temperature=0.6,
        )

        analysis = models.CompetitorAnalysis(
            brand_id=brand.brand_id,
            analysis_summary=str(data.get("analysis_summary", "")),
            positioning_comparison=str(data.get("positioning_comparison", "")),
            marketing_comparison=str(data.get("marketing_comparison", "")),
        )
        db.add(analysis)
        db.flush()

        comp_records = {}
        for c in competitors:
            comp_obj = (
                db.query(models.Competitor)
                .filter(
                    models.Competitor.brand_id == brand.brand_id,
                    models.Competitor.competitor_name == c["competitor_name"],
                )
                .first()
            )
            if not comp_obj:
                comp_obj = models.Competitor(
                    brand_id=brand.brand_id,
                    competitor_name=c["competitor_name"],
                    website_url=c.get("website_url"),
                )
                db.add(comp_obj)
                db.flush()
            comp_records[c["competitor_name"].lower()] = comp_obj

        saved_items = []
        for item in data.get("items", []):
            cname = str(item.get("competitor_name", "Competitor"))
            comp_obj = comp_records.get(cname.lower())
            if not comp_obj:
                comp_obj = models.Competitor(
                    brand_id=brand.brand_id,
                    competitor_name=cname,
                )
                db.add(comp_obj)
                db.flush()

            row = models.CompetitorAnalysisItem(
                analysis_id=analysis.analysis_id,
                competitor_id=comp_obj.competitor_id,
                strengths=list(item.get("strengths", [])),
                weaknesses=list(item.get("weaknesses", [])),
                branding_strategy=str(item.get("branding_strategy", "")),
            )
            db.add(row)
            saved_items.append(
                {
                    "competitor_name": cname,
                    "strengths": row.strengths,
                    "weaknesses": row.weaknesses,
                    "branding_strategy": row.branding_strategy,
                }
            )

        db.commit()
        db.refresh(analysis)
        _finish_ai_job(db, job, "completed")

        return {
            "analysis_id": analysis.analysis_id,
            "brand_id": brand.brand_id,
            "analysis_summary": analysis.analysis_summary,
            "positioning_comparison": analysis.positioning_comparison,
            "marketing_comparison": analysis.marketing_comparison,
            "items": saved_items,
            "created_at": analysis.created_at,
        }
    except Exception as exc:
        _finish_ai_job(db, job, "failed", str(exc))
        raise


# ============================================================================
# 7. BRAND CONSISTENCY CHECKER
# ============================================================================


def check_brand_consistency(
    db: Session,
    project_id: int,
    content_or_asset_description: str,
    brand_voice: str,
    target_colors: str,
    target_fonts: str,
) -> dict:
    project, brand = ensure_studio_brand_for_project(db, project_id)
    job = _log_ai_job_start(
        db, brand.user_id, brand.brand_id, "consistency_check", {"brand_voice": brand_voice}
    )
    try:
        data = groq_service.request_structured_json(
            system_prompt="You are a strict brand compliance auditor. Return strictly valid JSON only.",
            user_prompt=f"""
Audit the submitted asset or copy for consistency with '{project.business_name}' guidelines and return ONLY valid JSON:
{{
  "consistency_score": 85.0,
  "overall_feedback": "string",
  "findings": [
    {{"category": "tone|color|typography|messaging", "severity": "low|medium|high", "description": "string", "suggestion": "string"}}
  ]
}}

Brand Style: {project.brand_style}
Target Voice: {brand_voice}
Target Colors: {target_colors}
Target Fonts: {target_fonts}
Target Audience: {project.target_audience}
Submitted Asset/Copy to Audit:
{content_or_asset_description}
""".strip(),
            temperature=0.35,
        )

        score = float(data.get("consistency_score", 0.0))
        score = max(0.0, min(100.0, score))

        check = models.ConsistencyCheck(
            brand_id=brand.brand_id,
            consistency_score=score,
            overall_feedback=str(data.get("overall_feedback", "")),
        )
        db.add(check)
        db.flush()

        saved_findings = []
        for f in data.get("findings", []):
            finding = models.ConsistencyFinding(
                check_id=check.check_id,
                category=str(f.get("category", "messaging")),
                severity=str(f.get("severity", "medium")),
                description=str(f.get("description", "")),
                suggestion=str(f.get("suggestion", "")),
            )
            db.add(finding)
            saved_findings.append(
                {
                    "category": finding.category,
                    "severity": finding.severity,
                    "description": finding.description,
                    "suggestion": finding.suggestion,
                }
            )

        db.commit()
        db.refresh(check)
        _finish_ai_job(db, job, "completed")

        return {
            "check_id": check.check_id,
            "brand_id": brand.brand_id,
            "consistency_score": check.consistency_score,
            "overall_feedback": check.overall_feedback,
            "findings": saved_findings,
            "checked_at": check.checked_at,
        }
    except Exception as exc:
        _finish_ai_job(db, job, "failed", str(exc))
        raise


# ============================================================================
# 8. MARKETING CAMPAIGN GENERATOR
# ============================================================================


def generate_campaign(
    db: Session,
    project_id: int,
    campaign_name: str,
    campaign_topic: str,
    campaign_type: str,
    language: str = "en",
) -> dict:
    project, brand = ensure_studio_brand_for_project(db, project_id)
    lang_label = LANGUAGE_NAMES.get(language, language)
    job = _log_ai_job_start(
        db,
        brand.user_id,
        brand.brand_id,
        "marketing_campaign",
        {"campaign_name": campaign_name, "language": language},
    )
    try:
        data = groq_service.request_structured_json(
            system_prompt="You are a campaign strategist and copywriter. Return strictly valid JSON only.",
            user_prompt=f"""
Create a full marketing campaign in {lang_label} for '{project.business_name}' and return ONLY valid JSON:
{{
  "campaign_strategy": "string",
  "deliverables": [
    {{
      "content_type": "Instagram Post|Ad Copy|Email Newsletter|Launch Hook",
      "content_text": "string",
      "hashtags": ["#tag1", "#tag2"]
    }}
  ]
}}

Campaign Name: {campaign_name}
Topic: {campaign_topic}
Campaign Type: {campaign_type}
Industry: {project.industry}
Target Audience: {project.target_audience}
Brand Style: {project.brand_style}
Output Language: {lang_label}
""".strip(),
            temperature=0.75,
        )

        campaign = models.Campaign(
            brand_id=brand.brand_id,
            campaign_name=campaign_name,
            campaign_topic=campaign_topic,
            campaign_type=campaign_type,
        )
        db.add(campaign)
        db.flush()

        saved_contents = []
        for item in data.get("deliverables", []):
            cc = models.CampaignContent(
                campaign_id=campaign.campaign_id,
                content_type=str(item.get("content_type", "Campaign Copy")),
                language=language,
                content_text=str(item.get("content_text", "")),
                hashtags=list(item.get("hashtags", [])),
            )
            db.add(cc)
            saved_contents.append(
                {
                    "content_type": cc.content_type,
                    "language": cc.language,
                    "content_text": cc.content_text,
                    "hashtags": cc.hashtags,
                }
            )

        db.commit()
        db.refresh(campaign)
        _finish_ai_job(db, job, "completed")

        return {
            "campaign_id": campaign.campaign_id,
            "brand_id": brand.brand_id,
            "campaign_name": campaign.campaign_name,
            "campaign_topic": campaign.campaign_topic,
            "campaign_type": campaign.campaign_type,
            "campaign_strategy": str(data.get("campaign_strategy", "")),
            "deliverables": saved_contents,
            "created_at": campaign.created_at,
        }
    except Exception as exc:
        _finish_ai_job(db, job, "failed", str(exc))
        raise


# ============================================================================
# 9. AI PACKAGING DESIGNER
# ============================================================================


def generate_packaging_design(
    db: Session,
    project_id: int,
    product_name: str,
    packaging_type: str,
    color_preferences: str,
    material_preferences: str,
    generate_image: bool = False,
) -> dict:
    project, brand = ensure_studio_brand_for_project(db, project_id)
    job = _log_ai_job_start(
        db, brand.user_id, brand.brand_id, "packaging_design", {"product_name": product_name}
    )
    try:
        data = groq_service.request_structured_json(
            system_prompt="You are an industrial and luxury packaging designer. Return strictly valid JSON only.",
            user_prompt=f"""
Design product packaging for '{product_name}' by '{project.business_name}' and return ONLY valid JSON:
{{
  "design_prompt": "string (detailed Stable Diffusion product packaging prompt)",
  "front_label_copy": "string",
  "back_label_copy": "string",
  "material_and_finish_specs": "string",
  "dieline_notes": "string"
}}

Packaging Type: {packaging_type}
Brand Style: {project.brand_style}
Color Preferences: {color_preferences}
Materials: {material_preferences}
Target Audience: {project.target_audience}
""".strip(),
            temperature=0.7,
        )

        design_prompt = str(data.get("design_prompt") or f"{packaging_type} for {product_name}")
        asset_id = None
        image_url = None
        if generate_image:
            img_res = image_service.generate_visual_asset(
                asset_type="Product promotional image",
                prompt=design_prompt,
                brand_style=project.brand_style if project.brand_style in image_service.STYLE_GUIDANCE else "Luxury",
                color_preferences=color_preferences,
            )
            asset = models.BrandAsset(
                brand_id=brand.brand_id,
                asset_type=f"Packaging: {packaging_type}",
                file_url=img_res["image_url"],
                file_format="png",
                prompt=img_res["prompt"],
            )
            db.add(asset)
            db.flush()
            asset_id = asset.asset_id
            image_url = img_res["image_url"]

        pkg = models.PackagingDesign(
            brand_id=brand.brand_id,
            product_name=product_name,
            packaging_type=packaging_type,
            design_prompt=design_prompt,
            asset_id=asset_id,
        )
        db.add(pkg)
        db.commit()
        db.refresh(pkg)
        _finish_ai_job(db, job, "completed")

        return {
            "packaging_id": pkg.packaging_id,
            "brand_id": brand.brand_id,
            "product_name": pkg.product_name,
            "packaging_type": pkg.packaging_type,
            "design_prompt": pkg.design_prompt,
            "front_label_copy": str(data.get("front_label_copy", "")),
            "back_label_copy": str(data.get("back_label_copy", "")),
            "material_and_finish_specs": str(data.get("material_and_finish_specs", "")),
            "dieline_notes": str(data.get("dieline_notes", "")),
            "image_url": image_url,
            "created_at": pkg.created_at,
        }
    except Exception as exc:
        _finish_ai_job(db, job, "failed", str(exc))
        raise


# ============================================================================
# 10. AI WEBSITE CONTENT GENERATOR
# ============================================================================


def generate_website_page(
    db: Session,
    project_id: int,
    page_name: str,
    language: str = "en",
    tone: str = "Luxury",
) -> dict:
    project, brand = ensure_studio_brand_for_project(db, project_id)
    lang_label = LANGUAGE_NAMES.get(language, language)
    job = _log_ai_job_start(
        db, brand.user_id, brand.brand_id, "website_content", {"page_name": page_name, "language": language}
    )
    try:
        data = groq_service.request_structured_json(
            system_prompt="You are a conversion-focused UX copywriter and SEO strategist. Return strictly valid JSON only.",
            user_prompt=f"""
Generate complete website copy in {lang_label} for the '{page_name}' page of '{project.business_name}' and return ONLY valid JSON:
{{
  "meta_title": "string (<=60 chars)",
  "meta_description": "string (<=160 chars)",
  "sections": [
    {{"section_type": "hero|value_proposition|features|brand_story|cta", "heading": "string", "content": "string", "display_order": 1}}
  ]
}}

Industry: {project.industry}
Business Description: {project.business_description}
Target Audience: {project.target_audience}
Tone: {tone}
Output Language: {lang_label}
""".strip(),
            temperature=0.7,
        )

        page = models.WebsitePage(
            brand_id=brand.brand_id,
            page_name=page_name,
            language=language,
            meta_title=str(data.get("meta_title", "")),
            meta_description=str(data.get("meta_description", "")),
        )
        db.add(page)
        db.flush()

        saved_sections = []
        for idx, sec in enumerate(data.get("sections", []), start=1):
            ws = models.WebsiteSection(
                page_id=page.page_id,
                section_type=str(sec.get("section_type", "section")),
                heading=str(sec.get("heading", "")),
                content=str(sec.get("content", "")),
                display_order=int(sec.get("display_order", idx)),
            )
            db.add(ws)
            saved_sections.append(
                {
                    "section_type": ws.section_type,
                    "heading": ws.heading,
                    "content": ws.content,
                    "display_order": ws.display_order,
                }
            )

        db.commit()
        db.refresh(page)
        _finish_ai_job(db, job, "completed")

        return {
            "page_id": page.page_id,
            "brand_id": brand.brand_id,
            "page_name": page.page_name,
            "language": page.language,
            "meta_title": page.meta_title,
            "meta_description": page.meta_description,
            "sections": saved_sections,
            "created_at": page.created_at,
        }
    except Exception as exc:
        _finish_ai_job(db, job, "failed", str(exc))
        raise


# ============================================================================
# 11. CUSTOMER SENTIMENT ANALYZER
# ============================================================================


def analyze_customer_sentiment(
    db: Session,
    project_id: int,
    reviews: list[dict],
) -> dict:
    project, brand = ensure_studio_brand_for_project(db, project_id)
    job = _log_ai_job_start(
        db, brand.user_id, brand.brand_id, "sentiment_analysis", {"review_count": len(reviews)}
    )
    try:
        formatted_reviews = "\n".join(
            f"{idx}. [{r.get('source', 'direct')}] {r['customer_name']}: {r['review_text']}"
            for idx, r in enumerate(reviews, start=1)
        )
        data = groq_service.request_structured_json(
            system_prompt="You are a customer experience and NLP sentiment analyst. Return strictly valid JSON only.",
            user_prompt=f"""
Analyze customer reviews for '{project.business_name}' and return ONLY valid JSON:
{{
  "overall_summary": "string",
  "results": [
    {{
      "index": 1,
      "sentiment": "positive|negative|neutral",
      "confidence_score": 0.92,
      "detected_themes": ["string"]
    }}
  ]
}}

Reviews:
{formatted_reviews}
""".strip(),
            temperature=0.2,
        )

        review_rows = []
        for r in reviews:
            rev = models.CustomerReview(
                brand_id=brand.brand_id,
                customer_name=r["customer_name"],
                review_text=r["review_text"],
                source=r.get("source") or "direct",
            )
            db.add(rev)
            db.flush()
            review_rows.append(rev)

        ai_results = data.get("results", [])
        pos = neg = neu = 0
        parsed_results = []
        for idx, rev in enumerate(review_rows, start=1):
            match = next((x for x in ai_results if int(x.get("index", 0)) == idx), None)
            if not match and idx - 1 < len(ai_results):
                match = ai_results[idx - 1]
            sentiment_val = str((match or {}).get("sentiment", "neutral")).lower()
            if sentiment_val not in {"positive", "negative", "neutral"}:
                sentiment_val = "neutral"
            if sentiment_val == "positive":
                pos += 1
            elif sentiment_val == "negative":
                neg += 1
            else:
                neu += 1
            confidence = float((match or {}).get("confidence_score", 0.8))
            themes = list((match or {}).get("detected_themes", []))
            parsed_results.append((rev, sentiment_val, confidence, themes))

        analysis = models.SentimentAnalysis(
            brand_id=brand.brand_id,
            total_reviews=len(review_rows),
            positive_count=pos,
            negative_count=neg,
            neutral_count=neu,
            overall_summary=str(data.get("overall_summary", "")),
        )
        db.add(analysis)
        db.flush()

        output_items = []
        for rev, sentiment_val, confidence, themes in parsed_results:
            sr = models.SentimentResult(
                sentiment_id=analysis.sentiment_id,
                review_id=rev.review_id,
                sentiment=sentiment_val,
                confidence_score=confidence,
                detected_themes=themes,
            )
            db.add(sr)
            output_items.append(
                {
                    "customer_name": rev.customer_name,
                    "review_text": rev.review_text,
                    "sentiment": sentiment_val,
                    "confidence_score": confidence,
                    "detected_themes": themes,
                }
            )

        db.commit()
        db.refresh(analysis)
        _finish_ai_job(db, job, "completed")

        return {
            "sentiment_id": analysis.sentiment_id,
            "brand_id": brand.brand_id,
            "total_reviews": analysis.total_reviews,
            "positive_count": analysis.positive_count,
            "negative_count": analysis.negative_count,
            "neutral_count": analysis.neutral_count,
            "overall_summary": analysis.overall_summary,
            "results": output_items,
            "created_at": analysis.created_at,
        }
    except Exception as exc:
        _finish_ai_job(db, job, "failed", str(exc))
        raise


# ============================================================================
# 12. BRAND GROWTH ADVISOR
# ============================================================================


def generate_growth_advice(
    db: Session,
    project_id: int,
    business_stage: str,
    target_audience: str,
    current_challenges: str,
) -> dict:
    project, brand = ensure_studio_brand_for_project(db, project_id)
    job = _log_ai_job_start(
        db, brand.user_id, brand.brand_id, "growth_advisor", {"business_stage": business_stage}
    )
    try:
        data = groq_service.request_structured_json(
            system_prompt="You are a startup growth and brand scaling advisor. Return strictly valid JSON only.",
            user_prompt=f"""
Provide strategic brand growth recommendations for '{project.business_name}' ({project.industry}) and return ONLY valid JSON:
{{
  "strategic_overview": "string",
  "recommendations": [
    {{"priority": "high|medium|low", "recommendation": "string (actionable step & expected impact)"}}
  ]
}}

Business Stage: {business_stage}
Target Audience: {target_audience}
Current Challenges: {current_challenges or 'General brand growth & customer acquisition'}
Brand Description: {project.business_description}
""".strip(),
            temperature=0.65,
        )

        saved_recs = []
        for rec in data.get("recommendations", []):
            priority = str(rec.get("priority", "medium")).lower()
            if priority not in {"high", "medium", "low"}:
                priority = "medium"
            row = models.GrowthRecommendation(
                brand_id=brand.brand_id,
                business_stage=business_stage,
                target_audience=target_audience,
                recommendation=str(rec.get("recommendation", "")),
                priority=priority,
            )
            db.add(row)
            db.flush()
            saved_recs.append(
                {
                    "recommendation_id": row.recommendation_id,
                    "priority": row.priority,
                    "recommendation": row.recommendation,
                    "created_at": row.created_at,
                }
            )

        db.commit()
        _finish_ai_job(db, job, "completed")

        return {
            "brand_id": brand.brand_id,
            "business_stage": business_stage,
            "strategic_overview": str(data.get("strategic_overview", "")),
            "recommendations": saved_recs,
        }
    except Exception as exc:
        _finish_ai_job(db, job, "failed", str(exc))
        raise


# ============================================================================
# 14. MULTILINGUAL BRANDING ASSISTANT (en / te / hi)
# ============================================================================


def generate_multilingual_branding(
    db: Session,
    project_id: Optional[int],
    source_text: str,
    target_language: str,
    content_goal: str,
) -> dict:
    lang_label = LANGUAGE_NAMES.get(target_language, target_language)
    project_summary = ""
    brand_id = None
    user_id = None
    if project_id is not None:
        project, brand = ensure_studio_brand_for_project(db, project_id)
        brand_id = brand.brand_id
        user_id = brand.user_id
        project_summary = f"Brand: {project.business_name} ({project.industry}, Style: {project.brand_style})"

    job = None
    if user_id:
        job = _log_ai_job_start(
            db, user_id, brand_id, "multilingual_assistant", {"target_language": target_language}
        )

    try:
        data = groq_service.request_structured_json(
            system_prompt=(
                "You are a multilingual branding specialist fluent in English, Telugu, and Hindi. "
                "Preserve brand luxury, cultural nuance, and emotional impact. Return strictly valid JSON only."
            ),
            user_prompt=f"""
Adapt and craft branding copy in {lang_label} ({target_language}) and return ONLY valid JSON:
{{
  "adapted_text": "string (natural, culturally resonant text in {lang_label})",
  "tagline_variants": ["string (3 short taglines in {lang_label})"],
  "cultural_notes": "string (brief explanation of tone & localization choices in English)"
}}

Context: {project_summary or 'General BrandCraft request'}
Goal: {content_goal}
Source Brief / Text: {source_text}
""".strip(),
            temperature=0.65,
        )
        if job:
            _finish_ai_job(db, job, "completed")
        return {
            "target_language": target_language,
            "language_label": lang_label,
            "adapted_text": str(data.get("adapted_text", "")),
            "tagline_variants": list(data.get("tagline_variants", [])),
            "cultural_notes": str(data.get("cultural_notes", "")),
        }
    except Exception as exc:
        if job:
            _finish_ai_job(db, job, "failed", str(exc))
        raise
