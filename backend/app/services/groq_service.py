import json
import logging
import os
import time
from typing import Optional

import groq
from dotenv import load_dotenv
from fastapi import HTTPException, status
from groq import Groq

from app.config import ENV_FILE, get_settings

logger = logging.getLogger("brandcraft.groq")


def _get_groq_credentials() -> tuple[str, str]:
    """Read Groq API key and model name from environment/.env without exposing secrets."""
    load_dotenv(dotenv_path=ENV_FILE, override=False)
    settings = get_settings()

    if "GROQ_API_KEY" in os.environ:
        api_key = os.environ["GROQ_API_KEY"].strip()
    else:
        api_key = (settings.groq_api_key or "").strip()

    if "GROQ_MODEL" in os.environ and os.environ["GROQ_MODEL"].strip():
        model = os.environ["GROQ_MODEL"].strip()
    else:
        model = (settings.groq_model or "qwen/qwen3.8-27b").strip()

    if not api_key:
        logger.warning("Groq call aborted: GROQ_API_KEY is empty or missing.")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Groq API key is not configured. Please set GROQ_API_KEY and GROQ_MODEL "
                "in backend/.env and restart the server."
            ),
        )
    return api_key, model


def _get_groq_client() -> tuple[Groq, str]:
    """Instantiate a Groq SDK client using backend-only credentials."""
    api_key, model = _get_groq_credentials()
    return Groq(api_key=api_key), model


def _raise_mapped_groq_error(exc: Exception, model: str) -> None:
    """Log upstream Groq exception & status code safely (no secrets) and raise mapped HTTPException."""
    upstream_status = getattr(exc, "status_code", None)
    exc_name = type(exc).__name__
    logger.error(
        "Groq API failure | exception=%s | status_code=%s | model=%s | detail=%s",
        exc_name,
        upstream_status,
        model,
        str(exc),
    )

    if isinstance(exc, groq.AuthenticationError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Groq authentication failed. Verify GROQ_API_KEY in backend/.env.",
        ) from exc

    if isinstance(exc, groq.RateLimitError):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Groq API rate limit exceeded. Please wait and retry.",
        ) from exc

    if isinstance(exc, groq.NotFoundError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Configured Groq model '{model}' was not found or is unavailable.",
        ) from exc

    if isinstance(exc, groq.BadRequestError):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Groq rejected the request for model '{model}': {exc}",
        ) from exc

    if isinstance(exc, (groq.APIConnectionError, groq.APITimeoutError)):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Network failure while connecting to Groq Cloud API: {exc}",
        ) from exc

    if isinstance(exc, groq.APIStatusError):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Groq Cloud returned HTTP {upstream_status}: {exc}",
        ) from exc

    raise HTTPException(
        status_code=status.HTTP_502_BAD_GATEWAY,
        detail=f"Groq API request failed ({exc_name}): {exc}",
    ) from exc


def _extract_json_payload(raw_text: str) -> dict:
    """Parse JSON safely from LLM text output, stripping markdown fences if present."""
    cleaned = raw_text.strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()

    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            try:
                parsed = json.loads(cleaned[start : end + 1])
            except json.JSONDecodeError as exc:
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Groq returned invalid JSON response: {exc}",
                ) from exc
        else:
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Groq returned non-JSON response.",
            )

    if not isinstance(parsed, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq returned unexpected non-object JSON structure.",
        )
    return parsed


def request_structured_json(
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.7,
) -> dict:
    """Send a JSON-structured prompt to Groq Cloud and validate the parsed dictionary."""
    client, model = _get_groq_client()

    try:
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=temperature,
            response_format={"type": "json_object"},
        )
    except HTTPException:
        raise
    except Exception as exc:
        _raise_mapped_groq_error(exc, model)

    content = completion.choices[0].message.content or "{}"
    return _extract_json_payload(content)


