"""JSON-backed storage for the campaign app."""

from __future__ import annotations

import json
import os
import tempfile
import threading
from pathlib import Path
from typing import Any


class CampaignStore:
    def __init__(self, data_dir: Path | str):
        self.data_dir = Path(data_dir)
        self.campaigns_path = self.data_dir / "campaigns.json"
        self._lock = threading.Lock()

    def list_campaigns(self) -> list[dict[str, Any]]:
        with self._lock:
            return self._read_all()

    def get_campaign(self, campaign_id: str) -> dict[str, Any]:
        for campaign in self.list_campaigns():
            if campaign["id"] == campaign_id:
                return campaign
        raise KeyError(campaign_id)

    def save_campaign(self, campaign: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            campaigns = [c for c in self._read_all() if c["id"] != campaign["id"]]
            campaigns.insert(0, campaign)
            self._write_all(campaigns)
        return campaign

    def _read_all(self) -> list[dict[str, Any]]:
        if not self.campaigns_path.exists():
            return []
        with self.campaigns_path.open() as f:
            return json.load(f)

    def _write_all(self, campaigns: list[dict[str, Any]]) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        fd, tmp_path = tempfile.mkstemp(dir=self.data_dir, suffix=".tmp")
        try:
            with os.fdopen(fd, "w") as f:
                json.dump(campaigns, f, indent=2)
            os.replace(tmp_path, self.campaigns_path)
        finally:
            if os.path.exists(tmp_path):
                os.unlink(tmp_path)

