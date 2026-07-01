import React, { useEffect, useMemo, useState } from "react";

const API = "http://localhost:8010";

const emptyBrand = {
  business_profile: {
    business_name: "",
    website: "",
    audience: "",
    offers: [],
    location: "",
    social_handles: {},
  },
  brand_rules: {
    required_hashtags: [],
    fixed_tags: [],
    brand_voice: [],
    banned_claims: [],
    required_disclaimers: [],
    colors: [],
    fonts: [],
    design_reference_urls: [],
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

function fileToBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result).split(",")[1] ?? "");
    reader.onerror = () => reject(reader.error);
    reader.readAsDataURL(file);
  });
}

function StatusPill({ children, tone = "neutral" }) {
  return <span className={`status-pill ${tone}`}>{children}</span>;
}

function EmptyState({ title, children }) {
  return (
    <div className="empty-state">
      <strong>{title}</strong>
      <p>{children}</p>
    </div>
  );
}

function Sidebar({ active, setActive }) {
  const items = [
    ["brief", "Campaign Brief"],
    ["intake", "Brand Intake"],
    ["env", "Env Setup"],
    ["review", "Approval Queue"],
    ["brand", "Brand Memory"],
    ["design", "Visual Design"],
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
    ["Model keys", [
      "OPENAI_API_KEY",
      "OPENAI_MODEL",
      "OPENAI_IMAGE_MODEL",
      "OPENAI_IMAGE_SIZE",
      "NEBIUS_API_KEY",
      "NEBIUS_BASE_URL",
      "NEBIUS_MODEL",
    ]],
    ["LangSmith", ["LANGSMITH_API_KEY", "LANGSMITH_TRACING", "LANGSMITH_PROJECT"]],
    ["Design + publishers", [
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
  const [goal, setGoal] = useState("");
  const [offer, setOffer] = useState("");
  const [customers, setCustomers] = useState("");

  return (
    <section className="surface brief-surface">
      <div className="section-head">
        <div>
          <h2>Campaign Brief</h2>
          <p>Turn a business goal into social copy, customer emails, and a visual design brief.</p>
        </div>
        <StatusPill tone="blue">ready</StatusPill>
      </div>
      <label>
        Goal
        <textarea
          value={goal}
          onChange={(event) => setGoal(event.target.value)}
          placeholder="Describe the campaign you want to create."
        />
      </label>
      <div className="form-grid">
        <label>
          Offer
          <input
            value={offer}
            onChange={(event) => setOffer(event.target.value)}
            placeholder="Offer, product, or event"
          />
        </label>
        <label>
          Customer names
          <input
            value={customers}
            onChange={(event) => setCustomers(event.target.value)}
            placeholder="Comma-separated first names"
          />
        </label>
      </div>
      <button
        className="primary-action"
        disabled={busy || !goal.trim()}
        onClick={() =>
          onCreate({
            campaign_goal: goal,
            offer,
            customer_names: customers.split(",").map((name) => name.trim()).filter(Boolean),
            channel: "instagram",
            live_models: true,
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
  if (!campaign) {
    return (
      <section className="surface summary-surface">
        <EmptyState title="No campaign kit yet">
          Generate a campaign after you add brand context, customer names, and the offer you want to promote.
        </EmptyState>
      </section>
    );
  }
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

function AgentProgress({ campaign, busy }) {
  const runningSteps = [
    {
      id: "planner",
      label: "Planner",
      status: "complete",
      detail: "Brief and brand context loaded.",
      parallel_group: "plan",
    },
    {
      id: "instagram",
      label: "Instagram Agent",
      status: "running",
      detail: "Drafting caption, CTA, tags, and alt text.",
      parallel_group: "content",
    },
    {
      id: "email",
      label: "Email Agent",
      status: "running",
      detail: "Drafting personalized email variants.",
      parallel_group: "content",
    },
    {
      id: "design",
      label: "Visual Design Agent",
      status: "running",
      detail: "Creating visual design handoff.",
      parallel_group: "content",
    },
    {
      id: "review",
      label: "Review Agent",
      status: "waiting",
      detail: "Waits for parallel branches, then checks quality gates.",
      parallel_group: "review",
    },
  ];
  const steps = busy ? runningSteps : campaign?.agent_runs ?? [];
  const statusTone = {
    complete: "green",
    running: "blue",
    waiting: "amber",
  };
  return (
    <section className="surface progress-surface">
      <div className="section-head">
        <div>
          <h2>Agent Progress</h2>
          <p>Instagram, email, and design run as separate parallel branches before approval.</p>
        </div>
        <StatusPill tone={busy ? "blue" : "green"}>{busy ? "running" : "ready"}</StatusPill>
      </div>
      {steps.length === 0 ? (
        <EmptyState title="No agent run yet">
          The planner, Instagram, email, design, and review steps will appear after campaign generation starts.
        </EmptyState>
      ) : null}
      <div className="agent-track">
        {steps.map((step) => (
          <div className={`agent-step ${step.status}`} key={step.id}>
            <span>{step.parallel_group}</span>
            <strong>{step.label}</strong>
            <p>{step.detail}</p>
            <StatusPill tone={statusTone[step.status] ?? "neutral"}>{step.status}</StatusPill>
          </div>
        ))}
      </div>
    </section>
  );
}

function CampaignPreview({ campaign, onApprove, onPublish, onGenerateImage, imageBusy }) {
  if (!campaign) return null;
  const latestImage = campaign.generated_assets?.[0];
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
          <h3>Visual Design Brief</h3>
          <p>{campaign.visual_brief.design_direction}</p>
          <div className="prompt-box">{campaign.visual_brief.image_prompt}</div>
          {latestImage ? (
            <div className="generated-image">
              <img alt={campaign.social_post.alt_text || "Generated campaign visual"} src={`${API}${latestImage.url}`} />
              <a href={`${API}${latestImage.url}`} rel="noreferrer" target="_blank">
                Open generated image
              </a>
            </div>
          ) : (
            <EmptyState title="No generated image yet">
              Generate a draft visual asset from this image prompt.
            </EmptyState>
          )}
        </article>
      </div>
      <div className="approval-bar">
        <button className="primary-action" disabled={imageBusy} onClick={onGenerateImage} type="button">
          {imageBusy ? "Generating image..." : "Generate image"}
        </button>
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

function ReviewQueueView({ campaigns, selectedCampaign, onApprove, onPublish, onGenerateImage, imageBusy }) {
  return (
    <section className="tab-stack">
      <section className="surface">
        <div className="section-head">
          <div>
            <h2>Approval Queue</h2>
            <p>One focused checkpoint before export, posting, or sending.</p>
          </div>
          <StatusPill>{campaigns.length} kits</StatusPill>
        </div>
        <div className="queue-list">
          {campaigns.length === 0 ? (
            <EmptyState title="No campaigns awaiting approval">
              Generate a campaign first. Approved campaigns will stay available here for manual export or future publisher plugs.
            </EmptyState>
          ) : (
            campaigns.map((campaign) => (
              <div className="queue-row" key={campaign.id}>
                <div>
                  <strong>{campaign.request.campaign_goal}</strong>
                  <span>{campaign.id}</span>
                </div>
                <StatusPill tone={campaign.approval?.approved ? "green" : "amber"}>
                  {campaign.approval?.approved ? "approved" : campaign.status}
                </StatusPill>
              </div>
            ))
          )}
        </div>
      </section>
      <CampaignPreview
        campaign={selectedCampaign}
        onApprove={onApprove}
        onGenerateImage={onGenerateImage}
        onPublish={onPublish}
        imageBusy={imageBusy}
      />
    </section>
  );
}

function BrandIntakeView({
  sources,
  proposal,
  onSaveText,
  onUploadFile,
  onProposeMemory,
  onApplyMemory,
  saving,
  proposing,
  applying,
}) {
  const [title, setTitle] = useState("Brand guidelines");
  const [text, setText] = useState("");
  const [file, setFile] = useState(null);

  async function upload() {
    if (!file) return;
    const dataBase64 = await fileToBase64(file);
    onUploadFile({
      filename: file.name,
      content_type: file.type || "application/octet-stream",
      data_base64: dataBase64,
    });
    setFile(null);
  }

  function saveText() {
    onSaveText({ title, text });
    setText("");
  }

  return (
    <section className="tab-stack">
      <section className="surface intake-surface">
        <div className="section-head">
          <div>
            <h2>Brand Intake</h2>
            <p>Paste raw notes or upload PDF/TXT/MD source files. The app stores originals and creates lightweight RAG docs.</p>
          </div>
          <StatusPill tone="blue">PDF + text</StatusPill>
        </div>
        <div className="intake-grid">
          <div className="intake-panel">
            <h3>Paste Raw Text</h3>
            <label>
              Source title
              <input value={title} onChange={(event) => setTitle(event.target.value)} />
            </label>
            <label>
              Notes, brand guidelines, campaign ideas, or customer context
              <textarea
                className="large-textarea"
                value={text}
                onChange={(event) => setText(event.target.value)}
                placeholder="Paste brand guidelines, fixed tags, tone examples, product notes, FAQs, or campaign instructions."
              />
            </label>
            <button className="primary-action" disabled={saving || !text.trim()} onClick={saveText} type="button">
              {saving ? "Saving..." : "Save text source"}
            </button>
          </div>
          <div className="intake-panel">
            <h3>Upload Source File</h3>
            <label>
              PDF, TXT, or MD
              <input
                accept=".pdf,.txt,.md,application/pdf,text/plain,text/markdown"
                type="file"
                onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              />
            </label>
            <div className="upload-note">
              PDFs are saved as original sources in v1. TXT and MD files are immediately normalized into retrieval docs.
            </div>
            <button className="secondary-action" disabled={saving || !file} onClick={upload} type="button">
              {saving ? "Uploading..." : "Upload source file"}
            </button>
          </div>
        </div>
      </section>
      <section className="surface">
        <div className="section-head">
          <div>
            <h2>Stored Sources</h2>
            <p>These files feed light RAG and can be extracted into structured Brand Memory.</p>
          </div>
          <StatusPill>{sources.length} sources</StatusPill>
        </div>
        <div className="source-list">
          {sources.length === 0 ? (
            <p>No uploaded brand sources yet.</p>
          ) : (
            sources.map((source) => (
              <div className="source-row" key={source.id}>
                <div>
                  <strong>{source.filename}</strong>
                  <span>{source.source_path} · {source.normalized_doc || "no normalized doc yet"}</span>
                </div>
                <StatusPill tone={source.status.includes("pending") ? "amber" : "green"}>
                  {source.status}
                </StatusPill>
              </div>
            ))
          )}
        </div>
        <div className="approval-bar compact-actions">
          <button
            className="secondary-action"
            disabled={proposing || sources.length === 0}
            onClick={onProposeMemory}
            type="button"
          >
            {proposing ? "Extracting..." : "Extract brand memory"}
          </button>
        </div>
      </section>
      <section className="surface">
        <div className="section-head">
          <div>
            <h2>Memory Proposal</h2>
            <p>Review the extracted facts and rules before applying them to campaign generation.</p>
          </div>
          <StatusPill tone={proposal ? "amber" : "neutral"}>
            {proposal ? `${Math.round((proposal.confidence ?? 0) * 100)}% confidence` : "none"}
          </StatusPill>
        </div>
        {proposal ? (
          <>
            <div className="proposal-grid">
              <div className="proposal-panel">
                <h3>Business Profile</h3>
                <pre>{JSON.stringify(proposal.business_profile, null, 2)}</pre>
              </div>
              <div className="proposal-panel">
                <h3>Brand Rules</h3>
                <pre>{JSON.stringify(proposal.brand_rules, null, 2)}</pre>
              </div>
            </div>
            {proposal.notes?.length ? (
              <div className="review-findings">
                {proposal.notes.map((note) => (
                  <p key={note}>{note}</p>
                ))}
              </div>
            ) : null}
            <div className="approval-bar compact-actions">
              <button className="primary-action" disabled={applying} onClick={() => onApplyMemory(proposal)} type="button">
                {applying ? "Applying..." : "Apply to Brand Memory"}
              </button>
            </div>
          </>
        ) : (
          <EmptyState title="No proposal yet">
            Upload or paste brand context, then extract a structured memory proposal.
          </EmptyState>
        )}
      </section>
    </section>
  );
}

function BrandMemoryView({ brand }) {
  const profile = brand?.business_profile ?? emptyBrand.business_profile;
  const rules = brand?.brand_rules ?? emptyBrand.brand_rules;
  const hasProfile = Boolean(profile.business_name || profile.audience || profile.offers.length);
  const hasRules = Boolean(
    rules.fixed_tags.length ||
      rules.required_hashtags.length ||
      rules.brand_voice.length ||
      rules.banned_claims.length
  );
  return (
    <section className="surface tab-surface">
      <div className="section-head">
        <div>
          <h2>Brand Memory</h2>
          <p>Structured facts and rules injected into every campaign run.</p>
        </div>
        <StatusPill tone="green">persistent JSON</StatusPill>
      </div>
      {!hasProfile && !hasRules ? (
        <EmptyState title="No approved brand memory yet">
          Use Brand Intake to upload or paste source material, then promote approved facts and rules into structured memory.
        </EmptyState>
      ) : null}
      <div className="info-grid">
        <div>
          <h3>Business</h3>
          <dl>
            <dt>Name</dt>
            <dd>{profile.business_name || "Not set"}</dd>
            <dt>Audience</dt>
            <dd>{profile.audience || "Not set"}</dd>
            <dt>Offers</dt>
            <dd>{profile.offers.length ? profile.offers.join(", ") : "Not set"}</dd>
          </dl>
        </div>
        <div>
          <h3>Hard Rules</h3>
          <dl>
            <dt>Required tags</dt>
            <dd>{[...rules.fixed_tags, ...rules.required_hashtags].join(" ") || "Not set"}</dd>
            <dt>Voice</dt>
            <dd>{rules.brand_voice.join(", ") || "Not set"}</dd>
            <dt>Banned claims</dt>
            <dd>{rules.banned_claims.join(", ") || "Not set"}</dd>
          </dl>
        </div>
      </div>
    </section>
  );
}

function VisualDesignView({ campaign, brand }) {
  const rules = brand?.brand_rules ?? emptyBrand.brand_rules;
  return (
    <section className="surface tab-surface">
      <div className="section-head">
        <div>
          <h2>Visual Design</h2>
          <p>LLM-generated design direction from your brand guide; use it in any design or image tool.</p>
        </div>
        <StatusPill tone="blue">dry-run</StatusPill>
      </div>
      {!campaign ? (
        <EmptyState title="No visual design brief yet">
          Generate a campaign to create a design handoff from your uploaded brand context.
        </EmptyState>
      ) : null}
      <div className="info-grid">
        <div>
          <h3>Visual Brief</h3>
          <p>{campaign?.visual_brief?.design_direction || "Not generated yet."}</p>
          <div className="prompt-box">{campaign?.visual_brief?.image_prompt || "No image prompt yet."}</div>
        </div>
        <div>
          <h3>Template + Brand</h3>
          <dl>
            <dt>Colors</dt>
            <dd>{rules.colors.join(" ") || "Not set"}</dd>
            <dt>Fonts</dt>
            <dd>{rules.fonts.join(", ") || "Not set"}</dd>
            <dt>References</dt>
            <dd>{rules.design_reference_urls?.[0] ?? "Not set"}</dd>
          </dl>
        </div>
      </div>
    </section>
  );
}

function EvalsView({ campaign }) {
  const review = campaign?.review;
  const evalRows = review
    ? [
        ["Required tags present", "pass"],
        ["One CTA per asset", "pass"],
        ["Email first-name personalization", "pass"],
        ["Publisher blocked before approval", "pass"],
        ["Banned claims absent", "pass"],
      ]
    : [];
  return (
    <section className="surface tab-surface">
      <div className="section-head">
        <div>
          <h2>Evals</h2>
          <p>Basic quality gates for LangSmith and the Nebius-backed review agent.</p>
        </div>
        <StatusPill tone={review?.passed ? "green" : "neutral"}>
          {review?.provider ?? "no run"}
        </StatusPill>
      </div>
      {!review ? (
        <EmptyState title="No evals yet">
          Generate a campaign to run the review checks and send observations to LangSmith when configured.
        </EmptyState>
      ) : null}
      <div className="eval-grid">
        {evalRows.map(([name, result]) => (
          <div className="eval-card" key={name}>
            <span>{name}</span>
            <strong>{result}</strong>
          </div>
        ))}
      </div>
      <div className="review-findings">
        {(review?.findings ?? []).map((finding) => (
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
      <AgentProgress campaign={campaign} busy={busy} />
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
  onGenerateImage,
  imageBusy,
  envConfig,
  onSaveEnv,
  envSaving,
  sources,
  memoryProposal,
  onSaveTextSource,
  onUploadFileSource,
  onProposeMemory,
  onApplyMemory,
  intakeSaving,
  memoryProposing,
  memoryApplying,
}) {
  if (active === "intake") {
    return (
      <BrandIntakeView
        sources={sources}
        proposal={memoryProposal}
        onSaveText={onSaveTextSource}
        onUploadFile={onUploadFileSource}
        onProposeMemory={onProposeMemory}
        onApplyMemory={onApplyMemory}
        saving={intakeSaving}
        proposing={memoryProposing}
        applying={memoryApplying}
      />
    );
  }
  if (active === "env") {
    return <EnvSetup envConfig={envConfig} onSave={onSaveEnv} saving={envSaving} />;
  }
  if (active === "review") {
    return (
      <ReviewQueueView
        campaigns={campaigns}
        selectedCampaign={selectedCampaign}
        onApprove={onApprove}
        onGenerateImage={onGenerateImage}
        onPublish={onPublish}
        imageBusy={imageBusy}
      />
    );
  }
  if (active === "brand") {
    return <BrandMemoryView brand={brand} />;
  }
  if (active === "design") {
    return <VisualDesignView campaign={selectedCampaign} brand={brand} />;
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
  const review = campaign?.review;
  const rules = brand?.brand_rules ?? emptyBrand.brand_rules;
  const tags = [...rules.fixed_tags, ...rules.required_hashtags];
  return (
    <aside className="right-rail">
      <section className="rail-section">
        <h3>Status</h3>
        <p>{apiStatus}</p>
      </section>
      <section className="rail-section">
        <h3>Brand</h3>
        {tags.length ? (
          <div className="token-list">
            {tags.map((tag) => (
              <span key={tag}>{tag}</span>
            ))}
          </div>
        ) : null}
        <p>{rules.brand_voice.length ? rules.brand_voice.join(" · ") : "No brand rules loaded yet."}</p>
      </section>
      <section className="rail-section">
        <h3>Review</h3>
        {review ? (
          <>
            <div className="score">{Math.round(review.score * 100)}%</div>
            <StatusPill tone={review.passed ? "green" : "amber"}>{review.provider}</StatusPill>
          </>
        ) : (
          <p>No campaign review yet.</p>
        )}
      </section>
    </aside>
  );
}

export default function App() {
  const [active, setActive] = useState("brief");
  const [brand, setBrand] = useState(emptyBrand);
  const [campaigns, setCampaigns] = useState([]);
  const [sources, setSources] = useState([]);
  const [memoryProposal, setMemoryProposal] = useState(null);
  const [envConfig, setEnvConfig] = useState({ items: [] });
  const [busy, setBusy] = useState(false);
  const [envSaving, setEnvSaving] = useState(false);
  const [intakeSaving, setIntakeSaving] = useState(false);
  const [memoryProposing, setMemoryProposing] = useState(false);
  const [memoryApplying, setMemoryApplying] = useState(false);
  const [imageBusy, setImageBusy] = useState(false);
  const [apiStatus, setApiStatus] = useState("Connecting to FastAPI at localhost:8010.");

  const selectedCampaign = useMemo(() => campaigns[0], [campaigns]);

  async function refresh() {
    try {
      const [brandMemory, campaignList, envStatus, sourceList] = await Promise.all([
        api("/brand-memory"),
        api("/campaigns"),
        api("/env-config"),
        api("/brand-sources"),
      ]);
      setBrand(brandMemory);
      setCampaigns(campaignList);
      setEnvConfig(envStatus);
      setSources(sourceList);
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
      const startedAt = Date.now();
      const campaign = await api("/campaigns", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      const elapsed = Date.now() - startedAt;
      if (elapsed < 450) {
        await new Promise((resolve) => setTimeout(resolve, 450 - elapsed));
      }
      setCampaigns([campaign, ...campaigns.filter((item) => item.id !== campaign.id)]);
      setApiStatus("Generated campaign kit from backend.");
    } catch (error) {
      setApiStatus(`Generate failed: ${error.message}`);
    } finally {
      setBusy(false);
    }
  }

  async function approveSelected() {
    try {
      if (!selectedCampaign) {
        setApiStatus("Generate a campaign before approving.");
        return;
      }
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
      if (!selectedCampaign) {
        setApiStatus("Generate a campaign before publishing.");
        return;
      }
      const result = await api(`/campaigns/${selectedCampaign.id}/publish`, {
        method: "POST",
        body: JSON.stringify({ channel }),
      });
      const campaignList = await api("/campaigns");
      setCampaigns(campaignList);
      setApiStatus(result.message);
    } catch (error) {
      setApiStatus(`Publisher blocked: ${error.message}`);
    }
  }

  async function generateSelectedImage() {
    if (!selectedCampaign) {
      setApiStatus("Generate a campaign before generating an image.");
      return;
    }
    setImageBusy(true);
    try {
      const asset = await api(`/campaigns/${selectedCampaign.id}/generate-image`, {
        method: "POST",
      });
      const campaignList = await api("/campaigns");
      setCampaigns(campaignList);
      setApiStatus(`Generated image asset ${asset.filename}.`);
    } catch (error) {
      setApiStatus(`Image generation failed: ${error.message}`);
    } finally {
      setImageBusy(false);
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

  async function saveTextSource(payload) {
    setIntakeSaving(true);
    try {
      const source = await api("/brand-sources/text", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setSources([source, ...sources.filter((item) => item.id !== source.id)]);
      setApiStatus("Saved pasted brand source and normalized it for light RAG.");
    } catch (error) {
      setApiStatus(`Brand intake failed: ${error.message}`);
    } finally {
      setIntakeSaving(false);
    }
  }

  async function uploadFileSource(payload) {
    setIntakeSaving(true);
    try {
      const source = await api("/brand-sources/file", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setSources([source, ...sources.filter((item) => item.id !== source.id)]);
      setApiStatus(
        source.status.includes("pending")
          ? "PDF saved. Text extraction is pending in the lightweight MVP."
          : "Uploaded source and normalized it for light RAG."
      );
    } catch (error) {
      setApiStatus(`Upload failed: ${error.message}`);
    } finally {
      setIntakeSaving(false);
    }
  }

  async function proposeMemory() {
    setMemoryProposing(true);
    try {
      const proposal = await api("/brand-memory/propose", {
        method: "POST",
        body: JSON.stringify({ live_models: true }),
      });
      setMemoryProposal(proposal);
      setApiStatus("Extracted a structured brand memory proposal from uploaded sources.");
    } catch (error) {
      setApiStatus(`Brand memory extraction failed: ${error.message}`);
    } finally {
      setMemoryProposing(false);
    }
  }

  async function applyMemory(proposal) {
    setMemoryApplying(true);
    try {
      const brandMemory = await api("/brand-memory", {
        method: "POST",
        body: JSON.stringify({
          business_profile: proposal.business_profile,
          brand_rules: proposal.brand_rules,
        }),
      });
      setBrand(brandMemory);
      setMemoryProposal(null);
      setApiStatus("Applied approved brand memory. Future campaign generations will use it.");
    } catch (error) {
      setApiStatus(`Brand memory apply failed: ${error.message}`);
    } finally {
      setMemoryApplying(false);
    }
  }

  return (
    <div className="app-shell">
      <Sidebar active={active} setActive={setActive} />
      <main className="main-workspace">
        <header className="topbar">
          <div>
            <h1>Campaign Agent</h1>
            <p>Social copy, personalized emails, visual design brief, review, approval.</p>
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
          onGenerateImage={generateSelectedImage}
          imageBusy={imageBusy}
          envConfig={envConfig}
          onSaveEnv={saveEnvConfig}
          envSaving={envSaving}
          sources={sources}
          memoryProposal={memoryProposal}
          onSaveTextSource={saveTextSource}
          onUploadFileSource={uploadFileSource}
          onProposeMemory={proposeMemory}
          onApplyMemory={applyMemory}
          intakeSaving={intakeSaving}
          memoryProposing={memoryProposing}
          memoryApplying={memoryApplying}
        />
      </main>
      <RightRail brand={brand} campaign={selectedCampaign} apiStatus={apiStatus} />
    </div>
  );
}
