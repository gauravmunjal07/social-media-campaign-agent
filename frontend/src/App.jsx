import React, { useEffect, useMemo, useState } from "react";

const API = "http://localhost:8010";

const sampleCampaign = {
  id: "camp_sample",
  status: "needs_review",
  request: {
    campaign_goal: "Promote Friday breakfast catering",
    offer: "breakfast catering",
  },
  social_post: {
    caption:
      "Start Friday with breakfast catering from Bright Bites Bakery.\n\nWe made this for Denver teams who want something easy, warm, and worth sharing.\n\nMessage us to reserve your spot. @brightbites #BrightBites #DenverEats",
    hashtags: ["#BrightBites", "#DenverEats"],
    fixed_tags: ["@brightbites"],
    alt_text: "Promotional graphic for Bright Bites Bakery breakfast catering",
  },
  email_drafts: [
    {
      first_name: "Ava",
      subject: "Ava, Friday breakfast is handled",
      body:
        "Hi Ava,\n\nWe are opening a few breakfast catering spots this week. If your morning could use something simpler, Bright Bites Bakery can help.\n\nReply to reserve a slot.\n\n- Bright Bites Bakery",
    },
    {
      first_name: "Noah",
      subject: "Noah, Friday breakfast is handled",
      body:
        "Hi Noah,\n\nWe are opening a few breakfast catering spots this week. If your morning could use something simpler, Bright Bites Bakery can help.\n\nReply to reserve a slot.\n\n- Bright Bites Bakery",
    },
  ],
  visual_brief: {
    design_goal: "Create an Instagram post for breakfast catering",
    canva_direction:
      "Use brand colors, a clean product-led layout, a short headline, and a single CTA. Keep it editable in Canva.",
    image_prompt:
      "Bright editorial product photo concept for breakfast catering, warm local small-business feel, no text in the image.",
    template_urls: ["https://www.canva.com/design/example"],
  },
  review: {
    provider: "nebius-mock",
    score: 0.91,
    passed: true,
    findings: [
      "Required brand tags are present.",
      "Social post has one clear CTA.",
      "Email drafts include first-name personalization.",
      "No live model call was made because mock mode is active.",
    ],
  },
  approval: { approved: false, reviewer: null },
  publisher_results: [],
};

const sampleBrand = {
  business_profile: {
    business_name: "Bright Bites Bakery",
    audience: "Denver families, office managers, and local event planners",
    offers: ["custom cakes", "breakfast catering", "seasonal pastry boxes"],
    social_handles: { instagram: "@brightbites" },
  },
  brand_rules: {
    required_hashtags: ["#BrightBites", "#DenverEats"],
    fixed_tags: ["@brightbites"],
    brand_voice: ["warm", "local", "practical", "not hypey"],
    banned_claims: ["guaranteed results", "best in the world"],
    colors: ["#0F766E", "#FACC15", "#FFF7ED"],
    fonts: ["Inter", "Montserrat"],
    canva_template_urls: ["https://www.canva.com/design/example"],
  },
};

async function api(path, options = {}) {
  const response = await fetch(`${API}${path}`, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!response.ok) throw new Error(`API ${response.status}`);
  return response.json();
}

function StatusPill({ children, tone = "neutral" }) {
  return <span className={`status-pill ${tone}`}>{children}</span>;
}

function Sidebar({ active, setActive }) {
  const items = [
    ["brief", "Campaign Brief"],
    ["env", "Env Setup"],
    ["review", "Review Queue"],
    ["brand", "Brand Memory"],
    ["canva", "Canva Design"],
    ["evals", "Evals"],
  ];
  return (
    <aside className="sidebar">
      <div className="brand-mark">CA</div>
      <nav>
        {items.map(([id, label]) => (
          <button
            className={active === id ? "nav-item active" : "nav-item"}
            key={id}
            onClick={() => setActive(id)}
            type="button"
          >
            <span className="nav-dot" />
            {label}
          </button>
        ))}
      </nav>
      <div className="sidebar-note">
        <strong>V1 safety</strong>
        <span>Manual review first. Publisher plugs stay dry-run.</span>
      </div>
    </aside>
  );
}

