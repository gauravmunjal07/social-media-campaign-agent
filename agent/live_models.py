"""Live model helpers for drafting, review, and brand-memory extraction."""

from __future__ import annotations

import json
import os
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from agent.memory import DEFAULT_BRAND_RULES, DEFAULT_BUSINESS_PROFILE, BrandMemory


def openai_ready() -> bool:
    return bool(os.getenv("OPENAI_API_KEY"))


def nebius_ready() -> bool:
    return bool(os.getenv("NEBIUS_API_KEY"))


def make_openai_llm(temperature: float = 0.4) -> ChatOpenAI:
    return ChatOpenAI(
        model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
        temperature=temperature,
        timeout=45,
        max_retries=1,
    )


def make_nebius_llm(temperature: float = 0.0) -> ChatOpenAI:
    return ChatOpenAI(
        api_key=os.getenv("NEBIUS_API_KEY"),
        base_url=os.getenv("NEBIUS_BASE_URL", "https://api.studio.nebius.com/v1/"),
        model=os.getenv("NEBIUS_MODEL", "meta-llama/Meta-Llama-3.1-70B-Instruct"),
        temperature=temperature,
        timeout=45,
        max_retries=1,
    )


def invoke_json(llm: ChatOpenAI, system: str, user: str) -> dict[str, Any]:
    response = llm.invoke([SystemMessage(content=system), HumanMessage(content=user)])
    content = str(response.content).strip()
    if content.startswith("```"):
        content = content.strip("`")
        if content.lower().startswith("json"):
            content = content[4:].strip()
    return json.loads(content)


def propose_brand_memory_from_text(
    source_text: str,
    current_memory: BrandMemory,
    live_models: bool,
) -> dict[str, Any]:
    if not live_models or not openai_ready():
        return heuristic_brand_memory(source_text, current_memory)

    system = (
        "You extract structured, conservative brand memory for a small-business campaign agent. "
        "Return only valid JSON with keys business_profile, brand_rules, confidence, notes. "
        "Do not invent facts. Use empty strings or empty arrays when source material does not say."
    )
    user = json.dumps(
        {
            "schema": {
                "business_profile": DEFAULT_BUSINESS_PROFILE,
                "brand_rules": DEFAULT_BRAND_RULES,
                "confidence": "0.0 to 1.0",
                "notes": ["short explanation of uncertain or missing fields"],
            },
            "current_memory": {
                "business_profile": current_memory.business_profile,
                "brand_rules": current_memory.brand_rules,
            },
            "source_text": source_text[:14000],
        }
    )
    proposal = invoke_json(make_openai_llm(temperature=0.1), system, user)
    return normalize_brand_memory_proposal(proposal)


def draft_campaign_with_openai(
    request: dict[str, Any],
    prompt_context: str,
    retrieval_context: list[dict[str, str]],
) -> dict[str, Any]:
    system = (
        "You are a practical campaign agent for a small business owner. "
        "Create a human-review-ready campaign kit. Return only valid JSON. "
        "Respect all non-negotiable brand rules. Keep claims conservative."
    )
    user = json.dumps(
        {
            "required_json_shape": {
                "social_post": {
                    "caption": "Instagram-ready caption with CTA and required tags",
                    "hashtags": ["#tag"],
                    "fixed_tags": ["@handle"],
                    "alt_text": "clear accessibility text",
                },
                "email_drafts": [
                    {
                        "first_name": "Name",
                        "subject": "short subject with first name when available",
                        "body": "plain text email body",
                    }
                ],
                "visual_brief": {
                    "design_goal": "editable Canva design objective",
                    "canva_direction": "layout and brand direction",
                    "image_prompt": "image generation prompt with no embedded text",
                    "template_urls": [],
                },
            },
            "campaign_request": request,
            "brand_memory": prompt_context,
            "retrieved_brand_context": retrieval_context,
        }
    )
    return invoke_json(make_openai_llm(temperature=0.5), system, user)


def review_campaign_with_live_model(
    caption: str,
    email_drafts: list[dict[str, str]],
    prompt_context: str,
) -> dict[str, Any]:
    llm = make_nebius_llm() if nebius_ready() else make_openai_llm(temperature=0.0)
    provider = "nebius-live" if nebius_ready() else "openai-review"
    system = (
        "You are an independent campaign reviewer. Return only valid JSON with "
        "provider, score, passed, findings. Fail if approval should be blocked."
    )
    user = json.dumps(
        {
            "provider": provider,
            "brand_context": prompt_context,
            "social_caption": caption,
            "email_drafts": email_drafts,
            "checks": [
                "required brand tags are present",
                "one clear CTA",
                "email first-name personalization",
                "banned claims absent",
                "owner approval still required before publish/send",
            ],
        }
    )
    review = invoke_json(llm, system, user)
    return {
        "provider": str(review.get("provider") or provider),
        "score": float(review.get("score", 0.0)),
        "passed": bool(review.get("passed", False)),
        "findings": [str(item) for item in review.get("findings", [])],
    }


def heuristic_brand_memory(source_text: str, current_memory: BrandMemory) -> dict[str, Any]:
    text = source_text.strip()
    hashtags = sorted({word for word in text.split() if word.startswith("#")})
    handles = sorted({word for word in text.split() if word.startswith("@")})
    return normalize_brand_memory_proposal(
        {
            "business_profile": current_memory.business_profile,
            "brand_rules": {
                **current_memory.brand_rules,
                "required_hashtags": hashtags or current_memory.brand_rules.get("required_hashtags", []),
                "fixed_tags": handles or current_memory.brand_rules.get("fixed_tags", []),
            },
            "confidence": 0.25,
            "notes": [
                "Live model extraction was not used; only obvious hashtags and handles were detected.",
                "Review and edit this proposal before applying it to brand memory.",
            ],
        }
    )


def normalize_brand_memory_proposal(proposal: dict[str, Any]) -> dict[str, Any]:
    profile = {**DEFAULT_BUSINESS_PROFILE, **proposal.get("business_profile", {})}
    rules = {**DEFAULT_BRAND_RULES, **proposal.get("brand_rules", {})}
    for key in DEFAULT_BRAND_RULES:
        if not isinstance(rules.get(key), list):
            rules[key] = []
    if not isinstance(profile.get("social_handles"), dict):
        profile["social_handles"] = {}
    return {
        "business_profile": profile,
        "brand_rules": rules,
        "confidence": float(proposal.get("confidence", 0.0)),
        "notes": [str(item) for item in proposal.get("notes", [])],
    }
