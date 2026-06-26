"""Design adapters for Canva and future image-generation tools."""

from __future__ import annotations

from typing import Any


class CanvaDesignAdapter:
    """Canva handoff/API adapter.

    V1 returns a manual handoff when no token is configured. A live Connect API
    call can be added behind this interface without changing the workflow.
    """

    def __init__(self, access_token: str | None = None):
        self.access_token = access_token or ""

    def create_design(self, campaign: dict[str, Any]) -> dict[str, Any]:
        visual_brief = campaign.get("visual_brief", {})
        if not self.access_token:
            return {
                "ok": True,
                "dry_run": True,
                "provider": "canva",
                "message": "Canva-ready brief generated. Add CANVA_ACCESS_TOKEN to enable live design creation later.",
                "design_goal": visual_brief.get("design_goal", ""),
                "template_urls": visual_brief.get("template_urls", []),
            }

        return {
            "ok": False,
            "dry_run": False,
            "provider": "canva",
            "message": "Live Canva API call is intentionally not enabled in v1.",
        }