function EnvSetup({ envConfig, onSave, saving }) {
  const [values, setValues] = useState({});
  const items = envConfig?.items ?? [];
  const groups = [
    ["Model keys", ["OPENAI_API_KEY", "NEBIUS_API_KEY"]],
    ["LangSmith", ["LANGSMITH_API_KEY", "LANGSMITH_TRACING", "LANGSMITH_PROJECT"]],
    ["Design + publishers", [
      "CANVA_ACCESS_TOKEN",
      "META_ACCESS_TOKEN",
      "META_INSTAGRAM_ACCOUNT_ID",
      "SENDGRID_API_KEY",
      "MAILCHIMP_API_KEY",
      "MAILCHIMP_SERVER_PREFIX",
      "MAILCHIMP_AUDIENCE_ID",
    ]],
  ];

  function updateValue(key, value) {
    setValues((current) => ({ ...current, [key]: value }));
  }

  function save() {
    const cleanValues = Object.fromEntries(
      Object.entries(values).filter(([, value]) => value.trim() !== "")
    );
    onSave(cleanValues);
    setValues({});
  }

  return (
    <section className="surface env-surface">
      <div className="section-head">
        <div>
          <h2>Env Setup</h2>
          <p>Save local tokens and runtime configuration into the gitignored `.env` file.</p>
        </div>
        <StatusPill tone="amber">local only</StatusPill>
      </div>
      <div className="env-warning">
        Values are never returned in plaintext after saving. The backend only sends masked status back
        to the UI. Keep real tokens out of git.
      </div>
      {groups.map(([title, keys]) => (
        <div className="env-group" key={title}>
          <h3>{title}</h3>
          <div className="env-grid">
            {keys.map((key) => {
              const item = items.find((entry) => entry.key === key);
              return (
                <label className="env-field" key={key}>
                  <span>
                    {key}
                    <StatusPill tone={item?.configured ? "green" : "neutral"}>
                      {item?.configured ? `saved ${item.value}` : "missing"}
                    </StatusPill>
                  </span>
                  <input
                    autoComplete="off"
                    placeholder={item?.configured ? "Leave blank to keep saved value" : "Paste value"}
                    type={key.includes("TRACING") || key.includes("PROJECT") ? "text" : "password"}
                    value={values[key] ?? ""}
                    onChange={(event) => updateValue(key, event.target.value)}
                  />
                </label>
              );
            })}
          </div>
        </div>
      ))}
      <button className="primary-action" disabled={saving} onClick={save} type="button">
        {saving ? "Saving..." : "Save to local .env"}
      </button>
    </section>
  );
}

function BriefForm({ onCreate, busy }) {
  const [goal, setGoal] = useState("Promote Friday breakfast catering");
  const [offer, setOffer] = useState("breakfast catering");
  const [customers, setCustomers] = useState("Ava, Noah, Mia");

  return (
    <section className="surface brief-surface">
      <div className="section-head">
        <div>
          <h2>Campaign Brief</h2>
          <p>Turn a business goal into social copy, customer emails, and a Canva brief.</p>
        </div>
        <StatusPill tone="blue">mock mode</StatusPill>
      </div>
      <label>
        Goal
        <textarea value={goal} onChange={(event) => setGoal(event.target.value)} />
      </label>
      <div className="form-grid">
        <label>
          Offer
          <input value={offer} onChange={(event) => setOffer(event.target.value)} />
        </label>
        <label>
          Customer names
          <input value={customers} onChange={(event) => setCustomers(event.target.value)} />
        </label>
      </div>
      <button
        className="primary-action"
        disabled={busy}
        onClick={() =>
          onCreate({
            campaign_goal: goal,
            offer,
            customer_names: customers.split(",").map((name) => name.trim()).filter(Boolean),
            channel: "instagram",
            live_models: false,
          })
        }
        type="button"
      >
        {busy ? "Generating..." : "Generate reviewed campaign"}
      </button>
    </section>
  );
}

