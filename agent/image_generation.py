"""Image generation for campaign visual assets."""

from __future__ import annotations

import base64
import os
import time
from pathlib import Path
from typing import Any


def generate_campaign_image(
    campaign: dict[str, Any],
    output_dir: Path | str,
) -> dict[str, Any]:
    """Generate and persist a campaign image using the OpenAI Images API."""

    if not os.getenv("OPENAI_API_KEY"):
        raise RuntimeError("OPENAI_API_KEY is required for image generation")

    visual_brief = campaign.get("visual_brief", {})
    prompt = build_image_prompt(campaign)
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    filename = f"{campaign.get('id', 'campaign')}-{int(time.time())}.png"
    file_path = output_path / filename

    from openai import OpenAI

    client = OpenAI()
    response = client.images.generate(
        model=os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1"),
        prompt=prompt,
        size=os.getenv("OPENAI_IMAGE_SIZE", "1024x1024"),
    )
    image = response.data[0]
    if getattr(image, "b64_json", None):
        file_path.write_bytes(base64.b64decode(image.b64_json))
    elif getattr(image, "url", None):
        import httpx

        with httpx.Client(timeout=60) as http:
            asset = http.get(image.url)
            asset.raise_for_status()
            file_path.write_bytes(asset.content)
    else:
        raise RuntimeError("Image API did not return image bytes or URL")

    return {
        "id": file_path.stem,
        "provider": "openai-images",
        "model": os.getenv("OPENAI_IMAGE_MODEL", "gpt-image-1"),
        "format": os.getenv("OPENAI_IMAGE_SIZE", "1024x1024"),
        "filename": filename,
        "path": str(file_path),
        "url": f"/generated-assets/{filename}",
        "prompt": prompt,
        "design_goal": visual_brief.get("design_goal", ""),
        "created_at": int(time.time()),
    }


def build_image_prompt(campaign: dict[str, Any]) -> str:
    visual_brief = campaign.get("visual_brief", {})
    social_post = campaign.get("social_post", {})
    request = campaign.get("request", {})
    prompt_parts = [
        "Create a polished social media visual asset suitable for an Instagram post, banner, or promotional poster.",
        "Do not include readable text, logos, QR codes, watermarks, or fake UI.",
        "Leave clean negative space where a designer or owner could add headline and CTA text later.",
        f"Campaign goal: {request.get('campaign_goal', '')}",
        f"Offer: {request.get('offer', '')}",
        f"Visual direction: {visual_brief.get('design_direction', '')}",
        f"Image concept: {visual_brief.get('image_prompt', '')}",
        f"Accessibility context: {social_post.get('alt_text', '')}",
    ]
    return "\n".join(part for part in prompt_parts if part.strip())
