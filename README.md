# Social + Email Campaign Agent

A lightweight Week 3 project that helps a small business owner create a human-reviewed campaign package: Instagram-ready post copy, personalized customer emails, generated visual assets, automated review notes, and dry-run publisher plugs.

The app is intentionally safe: it can draft, review, save, and export. It cannot post or send until a human approves, and v1 keeps Instagram/email integrations in dry-run mode.

![Dashboard concept](assets/design-reference/campaign-agent-dashboard-concept.png)

## What It Demonstrates

- **Agentic workflow:** LangGraph-style orchestration, state, tool use, review, and human approval.
- **Persistent memory:** structured JSON brand memory that survives restarts.
- **Light RAG:** optional retrieval from longer brand docs and past campaign notes.
- **Skills:** reusable procedural instructions for Instagram, email, visual design briefs, and review.
- **MCP layer:** intent-oriented tools over the local app.
- **Observability:** LangSmith-ready tracing/eval hooks.
- **Nebius Token Factory:** used as the independent review-agent provider when configured.

## AI Tech Stack

| Layer | Choice | Purpose |
| --- | --- | --- |
| Workflow | LangGraph | Orchestrates campaign state, branches, review, and approval. |
| Agent helpers | LangChain / `create_agent` ready | Specialist agents for social, email, visual brief, and review. |
| Review model | Nebius Token Factory | Independent review/eval model call. Mocked unless `NEBIUS_API_KEY` is set. |
| Drafting model | OpenAI-compatible provider | Optional live drafting model; mock mode works without keys. |
| Image generation | OpenAI Images | Generates local PNG assets from the visual design prompt. |
| Observability | LangSmith | Traces and basic evals. |
| Backend | FastAPI | JSON-backed app API. |
| Frontend | React + Vite | Owner review workspace. |
| MCP | FastMCP | Intent tools for AI clients. |
| Design | Visual design handoff | LLM-generated design direction and image prompts for any design tool. |

## Project Layout

```text
.
├── agent/                       # Campaign memory, workflow, publishers, retrieval
├── backend/                     # FastAPI app and JSON campaign store
├── data/                        # Persistent brand memory, customers, campaigns, docs
├── frontend/                    # React owner review app
├── mcp_server/                  # FastMCP intent layer
├── notebooks/                   # Visual notebook walkthrough
├── skills/                      # Procedural memory for specialist agents
├── tests/                       # Unit tests
├── .env.example                 # Keys and live-mode switches
└── README.md
```

## Setup

```bash
uv sync
cp .env.example .env
```

The project runs in mock mode without API keys. Add tokens later when you want live model/provider calls:

- `OPENAI_API_KEY`, optional `OPENAI_MODEL`, optional `OPENAI_IMAGE_MODEL`, and optional `OPENAI_IMAGE_SIZE` for live drafting, brand-memory extraction, and image generation.
- `NEBIUS_API_KEY`, optional `NEBIUS_BASE_URL`, and optional `NEBIUS_MODEL` for the independent review agent.
- `LANGSMITH_API_KEY`, `LANGSMITH_TRACING=true`, `LANGSMITH_PROJECT=social-media-agent` for tracing.
- Future plugs: Meta/Instagram, SendGrid, or Mailchimp credentials.

You can add these values two ways:

1. Copy `.env.example` to `.env` and edit it manually.
2. Open the app, go to **Env Setup**, paste values, and save. The backend writes them to the local gitignored `.env` file and returns only masked status to the UI.

## Run Backend

```bash
uv run uvicorn backend.main:app --reload --port 8010
```

API docs: http://localhost:8010/docs

## Run Frontend

```bash
cd frontend
npm install
npm run dev
```

Frontend: http://localhost:5174

## Run Tests

```bash
python3 -m unittest discover tests
```

## Brand Intake

Use the **Brand Intake** tab when you do not already have structured JSON memory.

- Paste raw brand notes, campaign instructions, tags, FAQs, testimonials, or product details.
- Upload `.pdf`, `.txt`, or `.md` source files.
- Originals are saved in `data/brand_sources/`.
- Normalized retrieval docs are saved in `data/brand_docs/`.
- Text and Markdown are ready for light RAG immediately.
- Text-based PDFs are extracted locally with `pypdf` and normalized into retrieval docs.
- Scanned/image-only PDFs are stored, but need OCR or pasted text.

Hard rules still belong in approved structured memory: required tags, banned claims, disclaimers, brand colors, fonts, and approval policy.

Use **Extract brand memory** to create an LLM-assisted proposal from uploaded sources, then **Apply to Brand Memory** after owner review.

## Notebook

Open:

```text
notebooks/social_email_campaign_agent.ipynb
```

The notebook explains:

- the one-liner and agent framework
- LangGraph orchestration
- tools, resources, prompts, state, memory, and skills
- where MCP fits
- how Nebius review and LangSmith evals fit
- why structured memory and light RAG are separate

## V1 Safety Rules

- Structured brand rules are always injected; vector retrieval is never the only source for required tags or banned claims.
- Live drafting and brand-memory extraction use OpenAI when configured.
- The Nebius review agent runs when configured; otherwise the review path falls back safely.
- The owner must approve before any publish/send plug can run.
- Instagram and email adapters are dry-run in v1.
- Visual design output is a provider-neutral handoff, not an external design API integration.
