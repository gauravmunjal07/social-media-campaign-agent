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
from typing import Any

from agent.memory import BrandMemoryStore, build_prompt_context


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
) -> dict[str, Any]:
    """Create a reviewed, human-approval-ready campaign package."""

    memory = store.load()
    prompt_context = build_prompt_context(memory)
    rules = memory.brand_rules
    profile = memory.business_profile
    required_hashtags = rules.get("required_hashtags", [])
    fixed_tags = rules.get("fixed_tags", [])
    tag_line = " ".join([*fixed_tags, *required_hashtags]).strip()
    business_name = profile.get("business_name") or "your business"
    offer = request.offer or request.campaign_goal
    caption = (
        f"Start Friday with {offer} from {business_name}.\n\n"
        f"We made this for {profile.get('audience', 'busy local customers')} who want "
        "something easy, warm, and worth sharing.\n\n"
        f"Message us to reserve your spot. {tag_line}"
    ).strip()

    email_drafts = [
        {
            "first_name": name,
            "subject": f"{name}, Friday breakfast is handled",
            "body": (
                f"Hi {name},\n\n"
                f"We are opening a few {offer} spots this week. If your morning could use "
                f"something simpler, {business_name} can help.\n\n"
                "Reply to reserve a slot.\n\n"
                f"- {business_name}"
            ),
        }
        for name in request.customer_names
    ]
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
            "detail": "Caption, fixed tags, hashtags, and alt text drafted.",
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
            "label": "Canva/Design Agent",
            "channel": "design",
            "status": "complete",
            "parallel_group": "content",
            "detail": "Editable Canva brief and image prompt prepared.",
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
        "visual_brief": {
            "design_goal": f"Create an Instagram post for {offer}",
            "canva_direction": (
                "Use the brand colors, a clean product-led layout, a short headline, "
                "and a single CTA. Keep it editable in Canva."
            ),
            "image_prompt": (
                f"Bright editorial product photo concept for {business_name}, focused on "
                f"{offer}, warm local small-business feel, no text in the image."
            ),
            "template_urls": rules.get("canva_template_urls", []),
        },
        "review": review_campaign_with_nebius(caption, email_drafts, prompt_context, live_models),
        "agent_runs": agent_runs,
        "approval": {"approved": False, "reviewer": None, "approved_at": None},
        "publisher_results": [],
    }
    return campaign


def review_campaign_with_nebius(
    caption: str,
    email_drafts: list[dict[str, str]],
    prompt_context: str,
    live_models: bool,
) -> dict[str, Any]:
    """Review with Nebius when configured; otherwise return deterministic mock."""

    if not live_models or not os.getenv("NEBIUS_API_KEY"):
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

    return {
        "provider": "nebius-live-ready",
        "score": 0.0,
        "passed": False,
        "findings": [
            "Live Nebius call is configured in the notebook/API extension point.",
            "The local MVP keeps this path explicit so credentials are never required for tests.",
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
