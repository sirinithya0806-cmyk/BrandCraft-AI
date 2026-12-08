import base64
import logging
import os
import uuid
from pathlib import Path
from typing import Optional

import httpx
from dotenv import load_dotenv
from fastapi import HTTPException, status

from app.config import ENV_FILE, get_settings

logger = logging.getLogger("brandcraft.image")

STYLE_GUIDANCE = {
    "Modern": "clean geometric lines, contemporary editorial design, crisp high-contrast lighting",
    "Minimalistic": "minimalist composition, generous negative space, refined typography-ready layout",
    "Luxury": "opulent high-fashion studio aesthetic, rich textures, refined metallic gold accents",
    "Vintage": "classic heritage print aesthetic, subtle grain, timeless artisanal craftsmanship",
    "Professional": "corporate agency polish, balanced studio composition, trustworthy refined finish",
    "Creative": "bold artistic direction, expressive composition, vibrant editorial flair",
}

# Official Stability AI SDXL 1.0 supported aspect dimensions
SDXL_DIMENSIONS = {
    "square": (1024, 1024),
    "portrait": (896, 1152),
    "landscape": (1344, 768),
}

ALLOWED_SDXL_SIZES = {
    (1024, 1024),
    (1152, 896),
    (1216, 832),
    (1344, 768),
    (1536, 640),
    (640, 1536),
    (768, 1344),
    (832, 1216),
    (896, 1152),
}


def _get_image_config() -> tuple[str, str, str]:
    """Read image inference provider configuration from environment/settings."""
    load_dotenv(dotenv_path=ENV_FILE, override=False)
    settings = get_settings()

    if "IMAGE_PROVIDER" in os.environ:
        provider = os.environ["IMAGE_PROVIDER"].strip().lower()
    else:
        provider = (settings.image_provider or "").strip().lower()

    if "IMAGE_API_KEY" in os.environ and os.environ["IMAGE_API_KEY"].strip():
        api_key = os.environ["IMAGE_API_KEY"].strip()
    elif provider == "stability" and os.getenv("STABILITY_API_KEY", "").strip():
        api_key = os.environ["STABILITY_API_KEY"].strip()
    elif "IMAGE_API_KEY" in os.environ:
        api_key = os.environ["IMAGE_API_KEY"].strip()
    else:
        api_key = (settings.image_api_key or settings.stability_api_key or "").strip()

    if "IMAGE_MODEL" in os.environ and os.environ["IMAGE_MODEL"].strip():
        model = os.environ["IMAGE_MODEL"].strip()
    else:
        model = (settings.image_model or "").strip()

    if not provider or not api_key:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=(
                "Image generation provider is not configured. Set IMAGE_PROVIDER='stability' "
                "and STABILITY_API_KEY (or IMAGE_API_KEY) in backend/.env before generating visual assets."
            ),
        )

    if not model:
        model = (
            "stabilityai/stable-diffusion-xl-base-1.0"
            if provider == "huggingface"
            else "stable-diffusion-xl-1024-v1-0"
        )
    return provider, api_key, model


def resolve_dimensions(
    aspect_ratio: str = "square",
    width: Optional[int] = None,
    height: Optional[int] = None,
) -> tuple[int, int]:
    """Resolve and validate SDXL-compatible image dimensions."""
    if width is not None and height is not None:
        pair = (int(width), int(height))
        if pair not in ALLOWED_SDXL_SIZES:
            allowed_str = ", ".join(f"{w}x{h}" for w, h in sorted(ALLOWED_SDXL_SIZES))
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported dimensions {width}x{height} for SDXL. Allowed: {allowed_str}.",
            )
        return pair

    return SDXL_DIMENSIONS.get(aspect_ratio.lower(), (1024, 1024))


def build_enriched_prompt(
    asset_type: str,
    prompt: str,
    brand_style: str,
    color_preferences: str,
) -> str:
    """Combine prompt with brand style, asset type, and color preferences."""
    style_hint = STYLE_GUIDANCE.get(brand_style, brand_style)
    return (
        f"{asset_type} design. {prompt}. Style: {brand_style} ({style_hint}). "
        f"Color palette: {color_preferences}. High quality, sharp focus."
    )