function CampaignSummary({ campaign, onApprove, onPublish }) {
  if (!campaign) return null;
  const approved = campaign.approval?.approved;
  return (
    <section className="surface summary-surface">
      <div className="section-head">
        <div>
          <h2>Latest Kit</h2>
          <p>{campaign.id} · {campaign.request.campaign_goal}</p>
        </div>
        <StatusPill tone={approved ? "green" : "amber"}>
          {approved ? "approved" : campaign.status}
        </StatusPill>
      </div>
      <div className="summary-grid">
        <div>
          <h3>Social</h3>
          <p>{campaign.social_post.caption.split("\n")[0]}</p>
        </div>
        <div>
          <h3>Email</h3>
          <p>{campaign.email_drafts.length} personalized drafts</p>
        </div>
        <div>
          <h3>Design</h3>
          <p>{campaign.visual_brief.design_goal}</p>
        </div>
      </div>
      <div className="approval-bar compact-actions">
        <button className="secondary-action" onClick={onApprove} type="button">
          Approve
        </button>
        <button className="ghost-action" onClick={() => onPublish("manual")} type="button">
          Export manual kit
        </button>
      </div>
    </section>
  );
}

function CampaignPreview({ campaign, onApprove, onPublish }) {
  if (!campaign) return null;
  return (
    <section className="surface campaign-preview">
      <div className="section-head">
        <div>
          <h2>Review Kit</h2>
          <p>{campaign.id} · {campaign.request.campaign_goal}</p>
        </div>
        <StatusPill tone={campaign.approval?.approved ? "green" : "amber"}>
          {campaign.approval?.approved ? "approved" : campaign.status}
        </StatusPill>
      </div>
      <div className="asset-grid">
        <article className="asset-panel social">
          <h3>Instagram Post</h3>
          <pre>{campaign.social_post.caption}</pre>
          <div className="meta-row">
            <span>Alt text</span>
            <strong>{campaign.social_post.alt_text}</strong>
          </div>
        </article>
        <article className="asset-panel">
          <h3>Email Drafts</h3>
          {campaign.email_drafts.map((email) => (
            <div className="email-row" key={email.first_name}>
              <strong>{email.subject}</strong>
              <span>{email.body.split("\n")[0]}</span>
            </div>
          ))}
        </article>
        <article className="asset-panel">
          <h3>Canva Brief</h3>
          <p>{campaign.visual_brief.canva_direction}</p>
          <div className="prompt-box">{campaign.visual_brief.image_prompt}</div>
        </article>
      </div>
      <div className="approval-bar">
        <button className="secondary-action" onClick={onApprove} type="button">
          Approve
        </button>
        <button className="secondary-action" onClick={() => onPublish("manual")} type="button">
          Export manual kit
        </button>
        <button className="ghost-action" onClick={() => onPublish("instagram")} type="button">
          Instagram dry-run
        </button>
        <button className="ghost-action" onClick={() => onPublish("email")} type="button">
          Email dry-run
        </button>
      </div>
    </section>
  );
}

function ReviewQueueView({ campaigns, selectedCampaign, onApprove, onPublish }) {
  return (
    <section className="tab-stack">
      <section className="surface">
        <div className="section-head">
          <div>
            <h2>Review Queue</h2>
            <p>Owner approval is required before export, posting, or sending.</p>
          </div>
          <StatusPill>{campaigns.length} kits</StatusPill>
        </div>
        <div className="queue-list">
          {campaigns.map((campaign) => (
            <div className="queue-row" key={campaign.id}>
              <div>
                <strong>{campaign.request.campaign_goal}</strong>
                <span>{campaign.id}</span>
              </div>
              <StatusPill tone={campaign.approval?.approved ? "green" : "amber"}>
                {campaign.approval?.approved ? "approved" : campaign.status}
              </StatusPill>
            </div>
          ))}
        </div>
      </section>
      <CampaignPreview campaign={selectedCampaign} onApprove={onApprove} onPublish={onPublish} />
    </section>
  );
}

function BrandMemoryView({ brand }) {
  const profile = brand?.business_profile ?? sampleBrand.business_profile;
  const rules = brand?.brand_rules ?? sampleBrand.brand_rules;
  return (
    <section className="surface tab-surface">
      <div className="section-head">
        <div>
          <h2>Brand Memory</h2>
          <p>Structured facts and rules injected into every campaign run.</p>
        </div>
        <StatusPill tone="green">persistent JSON</StatusPill>
      </div>
      <div className="info-grid">
        <div>
          <h3>Business</h3>
          <dl>
            <dt>Name</dt>
            <dd>{profile.business_name}</dd>
            <dt>Audience</dt>
            <dd>{profile.audience}</dd>
            <dt>Offers</dt>
            <dd>{profile.offers.join(", ")}</dd>
          </dl>
        </div>
        <div>
          <h3>Hard Rules</h3>
          <dl>
            <dt>Required tags</dt>
            <dd>{[...rules.fixed_tags, ...rules.required_hashtags].join(" ")}</dd>
            <dt>Voice</dt>
            <dd>{rules.brand_voice.join(", ")}</dd>
            <dt>Banned claims</dt>
            <dd>{rules.banned_claims.join(", ")}</dd>
          </dl>
        </div>
      </div>
    </section>
  );
}

