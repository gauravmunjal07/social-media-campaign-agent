"""Visual design handoff helpers."""

from __future__ import annotations

from typing import Any


class VisualDesignAdapter:
    """Creates a provider-neutral visual design handoff.

    The MVP does not depend on a design-platform API. It returns the
    LLM-generated design brief and image prompt so the owner can use any visual
    tool, image model, or designer workflow after approval.
    """

    provider = "visual-design"

    def create_design_handoff(self, campaign: dict[str, Any]) -> dict[str, Any]:
        visual_brief = campaign.get("visual_brief", {})
        return {
            "ok": True,
            "dry_run": False,
            "provider": self.provider,
            "message": "Visual design handoff is ready for the owner's preferred design tool.",
            "design_goal": visual_brief.get("design_goal", ""),
            "design_direction": visual_brief.get("design_direction", ""),
            "image_prompt": visual_brief.get("image_prompt", ""),
            "reference_urls": visual_brief.get("reference_urls", []),
        }
