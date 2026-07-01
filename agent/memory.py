"""Persistent brand memory for the campaign agent.

Hard brand rules are loaded deterministically on every run. Longer, softer
context can be indexed separately for light RAG, but required tags and banned
claims should never depend on vector retrieval.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


DEFAULT_BRAND_RULES = {
    "required_hashtags": [],
    "fixed_tags": [],
    "brand_voice": [],
    "banned_claims": [],
    "required_disclaimers": [],
    "colors": [],
    "fonts": [],
    "design_reference_urls": [],
}

DEFAULT_BUSINESS_PROFILE = {
    "business_name": "",
    "website": "",
    "audience": "",
    "offers": [],
    "location": "",
    "social_handles": {},
}


@dataclass(frozen=True)
class BrandMemory:
    business_profile: dict[str, Any]
    brand_rules: dict[str, Any]


class BrandMemoryStore:
    """JSON-backed brand memory store."""

    def __init__(self, data_dir: Path | str):
        self.data_dir = Path(data_dir)
        self.profile_path = self.data_dir / "business_profile.json"
        self.rules_path = self.data_dir / "brand_rules.json"

    def load(self) -> BrandMemory:
        return BrandMemory(
            business_profile=self._read_json(self.profile_path, DEFAULT_BUSINESS_PROFILE),
            brand_rules=self._read_json(self.rules_path, DEFAULT_BRAND_RULES),
        )

    def save(self, memory: BrandMemory) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.profile_path.write_text(json.dumps(memory.business_profile, indent=2))
        self.rules_path.write_text(json.dumps(memory.brand_rules, indent=2))

    @staticmethod
    def _read_json(path: Path, default: dict[str, Any]) -> dict[str, Any]:
        if not path.exists():
            return dict(default)
        with path.open() as f:
            loaded = json.load(f)
        return {**default, **loaded}


def build_prompt_context(memory: BrandMemory) -> str:
    """Build deterministic context that every drafting/review prompt receives."""

    profile = memory.business_profile
    rules = memory.brand_rules
    lines = [
        "BUSINESS PROFILE",
        f"- Name: {profile.get('business_name', '')}",
        f"- Website: {profile.get('website', '')}",
        f"- Audience: {profile.get('audience', '')}",
        f"- Offers: {', '.join(profile.get('offers', []))}",
        f"- Location: {profile.get('location', '')}",
        "",
        "NON-NEGOTIABLE BRAND RULES",
        f"- Required hashtags: {', '.join(rules.get('required_hashtags', []))}",
        f"- Fixed tags: {', '.join(rules.get('fixed_tags', []))}",
        f"- Brand voice: {', '.join(rules.get('brand_voice', []))}",
        f"- Banned claims: {', '.join(rules.get('banned_claims', []))}",
        f"- Required disclaimers: {', '.join(rules.get('required_disclaimers', []))}",
        f"- Brand colors: {', '.join(rules.get('colors', []))}",
        f"- Brand fonts: {', '.join(rules.get('fonts', []))}",
        f"- Design references: {', '.join(rules.get('design_reference_urls', []))}",
    ]
    return "\n".join(lines)