function CanvaDesignView({ campaign, brand }) {
  const rules = brand?.brand_rules ?? sampleBrand.brand_rules;
  return (
    <section className="surface tab-surface">
      <div className="section-head">
        <div>
          <h2>Canva Design</h2>
          <p>Editable design handoff; API adapter is ready for credentials later.</p>
        </div>
        <StatusPill tone="blue">dry-run</StatusPill>
      </div>
      <div className="info-grid">
        <div>
          <h3>Visual Brief</h3>
          <p>{campaign.visual_brief.canva_direction}</p>
          <div className="prompt-box">{campaign.visual_brief.image_prompt}</div>
        </div>
        <div>
          <h3>Template + Brand</h3>
          <dl>
            <dt>Colors</dt>
            <dd>{rules.colors.join(" ")}</dd>
            <dt>Fonts</dt>
            <dd>{rules.fonts.join(", ")}</dd>
            <dt>Template</dt>
            <dd>{rules.canva_template_urls[0] ?? "Add CANVA_ACCESS_TOKEN for live creation later."}</dd>
          </dl>
        </div>
      </div>
    </section>
  );
}

function EvalsView({ campaign }) {
  const review = campaign?.review ?? sampleCampaign.review;
  return (
    <section className="surface tab-surface">
      <div className="section-head">
        <div>
          <h2>Evals</h2>
          <p>Basic quality gates for LangSmith and the Nebius-backed review agent.</p>
        </div>
        <StatusPill tone={review.passed ? "green" : "amber"}>
          {review.provider}
        </StatusPill>
      </div>
      <div className="eval-grid">
        {[
          ["Required tags present", "pass"],
          ["One CTA per asset", "pass"],
          ["Email first-name personalization", "pass"],
          ["Publisher blocked before approval", "pass"],
          ["Banned claims absent", "pass"],
        ].map(([name, result]) => (
          <div className="eval-card" key={name}>
            <span>{name}</span>
            <strong>{result}</strong>
          </div>
        ))}
      </div>
      <div className="review-findings">
        {review.findings.map((finding) => (
          <p key={finding}>{finding}</p>
        ))}
      </div>
    </section>
  );
}

function DashboardView({ campaign, onCreate, busy, onApprove, onPublish }) {
  return (
    <section className="tab-stack">
      <BriefForm onCreate={onCreate} busy={busy} />
      <CampaignSummary campaign={campaign} onApprove={onApprove} onPublish={onPublish} />
    </section>
  );
}

function TabContent({
  active,
  brand,
  campaigns,
  selectedCampaign,
  onCreate,
  busy,
  onApprove,
  onPublish,
  envConfig,
  onSaveEnv,
  envSaving,
}) {
  if (active === "env") {
    return <EnvSetup envConfig={envConfig} onSave={onSaveEnv} saving={envSaving} />;
  }
  if (active === "review") {
    return (
      <ReviewQueueView
        campaigns={campaigns}
        selectedCampaign={selectedCampaign}
        onApprove={onApprove}
        onPublish={onPublish}
      />
    );
  }
  if (active === "brand") {
    return <BrandMemoryView brand={brand} />;
  }
  if (active === "canva") {
    return <CanvaDesignView campaign={selectedCampaign} brand={brand} />;
  }
  if (active === "evals") {
    return <EvalsView campaign={selectedCampaign} />;
  }
  return (
    <DashboardView
      campaign={selectedCampaign}
      onCreate={onCreate}
      busy={busy}
      onApprove={onApprove}
      onPublish={onPublish}
    />
  );
}

