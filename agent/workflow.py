"""Campaign workflow primitives.

The notebook and API use these functions directly. Live LLM integrations can be
enabled later; the default path is deterministic so the project demos without
tokens.
"""

from __future__ import annotations

import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from agent.memory import BrandMemoryStore, build_prompt_context
from agent.rag import retrieve_brand_context


@dataclass(frozen=True)
class CampaignRequest:
    campaign_goal: str
    channel: str = "instagram"
    customer_names: list[str] = field(default_factory=list)
    offer: str = ""
    due_date: str | None = None


def create_campaign_kit(
    request: CampaignRequest,
    store: BrandMemoryStore,
    live_models: bool = False,
    docs_dir: Path | str | None = None,
) -> dict[str, Any]:
    """Create a reviewed, human-approval-ready campaign package."""

    memory = store.load()
    prompt_context = build_prompt_context(memory)
    rules = memory.brand_rules
    profile = memory.business_profile
    retrieval_context = retrieve_brand_context(
        " ".join([request.campaign_goal, request.offer, *request.customer_names]),
        docs_dir,
    ) if docs_dir else []
    required_hashtags = rules.get("required_hashtags", [])
    fixed_tags = rules.get("fixed_tags", [])
    tag_line = " ".join([*fixed_tags, *required_hashtags]).strip()
    business_name = profile.get("business_name") or "your business"
    offer = request.offer or request.campaign_goal

    live_generation_error = ""
    if live_models and _openai_ready():
        try:
            from agent.live_models import draft_campaign_with_openai

            live_kit = draft_campaign_with_openai(request.__dict__, prompt_context, retrieval_context)
            social = live_kit.get("social_post", {})
            visual = live_kit.get("visual_brief", {})
            caption = str(social.get("caption", "")).strip()
            email_drafts = _normalize_email_drafts(live_kit.get("email_drafts", []), request.customer_names)
            visual_brief = {
                "design_goal": str(visual.get("design_goal") or f"Create an Instagram post for {offer}"),
                "design_direction": str(
                    visual.get("design_direction")
                    or "Use brand colors, a product-led layout, a short headline, and a single CTA."
                ),
                "image_prompt": str(visual.get("image_prompt") or f"Product-led campaign visual for {offer}."),
                "reference_urls": visual.get("reference_urls") if isinstance(visual.get("reference_urls"), list) else rules.get("design_reference_urls", []),
            }
        except Exception as error:
            live_generation_error = f"Live OpenAI generation failed; deterministic fallback used: {error.__class__.__name__}"
            caption, email_drafts, visual_brief = _deterministic_assets(
                request, business_name, offer, profile, rules, tag_line
            )
    else:
        caption, email_drafts, visual_brief = _deterministic_assets(
            request, business_name, offer, profile, rules, tag_line
        )

    caption = _ensure_required_tags(caption, fixed_tags, required_hashtags)
    agent_runs = [
        {
            "id": "planner",
            "label": "Planner",
            "channel": "shared",
            "status": "complete",
            "parallel_group": "plan",
            "detail": "Campaign goal, offer, brand memory, and customer context assembled.",
        },
        {
            "id": "instagram",
            "label": "Instagram Agent",
            "channel": "instagram",
            "status": "complete",
            "parallel_group": "content",
            "detail": "Caption, fixed tags, hashtags, and alt text drafted with live OpenAI." if live_models and _openai_ready() and not live_generation_error else "Caption, fixed tags, hashtags, and alt text drafted.",
        },
        {
            "id": "email",
            "label": "Email Agent",
            "channel": "email",
            "status": "complete",
            "parallel_group": "content",
            "detail": f"{len(email_drafts)} personalized email drafts prepared.",
        },
        {
            "id": "design",
            "label": "Visual Design Agent",
            "channel": "design",
            "status": "complete",
            "parallel_group": "content",
            "detail": "Visual design brief and image prompt prepared.",
        },
        {
            "id": "review",
            "label": "Review Agent",
            "channel": "shared",
            "status": "complete",
            "parallel_group": "review",
            "detail": "Quality gates checked before human approval.",
        },
    ]
    if live_generation_error:
        agent_runs[1]["status"] = "fallback"
        agent_runs[1]["detail"] = live_generation_error

    campaign = {
        "id": f"camp_{uuid.uuid4().hex[:8]}",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "status": "needs_review",
        "request": request.__dict__,
        "prompt_context": prompt_context,
        "social_post": {
            "channel": request.channel,
            "caption": caption,
            "hashtags": required_hashtags,
            "fixed_tags": fixed_tags,
            "alt_text": f"Promotional graphic for {business_name}: {offer}",
        },
        "email_drafts": email_drafts,
        "visual_brief": visual_brief,
        "retrieved_context": retrieval_context,
        "review": review_campaign_with_nebius(caption, email_drafts, prompt_context, live_models),
        "agent_runs": agent_runs,
        "approval": {"approved": False, "reviewer": None, "approved_at": None},
        "publisher_results": [],
    }
    return campaign


