"""Campaign review API.

Run from the project root:
  uv run uvicorn backend.main:app --reload --port 8010
"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from agent.memory import BrandMemoryStore
from agent.publishers import EmailPublisher, InstagramPublisher, ManualPublisher
from agent.workflow import CampaignRequest, approve_campaign, create_campaign_kit
from backend.env_config import EnvConfigStore
from backend.storage import BrandSourceStore, CampaignStore

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"

brand_store = BrandMemoryStore(DATA_DIR)
campaign_store = CampaignStore(DATA_DIR)
brand_source_store = BrandSourceStore(DATA_DIR)
env_store = EnvConfigStore(ROOT)

app = FastAPI(
    title="Social + Email Campaign Agent API",
    description="Human-reviewed campaign generation with dry-run publisher plugs.",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class CampaignCreate(BaseModel):
    campaign_goal: str
    channel: str = "instagram"
    customer_names: list[str] = []
    offer: str = ""
    due_date: str | None = None
    live_models: bool = False


class ApprovalRequest(BaseModel):
    reviewer: str = "Owner"


class PublishRequest(BaseModel):
    channel: str = "manual"


class EnvConfigUpdate(BaseModel):
    values: dict[str, str]


class TextBrandSource(BaseModel):
    title: str = "Brand notes"
    text: str


class FileBrandSource(BaseModel):
    filename: str
    content_type: str = "application/octet-stream"
    data_base64: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/env-config")
def get_env_config() -> dict[str, list[dict[str, str | bool]]]:
    return env_store.status()


@app.post("/env-config")
def save_env_config(body: EnvConfigUpdate) -> dict[str, list[dict[str, str | bool]]]:
    return env_store.save(body.values)


@app.get("/brand-memory")
def get_brand_memory() -> dict[str, Any]:
    memory = brand_store.load()
    return {
        "business_profile": memory.business_profile,
        "brand_rules": memory.brand_rules,
    }


@app.get("/brand-sources")
def list_brand_sources() -> list[dict[str, Any]]:
    return brand_source_store.list_sources()


@app.post("/brand-sources/text")
def save_text_brand_source(body: TextBrandSource) -> dict[str, Any]:
    try:
        return brand_source_store.save_text(body.title, body.text)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.post("/brand-sources/file")
def save_file_brand_source(body: FileBrandSource) -> dict[str, Any]:
    try:
        data = base64.b64decode(body.data_base64, validate=True)
        return brand_source_store.save_file(body.filename, body.content_type, data)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@app.get("/campaigns")
def list_campaigns() -> list[dict[str, Any]]:
    return campaign_store.list_campaigns()


@app.post("/campaigns")
def create_campaign(body: CampaignCreate) -> dict[str, Any]:
    campaign = create_campaign_kit(
        CampaignRequest(
            campaign_goal=body.campaign_goal,
            channel=body.channel,
            customer_names=body.customer_names,
            offer=body.offer,
            due_date=body.due_date,
        ),
        brand_store,
        live_models=body.live_models,
    )
    return campaign_store.save_campaign(campaign)


@app.post("/campaigns/{campaign_id}/approve")
def approve(campaign_id: str, body: ApprovalRequest) -> dict[str, Any]:
    try:
        campaign = campaign_store.get_campaign(campaign_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign_store.save_campaign(approve_campaign(campaign, body.reviewer))


@app.post("/campaigns/{campaign_id}/publish")
def publish(campaign_id: str, body: PublishRequest) -> dict[str, Any]:
    try:
        campaign = campaign_store.get_campaign(campaign_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Campaign not found")

    publishers = {
        "manual": ManualPublisher(),
        "instagram": InstagramPublisher(),
        "email": EmailPublisher(),
    }
    if body.channel not in publishers:
        raise HTTPException(status_code=400, detail="Unknown publisher channel")

    result = publishers[body.channel].publish(campaign)
    campaign["publisher_results"] = [*campaign.get("publisher_results", []), result]
    campaign_store.save_campaign(campaign)
    return result
