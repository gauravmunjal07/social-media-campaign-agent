"""Publisher adapters.

V1 keeps every external channel behind a human approval gate. Instagram and
email adapters are intentionally dry-run plugs until credentials and production
approval rules are added.
"""

from __future__ import annotations

from typing import Any


class Publisher:
    channel = "base"

    def publish(self, campaign: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError

    @staticmethod
    def _approval_error(campaign: dict[str, Any]) -> dict[str, Any] | None:
        if not campaign.get("approval", {}).get("approved"):
            return {
                "ok": False,
                "channel": "approval",
                "message": "Human approval required before publishing or sending.",
            }
        return None


class ManualPublisher(Publisher):
    channel = "manual"

    def publish(self, campaign: dict[str, Any]) -> dict[str, Any]:
        if error := self._approval_error(campaign):
            return error
        return {
            "ok": True,
            "dry_run": False,
            "channel": self.channel,
            "message": "Manual publish kit is ready for owner copy/paste.",
        }


class InstagramPublisher(Publisher):
    channel = "instagram"

    def publish(self, campaign: dict[str, Any]) -> dict[str, Any]:
        if error := self._approval_error(campaign):
            return error
        return {
            "ok": True,
            "dry_run": True,
            "channel": self.channel,
            "message": "Dry run only. Instagram API credentials are not enabled in v1.",
        }


class EmailPublisher(Publisher):
    channel = "email"

    def publish(self, campaign: dict[str, Any]) -> dict[str, Any]:
        if error := self._approval_error(campaign):
            return error
        return {
            "ok": True,
            "dry_run": True,
            "channel": self.channel,
            "message": "Dry run only. Email provider credentials are not enabled in v1.",
        }