def test_groq_connection() -> dict:
    """Verify Groq API key and configured model connectivity without returning secrets."""
    client, model = _get_groq_client()
    started = time.perf_counter()
    try:
        completion = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Reply with OK"}],
            max_tokens=128,
            temperature=0,
        )
    except HTTPException:
        raise
    except Exception as exc:
        _raise_mapped_groq_error(exc, model)

    latency_ms = round((time.perf_counter() - started) * 1000)
    reply = (completion.choices[0].message.content or "").strip()
    return {
        "connected": True,
        "model": model,
        "latency_ms": latency_ms,
        "sample_reply": reply[:50] or "OK",
    }


def generate_brand_identity(
    business_name: str,
    business_description: str,
    industry: str,
    target_audience: str,
    brand_style: str,
    language: str = "en",
) -> dict:
    """Generate structured brand identity elements via Groq Cloud."""
    lang_label = {"en": "English", "te": "Telugu", "hi": "Hindi"}.get(language, language)
    system_prompt = (
        "You are an expert brand strategist and creative director. "
        "Always return strictly valid JSON with no extra commentary."
    )
    user_prompt = f"""
Create a complete brand identity in {lang_label} for the following business and return ONLY valid JSON matching this exact schema:
{{
  "brand_names": ["string (5 creative brand name suggestions)"],
  "slogans": ["string (4 memorable brand slogans)"],
  "taglines": ["string (4 concise brand taglines)"],
  "mission": "string (clear mission statement)",
  "vision": "string (inspiring long-term vision statement)",
  "brand_personality": "string (tone, character traits, voice)",
  "brand_positioning": "string (market positioning statement)",
  "brand_story": "string (concise narrative brand story)",
  "brand_descriptions": ["string (2 short elevator pitches)"],
  "marketing_suggestions": ["string (3 actionable launch marketing ideas)"]
}}

Business Name: {business_name}
Business Description: {business_description}
Industry: {industry}
Target Audience: {target_audience}
Desired Brand Style: {brand_style}
Output Language: {lang_label}
""".strip()

    data = request_structured_json(system_prompt, user_prompt, temperature=0.7)

    required_fields = [
        "brand_names",
        "slogans",
        "taglines",
        "mission",
        "vision",
        "brand_personality",
        "brand_positioning",
    ]
    missing = [field for field in required_fields if not data.get(field)]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Groq response missed required brand fields: {', '.join(missing)}",
        )
    return data


def generate_marketing_content(
    content_type: str,
    product_or_business_description: str,
    target_audience: str,
    tone: str,
    keywords: list[str],
    language: str,
) -> dict:
    """Generate marketing copywriting via Groq Cloud."""
    keyword_str = ", ".join(keywords) if keywords else "None provided"

    system_prompt = (
        "You are a senior copywriter and social media strategist. "
        "Return strictly valid JSON only."
    )
    user_prompt = f"""
Generate marketing content and return ONLY valid JSON matching this schema:
{{
  "generated_text": "string (polished, ready-to-publish content)",
  "hashtags": ["string (relevant hashtags starting with #)"],
  "call_to_action": "string (short CTA)"
}}

Content Type: {content_type}
Product/Business Description: {product_or_business_description}
Target Audience: {target_audience}
Tone of Voice: {tone}
Keywords to include: {keyword_str}
Language: {language}
""".strip()

    data = request_structured_json(system_prompt, user_prompt, temperature=0.75)
    if not data.get("generated_text"):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq response did not include generated_text.",
        )
    return data


def generate_chat_completion(
    message: str,
    conversation_history: list[dict],
    rag_context: Optional[str] = None,
    project_summary: Optional[str] = None,
    language: str = "en",
) -> str:
    """Generate a branding assistant response using Groq, optionally grounded in RAG context."""
    client, model = _get_groq_client()
    lang_label = {"en": "English", "te": "Telugu", "hi": "Hindi"}.get(language, language)

    system_parts = [
        "You are BrandCraft AI, a helpful branding strategist specializing in brand identity, "
        "logo concepts, marketing strategies, social media content, business positioning, and brand development.",
        f"Respond clearly in {lang_label}.",
    ]
    if project_summary:
        system_parts.append(f"Active Project Profile:\n{project_summary}")
    if rag_context:
        system_parts.append(
            "Use the following retrieved brand guideline excerpts when answering. "
            "If the excerpts contain relevant rules or facts, prioritize them accurately:\n"
            f"{rag_context}"
        )

    messages = [{"role": "system", "content": "\n\n".join(system_parts)}]
    for item in conversation_history[-10:]:
        messages.append({"role": item["role"], "content": item["content"]})
    messages.append({"role": "user", "content": message})

    try:
        completion = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.6,
        )
    except HTTPException:
        raise
    except Exception as exc:
        _raise_mapped_groq_error(exc, model)

    reply = (completion.choices[0].message.content or "").strip()
    if not reply:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Groq returned an empty response.",
        )
    return reply