def _generate_via_huggingface(api_key: str, model: str, full_prompt: str) -> bytes:
    """Call Hugging Face Inference API for Stable Diffusion image generation."""
    url = f"https://router.huggingface.co/hf-inference/models/{model}"
    headers = {"Authorization": f"Bearer {api_key}", "Accept": "image/png"}
    payload = {"inputs": full_prompt}

    try:
        with httpx.Client(timeout=120.0) as client:
            response = client.post(url, headers=headers, json=payload)
    except httpx.HTTPError as exc:
        logger.error("Hugging Face connection error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Failed to connect to Hugging Face image provider: {exc}",
        ) from exc

    if response.status_code >= 400:
        logger.error("Hugging Face error %s: %s", response.status_code, response.text[:300])
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Hugging Face image provider error ({response.status_code}): {response.text}",
        )
    return response.content


def _generate_via_stability(
    api_key: str,
    model: str,
    full_prompt: str,
    negative_prompt: str = "",
    width: int = 1024,
    height: int = 1024,
) -> bytes:
    """Call Stability AI REST API to generate a PNG image."""
    url = f"https://api.stability.ai/v1/generation/{model}/text-to-image"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
        "Content-Type": "application/json",
    }
    text_prompts = [{"text": full_prompt[:1950], "weight": 1.0}]
    if negative_prompt:
        text_prompts.append({"text": negative_prompt[:500], "weight": -1.0})

    payload = {
        "text_prompts": text_prompts,
        "cfg_scale": 7,
        "height": height,
        "width": width,
        "samples": 1,
        "steps": 30,
    }

    try:
        with httpx.Client(timeout=120.0) as client:
            response = client.post(url, headers=headers, json=payload)
    except httpx.TimeoutException as exc:
        logger.error("Stability AI timeout: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Stability AI request timed out. Please retry.",
        ) from exc
    except httpx.HTTPError as exc:
        logger.error("Stability AI network error: %s", exc)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Network failure while contacting Stability AI: {exc}",
        ) from exc

    if response.status_code in (401, 403):
        logger.error("Stability AI auth failure (%s)", response.status_code)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Stability AI authentication failed. Check STABILITY_API_KEY in backend/.env.",
        )
    if response.status_code == 429:
        logger.warning("Stability AI rate limit exceeded (429)")
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Stability AI rate limit exceeded. Please wait and try again.",
        )
    if response.status_code == 400:
        logger.error("Stability AI rejected request (400): %s", response.text[:300])
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Stability AI rejected parameters: {response.text}",
        )
    if response.status_code >= 400:
        logger.error("Stability AI upstream error (%s): %s", response.status_code, response.text[:300])
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Stability AI error ({response.status_code}): {response.text}",
        )

    artifacts = response.json().get("artifacts", [])
    if not artifacts or not artifacts[0].get("base64"):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Stability AI returned no image artifacts.",
        )
    return base64.b64decode(artifacts[0]["base64"])


def generate_visual_asset(
    asset_type: str,
    prompt: str,
    brand_style: str,
    color_preferences: str,
    negative_prompt: str = "",
    aspect_ratio: str = "square",
    width: Optional[int] = None,
    height: Optional[int] = None,
    already_engineered: bool = False,
) -> dict:
    """Generate a real image via Stability AI / configured provider and save it in backend/uploads/visuals/."""
    provider, api_key, model = _get_image_config()
    resolved_w, resolved_h = resolve_dimensions(aspect_ratio=aspect_ratio, width=width, height=height)

    final_prompt = (
        prompt.strip()
        if already_engineered
        else build_enriched_prompt(
            asset_type=asset_type,
            prompt=prompt,
            brand_style=brand_style,
            color_preferences=color_preferences,
        )
    )

    if provider == "huggingface":
        image_bytes = _generate_via_huggingface(api_key, model, final_prompt)
    elif provider == "stability":
        image_bytes = _generate_via_stability(
            api_key=api_key,
            model=model,
            full_prompt=final_prompt,
            negative_prompt=negative_prompt,
            width=resolved_w,
            height=resolved_h,
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Unsupported IMAGE_PROVIDER '{provider}'. "
                "Supported providers: 'stability', 'huggingface'."
            ),
        )

    settings = get_settings()
    visuals_dir = Path(settings.upload_dir) / "visuals"
    visuals_dir.mkdir(parents=True, exist_ok=True)

    slug = "".join(ch if ch.isalnum() else "_" for ch in asset_type.lower()).strip("_")
    filename = f"{slug}_{uuid.uuid4().hex[:10]}.png"
    file_path = visuals_dir / filename
    file_path.write_bytes(image_bytes)

    return {
        "file_path": str(file_path),
        "image_url": f"/uploads/visuals/{filename}",
        "prompt": final_prompt,
        "provider": provider,
        "model": model,
        "width": resolved_w,
        "height": resolved_h,
    }