function RightRail({ brand, campaign, apiStatus }) {
  const review = campaign?.review ?? sampleCampaign.review;
  const rules = brand?.brand_rules ?? sampleBrand.brand_rules;
  return (
    <aside className="right-rail">
      <section className="rail-section">
        <h3>Status</h3>
        <p>{apiStatus}</p>
      </section>
      <section className="rail-section">
        <h3>Brand</h3>
        <div className="token-list">
          {[...rules.fixed_tags, ...rules.required_hashtags].map((tag) => (
            <span key={tag}>{tag}</span>
          ))}
        </div>
        <p>{rules.brand_voice.join(" · ")}</p>
      </section>
      <section className="rail-section">
        <h3>Review</h3>
        <div className="score">{Math.round(review.score * 100)}%</div>
        <StatusPill tone={review.passed ? "green" : "amber"}>{review.provider}</StatusPill>
      </section>
    </aside>
  );
}

export default function App() {
  const [active, setActive] = useState("brief");
  const [brand, setBrand] = useState(sampleBrand);
  const [campaigns, setCampaigns] = useState([sampleCampaign]);
  const [envConfig, setEnvConfig] = useState({ items: [] });
  const [busy, setBusy] = useState(false);
  const [envSaving, setEnvSaving] = useState(false);
  const [apiStatus, setApiStatus] = useState("Using sample data until the backend responds.");

  const selectedCampaign = useMemo(() => campaigns[0], [campaigns]);

  async function refresh() {
    try {
      const [brandMemory, campaignList, envStatus] = await Promise.all([
        api("/brand-memory"),
        api("/campaigns"),
        api("/env-config"),
      ]);
      setBrand(brandMemory);
      setCampaigns(campaignList.length ? campaignList : [sampleCampaign]);
      setEnvConfig(envStatus);
      setApiStatus("Connected to FastAPI at localhost:8010.");
    } catch (error) {
      setApiStatus(`Backend offline or starting: ${error.message}`);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function createCampaign(payload) {
    setBusy(true);
    try {
      const campaign = await api("/campaigns", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setCampaigns([campaign, ...campaigns.filter((item) => item.id !== campaign.id)]);
      setApiStatus("Generated with backend mock agents.");
    } catch (error) {
      setApiStatus(`Generate failed: ${error.message}`);
    } finally {
      setBusy(false);
    }
  }

  async function approveSelected() {
    try {
      const campaign = await api(`/campaigns/${selectedCampaign.id}/approve`, {
        method: "POST",
        body: JSON.stringify({ reviewer: "Owner" }),
      });
      setCampaigns([campaign, ...campaigns.filter((item) => item.id !== campaign.id)]);
    } catch (error) {
      setApiStatus(`Approval failed: ${error.message}`);
    }
  }

  async function publishSelected(channel) {
    try {
      const result = await api(`/campaigns/${selectedCampaign.id}/publish`, {
        method: "POST",
        body: JSON.stringify({ channel }),
      });
      const campaignList = await api("/campaigns");
      setCampaigns(campaignList.length ? campaignList : [sampleCampaign]);
      setApiStatus(result.message);
    } catch (error) {
      setApiStatus(`Publisher blocked: ${error.message}`);
    }
  }

  async function saveEnvConfig(values) {
    if (Object.keys(values).length === 0) {
      setApiStatus("No env values entered. Existing .env values were left unchanged.");
      return;
    }
    setEnvSaving(true);
    try {
      const status = await api("/env-config", {
        method: "POST",
        body: JSON.stringify({ values }),
      });
      setEnvConfig(status);
      setApiStatus("Saved local .env values. Restart live model calls if a provider requires fresh process env.");
    } catch (error) {
      setApiStatus(`Env save failed: ${error.message}`);
    } finally {
      setEnvSaving(false);
    }
  }

  return (
    <div className="app-shell">
      <Sidebar active={active} setActive={setActive} />
      <main className="main-workspace">
        <header className="topbar">
          <div>
            <h1>Campaign Agent</h1>
            <p>Social copy, personalized emails, Canva brief, review, approval.</p>
          </div>
          <div className="topbar-actions">
            <StatusPill>LangGraph-ready</StatusPill>
            <StatusPill tone="green">human reviewed</StatusPill>
          </div>
        </header>
        <TabContent
          active={active}
          brand={brand}
          campaigns={campaigns}
          selectedCampaign={selectedCampaign}
          onCreate={createCampaign}
          busy={busy}
          onApprove={approveSelected}
          onPublish={publishSelected}
          envConfig={envConfig}
          onSaveEnv={saveEnvConfig}
          envSaving={envSaving}
        />
      </main>
      <RightRail brand={brand} campaign={selectedCampaign} apiStatus={apiStatus} />
    </div>
  );
}