def _deterministic_assets(
    request: CampaignRequest,
    business_name: str,
    offer: str,
    profile: dict[str, Any],
    rules: dict[str, Any],
    tag_line: str,
) -> tuple[str, list[dict[str, str]], dict[str, Any]]:
    caption = (
        f"New from {business_name}: {offer}.\n\n"
        f"Made for {profile.get('audience') or 'local customers'} with a clear next step.\n\n"
        f"Message us to learn more. {tag_line}"
    ).strip()
    email_drafts = [
        {
            "first_name": name,
            "subject": f"{name}, a quick note from {business_name}",
            "body": (
                f"Hi {name},\n\n"
                f"We wanted to share {offer}. If this sounds useful, reply and we will help with the next step.\n\n"
                f"- {business_name}"
            ),
        }
        for name in request.customer_names
    ]
    visual_brief = {
        "design_goal": f"Create an Instagram post for {offer}",
        "design_direction": (
            "Use the brand colors, a clean product-led layout, a short headline, "
            "and a single CTA. Keep the design editable in the final design tool."
        ),
        "image_prompt": (
            f"Editorial product photo concept for {business_name}, focused on "
            f"{offer}, local small-business feel, no text in the image."
        ),
        "reference_urls": rules.get("design_reference_urls", []),
    }
    return caption, email_drafts, visual_brief


def _normalize_email_drafts(raw_drafts: Any, customer_names: list[str]) -> list[dict[str, str]]:
    if not isinstance(raw_drafts, list):
        raw_drafts = []
    drafts = []
    for index, name in enumerate(customer_names):
        raw = raw_drafts[index] if index < len(raw_drafts) and isinstance(raw_drafts[index], dict) else {}
        drafts.append(
            {
                "first_name": str(raw.get("first_name") or name),
                "subject": str(raw.get("subject") or f"{name}, a quick note"),
                "body": str(raw.get("body") or f"Hi {name},\n\nHere is a campaign update for you."),
            }
        )
    return drafts


def _ensure_required_tags(caption: str, fixed_tags: list[str], required_hashtags: list[str]) -> str:
    missing = [tag for tag in [*fixed_tags, *required_hashtags] if tag and tag not in caption]
    if not missing:
        return caption
    return f"{caption.rstrip()}\n\n{' '.join(missing)}"


def _openai_ready() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))


def review_campaign_with_nebius(
    caption: str,
    email_drafts: list[dict[str, str]],
    prompt_context: str,
    live_models: bool,
) -> dict[str, Any]:
    """Review with Nebius when configured; otherwise return deterministic mock."""

    if not live_models or not (os.getenv("NEBIUS_API_KEY") or os.getenv("OPENAI_API_KEY")):
        return {
            "provider": "nebius-mock",
            "score": 0.91,
            "passed": True,
            "findings": [
                "Required brand tags are present.",
                "Social post has one clear CTA.",
                "Email drafts include first-name personalization.",
                "No live model call was made because mock mode is active.",
            ],
        }

    try:
        from agent.live_models import review_campaign_with_live_model

        return review_campaign_with_live_model(caption, email_drafts, prompt_context)
    except Exception as error:
        return {
            "provider": "live-review-error",
            "score": 0.0,
            "passed": False,
            "findings": [
                f"Live review failed with {error.__class__.__name__}.",
                "Human approval is still required; inspect content manually before publishing.",
            ],
        }


def approve_campaign(campaign: dict[str, Any], reviewer: str) -> dict[str, Any]:
    updated = dict(campaign)
    updated["status"] = "approved"
    updated["approval"] = {
        "approved": True,
        "reviewer": reviewer,
        "approved_at": datetime.now(timezone.utc).isoformat(),
    }
    return updated