def generate_visual_prompt_with_qwen(
    asset_type: str,
    brand_name: str,
    industry: str,
    business_description: str,
    user_prompt: str,
    brand_style: str,
    color_preferences: str,
    aspect_ratio: str = "square",
    product_name: Optional[str] = None,
    promo_text: Optional[str] = None,
    packaging_type: Optional[str] = None,
    brand_context: Optional[dict] = None,
) -> dict:
    """Use Groq Qwen (qwen/qwen3.8-27b) to craft a grounded Stability AI prompt without hallucinations."""
    ctx = brand_context or {}
    saved_colors = ctx.get("colors") or []
    colors_text = ", ".join(saved_colors) if saved_colors else color_preferences
    products_list = ctx.get("products") or []
    products_text = ", ".join(products_list) if products_list else (product_name or "Same as business description")

    system_prompt = (
        "You are an expert brand visual director and Stable Diffusion SDXL prompt engineer. "
        "CRITICAL GROUNDING RULES (ANTI-HALLUCINATION): "
        "1. Rely strictly on the provided Brand Identity, Products, Colors, Target Audience, and User Prompt. "
        "2. Do NOT invent different brand names, fictional taglines, discount claims, award seals, or unrelated products. "
        "3. Never substitute text explanations for an actual photographic/illustrative image prompt. "
        "Always return strictly valid JSON matching the requested schema."
    )
    user_message = f"""
Engineer a detailed Stable Diffusion image generation prompt for the following verified brand profile and return ONLY valid JSON:
{{
  "image_prompt": "string (rich, visual Stable Diffusion prompt <= 450 chars strictly faithful to the brand, products, exact color palette, style, and user prompt)",
  "negative_prompt": "string (unwanted artifacts to avoid: blurry, watermark, distorted text, wrong brand names, random numbers, low quality)",
  "design_notes": "string (1-2 sentence rationale explaining how this visual stays consistent with the saved brand identity)"
}}

Asset Type: {asset_type}
Aspect Orientation: {aspect_ratio}
Verified Brand Name: {brand_name}
Industry: {industry}
Business Description: {business_description}
Target Audience: {ctx.get('target_audience') or 'General target buyers'}
Saved Brand Tagline / Slogan: {ctx.get('tagline') or 'N/A'} / {ctx.get('slogan') or 'N/A'}
Saved Brand Personality & Voice: {ctx.get('personality') or brand_style} ({ctx.get('brand_voice') or 'consistent'})
Verified Products / Offerings: {products_text}
Saved Palette & Color Preferences: {colors_text} (User color selection: {color_preferences})
Saved Typography Style: {ctx.get('fonts') or 'Editorial luxury typography'}
Brand Style: {brand_style}
User Direction / Prompt: {user_prompt}
Requested Product Focus: {product_name or 'N/A'}
Requested Promotional Text: {promo_text or 'N/A'}
Packaging Format: {packaging_type or 'N/A'}
""".strip()

    data = request_structured_json(system_prompt, user_message, temperature=0.65)
    engineered = str(data.get("image_prompt") or "").strip()
    if not engineered:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Qwen did not return a valid image_prompt.",
        )
    return {
        "image_prompt": engineered,
        "negative_prompt": str(
            data.get("negative_prompt")
            or "blurry, low resolution, watermark, distorted, ugly, cluttered"
        ).strip(),
        "design_notes": str(data.get("design_notes") or "").strip(),
    }
