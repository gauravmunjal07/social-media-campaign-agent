"""FastMCP intent layer for the campaign agent.

Run after the backend is up:
  uv run python mcp_server/mcp_server.py
"""

from __future__ import annotations

import httpx
from mcp.server.fastmcp import FastMCP

API = "http://localhost:8010"

mcp = FastMCP("social-media-campaign-agent")


def _api() -> httpx.Client:
    return httpx.Client(base_url=API, timeout=20.0)


@mcp.tool()
def create_campaign_kit(
    campaign_goal: str,
    offer: str = "",
    customer_names: list[str] | None = None,
    channel: str = "instagram",
) -> str:
    """Create a reviewed social + email campaign kit for owner approval."""

    with _api() as client:
        response = client.post(
            "/campaigns",
            json={
                "campaign_goal": campaign_goal,
                "offer": offer,
                "customer_names": customer_names or [],
                "channel": channel,
                "live_models": False,
            },
        )
        response.raise_for_status()
        campaign = response.json()

    return (
        f"Created campaign {campaign['id']} and placed it in the review queue.\n"
        f"Status: {campaign['status']}\n"
        f"Nebius review provider: {campaign['review']['provider']}\n"
        f"Caption preview:\n{campaign['social_post']['caption']}"
    )


@mcp.tool()
def show_review_queue() -> str:
    """Show campaigns waiting for owner review."""

    with _api() as client:
        response = client.get("/campaigns")
        response.raise_for_status()
        campaigns = response.json()

    if not campaigns:
        return "The review queue is empty."

    lines = ["# Review Queue"]
    for campaign in campaigns:
        lines.append(
            f"- {campaign['id']} · {campaign['status']} · "
            f"{campaign['request']['campaign_goal']}"
        )
    return "\n".join(lines)


@mcp.tool()
def approve_campaign(campaign_id: str, reviewer: str = "Owner") -> str:
    """Approve a reviewed campaign before manual publishing or dry-run plugs."""

    with _api() as client:
        response = client.post(f"/campaigns/{campaign_id}/approve", json={"reviewer": reviewer})
        response.raise_for_status()
        campaign = response.json()

    return f"Approved {campaign['id']} for {reviewer}. Publisher plugs may now run."


@mcp.tool()
def publish_manual_kit(campaign_id: str) -> str:
    """Prepare the manual publish kit after approval."""

    with _api() as client:
        response = client.post(f"/campaigns/{campaign_id}/publish", json={"channel": "manual"})
        response.raise_for_status()
        result = response.json()

    return result["message"]


if __name__ == "__main__":
    mcp.run()

