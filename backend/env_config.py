"""Local .env management for the prototype.

This is intentionally local-dev only. Values are written to the gitignored
`.env` file and returned to the UI only as masked status.
"""

from __future__ import annotations

import os
from pathlib import Path


class EnvConfigStore:
    def __init__(self, root: Path | str):
        self.root = Path(root)
        self.example_path = self.root / ".env.example"
        self.env_path = self.root / ".env"

    def status(self) -> dict[str, list[dict[str, str | bool]]]:
        return {"items": [self._item_for_key(key, values) for key in self.keys() for values in [self._load_values()]]}

    def save(self, updates: dict[str, str]) -> dict[str, list[dict[str, str | bool]]]:
        allowed = set(self.keys())
        current = self._load_values()
        for key, value in updates.items():
            if key in allowed:
                current[key] = value
                os.environ[key] = value
        self._write_values(current)
        return self.status()

    def keys(self) -> list[str]:
        if not self.example_path.exists():
            return []
        keys = []
        for raw_line in self.example_path.read_text().splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key = line.split("=", 1)[0].strip()
            if key:
                keys.append(key)
        return keys

    def _load_values(self) -> dict[str, str]:
        values = self._load_example_values()
        values = {key: os.getenv(key, values.get(key, "")) for key in self.keys()}
        if not self.env_path.exists():
            return values
        for raw_line in self.env_path.read_text().splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if key in values:
                values[key] = value.strip()
        return values

    def _load_example_values(self) -> dict[str, str]:
        values = {key: "" for key in self.keys()}
        if not self.example_path.exists():
            return values
        for raw_line in self.example_path.read_text().splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            key = key.strip()
            if key in values:
                values[key] = value.strip()
        return values

    def _write_values(self, values: dict[str, str]) -> None:
        lines = [
            "# Local secrets/config saved by the prototype UI.",
            "# This file is gitignored. Do not commit real tokens.",
            "",
        ]
        lines.extend(f"{key}={values.get(key, '')}" for key in self.keys())
        self.env_path.write_text("\n".join(lines) + "\n")

    def _item_for_key(self, key: str, values: dict[str, str]) -> dict[str, str | bool]:
        value = values.get(key, "")
        return {
            "key": key,
            "configured": bool(value),
            "value": self._mask(value),
        }

    @staticmethod
    def _mask(value: str) -> str:
        if not value:
            return ""
        if len(value) <= 4:
            return "*" * len(value)
        return f"{'*' * min(10, len(value) - 4)}{value[-4:]}"
