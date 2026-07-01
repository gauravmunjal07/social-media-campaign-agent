"""Campaign review API.

Run from the project root:
  uv run uvicorn backend.main:app --reload --port 8010
"""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from agent.image_generation import generate_campaign_image
from pydantic import BaseModel

from agent.live_models import propose_brand_memory_from_text
from agent.memory import BrandMemory, BrandMemoryStore
from agent.publishers import EmailPublisher, InstagramPublisher, ManualPublisher
from agent.workflow import CampaignRequest, approve_campaign, create_campaign_kit
from backend.env_config import EnvConfigStore
from backend.storage import BrandSourceStore, CampaignStore

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
GENERATED_ASSETS_DIR = DATA_DIR / "generated_assets"

load_dotenv(ROOT / ".env")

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
GENERATED_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
app.mount("/generated-assets", StaticFiles(directory=GENERATED_ASSETS_DIR), name="generated-assets")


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


class BrandMemoryProposalRequest(BaseModel):
    live_models: bool = True


class BrandMemoryUpdate(BaseModel):
    business_profile: dict[str, Any]
    brand_rules: dict[str, Any]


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


@app.post("/brand-memory/propose")
def propose_brand_memory(body: BrandMemoryProposalRequest) -> dict[str, Any]:
    source_text = brand_source_store.combined_docs_text()
    if not source_text.strip():
        raise HTTPException(status_code=400, detail="Upload or paste brand source material first")
    try:
        return propose_brand_memory_from_text(
            source_text=source_text,
            current_memory=brand_store.load(),
            live_models=body.live_models,
        )
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"Brand memory extraction failed: {error.__class__.__name__}")


@app.post("/brand-memory")
def save_brand_memory(body: BrandMemoryUpdate) -> dict[str, Any]:
    brand_store.save(BrandMemory(body.business_profile, body.brand_rules))
    return get_brand_memory()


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
        docs_dir=DATA_DIR / "brand_docs",
    )
    return campaign_store.save_campaign(campaign)


@app.post("/campaigns/{campaign_id}/approve")
def approve(campaign_id: str, body: ApprovalRequest) -> dict[str, Any]:
    try:
        campaign = campaign_store.get_campaign(campaign_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return campaign_store.save_campaign(approve_campaign(campaign, body.reviewer))


@app.post("/campaigns/{campaign_id}/generate-image")
def generate_image(campaign_id: str) -> dict[str, Any]:
    try:
        campaign = campaign_store.get_campaign(campaign_id)
    except KeyError:
        raise HTTPException(status_code=404, detail="Campaign not found")

    try:
        asset = generate_campaign_image(campaign, GENERATED_ASSETS_DIR)
    except Exception as error:
        raise HTTPException(status_code=502, detail=f"Image generation failed: {error.__class__.__name__}")

    campaign["generated_assets"] = [asset, *campaign.get("generated_assets", [])]
    campaign_store.save_campaign(campaign)
    return asset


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
