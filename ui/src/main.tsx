import React, { useEffect, useRef, useState } from "react";
import { createRoot } from "react-dom/client";
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  BookOpen,
  Check,
  ClipboardCheck,
  ChevronRight,
  Compass,
  FlaskConical,
  GitBranch,
  History,
  Layers3,
  Lightbulb,
  LogOut,
  Menu,
  Plus,
  Search,
  Settings2,
  ShieldCheck,
  Sparkles,
  Terminal,
  X,
} from "lucide-react";
import "./style.css";
import { AnnotationLab } from "./AnnotationLab";

type Any = Record<string, any>;
const names: Record<string, string> = {
  demand_pain: "Demand & pain",
  competition: "Competition",
  differentiation: "Differentiation",
  feasibility: "Feasibility",
  risk: "Risk",
  learning: "Learning value",
};
export async function api(path: string, data?: unknown, method?: string) {
  const response = await fetch("/api" + path, {
    method: method || (data === undefined ? "GET" : "POST"),
    headers: data === undefined ? {} : { "Content-Type": "application/json" },
    body: data === undefined ? undefined : JSON.stringify(data),
    credentials: "same-origin",
  });
  const result = await response
    .json()
    .catch(() => ({ detail: response.statusText }));
  if (!response.ok)
    throw new Error(
      typeof result.detail === "string"
        ? result.detail
        : "Please check the form values.",
    );
  return result;
}
const money = (value: number) => "$" + (value || 0).toFixed(4);
export function VerdictBadge({ value }: { value: string }) {
  return (
    <span
      className={
        "badge " +
        (value === "GO"
          ? "good"
          : value === "NO-GO"
            ? "bad"
            : value === "PIVOT"
              ? "pivot"
              : "neutral")
      }
    >
      {value?.replaceAll("_", " ") || "PENDING"}
    </span>
  );
}
function App() {
  const [user, setUser] = useState<Any | null>(null),
    [boot, setBoot] = useState(true),
    [page, setPage] = useState("overview");
  const [error, setError] = useState(""),
    [notice, setNotice] = useState(""),
    [profile, setProfile] = useState<Any>({}),
    [system, setSystem] = useState<Any>({}),
    [ideas, setIdeas] = useState<Any[]>([]),
    [metrics, setMetrics] = useState<Any>({});
  const [run, setRun] = useState<Any | null>(null),
    [events, setEvents] = useState<Any[]>([]),
    [busy, setBusy] = useState(false),
    [niches, setNiches] = useState<Any[]>([]),
    [selected, setSelected] = useState<string[]>([]),
    [comparison, setComparison] = useState<Any | null>(null),
    [mobile, setMobile] = useState(false);
  const [viewResult, setViewResult] = useState<Any | null>(null),
    [editIdea, setEditIdea] = useState<Any | null>(null),
    [versions, setVersions] = useState<Any[]>([]),
    [evidenceQuery, setEvidenceQuery] = useState(""),
    [evidenceResults, setEvidenceResults] = useState<Any[]>([]);
  const stream = useRef<EventSource | null>(null);
  const [annotationDirty, setAnnotationDirty] = useState(false);
  const resultsSection = useRef<HTMLDivElement | null>(null);
  useEffect(() => {
    if (run?.status === "completed" && run?.kind === "discover" && run?.result) {
      resultsSection.current?.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  }, [run?.run_id, run?.status, run?.result]);
  async function refresh() {
    const [p, s, i, m] = await Promise.all([
      api("/profile"),
      api("/system"),
      api("/ideas"),
      api("/metrics"),
    ]);
    setProfile(p);
    setSystem(s);
    setIdeas(i);
    setMetrics(m);
  }
  useEffect(() => {
    api("/auth/me")
      .then(async (u) => {
        setUser(u);
        await refresh();
      })
      .catch(() => {})
      .finally(() => setBoot(false));
    return () => stream.current?.close();
  }, []);
  useEffect(() => {
    if (notice) {
      const t = setTimeout(() => setNotice(""), 5000);
      return () => clearTimeout(t);
    }
  }, [notice]);
  async function guarded(action: () => Promise<void>) {
    setError("");
    setBusy(true);
    try {
      await action();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  async function watch(id: string) {
    stream.current?.close();
    setViewResult(null);
    const status = await api("/runs/" + id);
    setRun(status);
    if (
      [
        "completed",
        "failed",
        "cancelled",
        "waiting_answer",
        "waiting_approval",
      ].includes(status.status)
    ) {
      await refresh();
      return;
    }
    const es = new EventSource("/api/runs/" + id + "/events");
    stream.current = es;
    es.addEventListener("progress", (e) => {
      const event = JSON.parse((e as MessageEvent).data);
      setEvents(previous => [...previous, event].slice(-100));
      setRun(previous => previous?.run_id === id ? {...previous,
        status:event.run_status || previous.status,
        cost_usd:event.run_cost_usd ?? previous.cost_usd,
        reserved_usd:event.run_reserved_usd ?? previous.reserved_usd,
        steps:event.run_steps ?? previous.steps,
        pages:event.run_pages ?? previous.pages,
        tokens:event.run_tokens ?? previous.tokens} : previous);
    });
    es.addEventListener("status", async (event) => {
      es.close();
      try {
        const notification = JSON.parse((event as MessageEvent).data);
        const final = notification.run || await api("/runs/" + id);
        setRun(final);
        await refresh();
      } catch(error) { setError((error as Error).message); }
    });
    es.onerror = () => {
      es.close();
      setTimeout(() => {
        api("/runs/" + id)
          .then((status) => {
            setRun(status);
            if (["queued", "running"].includes(status.status)) watch(id);
          })
          .catch((e) => setError(e.message));
      }, 1200);
    };
  }
  function navigate(value: string) {
    if (page === "annotations" && annotationDirty && !window.confirm("Leave without saving your annotation edits?")) return;
    setPage(value);
    setMobile(false);
    setComparison(null);
    setViewResult(null);
    setEditIdea(null);
    setVersions([]);
    setError("");
  }
  async function startValidation(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    await guarded(async () => {
      const payload = {
        title: String(f.get("title")),
        description: String(f.get("description")),
        niche: String(f.get("niche") || ""),
        estimated_hours: f.get("hours") ? Number(f.get("hours")) : null,
        required_skills: String(f.get("skills") || "")
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
        budget_usd: Number(f.get("budget") || 0.05),
        deep_search: f.get("deepSearch") === "on",
        max_pages: Number(f.get("pages") || 20),
      };
      const result = await api(
        editIdea?.idea_id ? "/ideas/" + editIdea.idea_id + "/whatif" : "/validate",
        payload,
      );
      setEvents([]);
      await watch(result.run_id);
      setEditIdea(null);
    });
  }
  if (boot)
    return (
      <div className="boot">
        <Compass className="spin" />
        <span>Opening your workspace…</span>
      </div>
    );
  if (!user)
    return (
      <Auth
        onSuccess={async (u) => {
          await refresh();
          setUser(u);
        }}
      />
    );
  const current = viewResult || run?.result;
  const complete = run?.status === "completed";
  const nav = [
    ["overview", "Overview", Layers3],
    ["discover", "Discover ideas", Compass],
    ["validate", "Validate an idea", FlaskConical],
    ["history", "Idea library", History],
    ["evidence", "Evidence explorer", BookOpen],
    ["operations", "Agent activity", Activity],
    ["annotations", "Annotation lab", ClipboardCheck],
    ["profile", "Your profile", Settings2],
  ] as const;
  return (
    <div className="shell">
      {mobile && (
        <button
          className="scrim"
          aria-label="Close navigation"
          onClick={() => setMobile(false)}
        />
      )}
      <aside className={mobile ? "sidebar open" : "sidebar"}>
        <a
          className="brand"
          href="#"
          onClick={(e) => {
            e.preventDefault();
            navigate("overview");
          }}
        >
          <span className="brand-mark">
            <GitBranch size={23} />
          </span>
          Verdict<span>Ops</span>
        </a>
        <div className="workspace-label">
          YOUR WORKSPACE <span>01</span>
        </div>
        <nav>
          {nav.map(([key, label, Icon]) => (
            <button
              key={key}
              className={page === key ? "nav active" : "nav"}
              onClick={() => navigate(key)}
            >
              <Icon size={18} />
              {label}
              {key === "discover" && <span className="tiny-label">NEW</span>}
            </button>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="mini-card">
            <ShieldCheck size={19} />
            <strong>Evidence over intuition.</strong>
            <p>
              Every verdict has a reason.
              <br />
              Every claim needs a source.
            </p>
          </div>
          <button
            className="account"
            onClick={() =>
              guarded(async () => {
                await api("/auth/logout", {});
                stream.current?.close();
                setUser(null);
                setRun(null);
                setEvents([]);
              })
            }
          >
            <span className="avatar">{user.email[0].toUpperCase()}</span>
            <span>
              <strong>{user.email.split("@")[0]}</strong>
              <small>Student workspace</small>
            </span>
            <LogOut size={16} />
          </button>
        </div>
      </aside>
      <main>
        <header className="topbar">
          <div className="breadcrumbs">
            <button
              className="mobile-toggle"
              aria-label="Open navigation"
              onClick={() => setMobile(true)}
            >
              <Menu />
            </button>
            Workspace <ChevronRight size={14} />
            <strong>{nav.find((n) => n[0] === page)?.[1]}</strong>
          </div>
          <div className="top-status">
            <span className="status-dot" />{" "}
            {system.total_cards?.toLocaleString() || 0} evidence cards{" "}
            <span className="divider" />
            <span className="avatar small">{user.email[0].toUpperCase()}</span>
          </div>
        </header>
        <div className="content">
          {error && (
            <div role="alert" className="alert error">
              {error}
              <button aria-label="Dismiss error" onClick={() => setError("")}>
                <X size={16} />
              </button>
            </div>
          )}
          {notice && (
            <div role="status" className="alert success">
              <Check size={16} />
              {notice}
            </div>
          )}
          {page === "overview" && (
            <>
              <div className="eyebrow">
                <span /> FROM POSSIBILITY TO A PLAN
              </div>
              <div className="page-title">
                <div>
                  <h1>Big ideas. Clear signals.</h1>
                  <p>Find your next project. Know why it’s worth building.</p>
                </div>
                <span className="outline-pill">
                  <Sparkles size={14} /> Built around you
                </span>
              </div>
              <section className="hero">
                <div className="hero-copy">
                  <span className="hero-tag">
                    YOUR NEXT CHAPTER STARTS HERE
                  </span>
                  <h2>
                    A good idea is a start.
                    <br />
                    Evidence is your edge.
                  </h2>
                  <p>
                    Explore opportunities that fit your skills and time.
                    <br />
                    Let a team of agents do the questioning.
                  </p>
                  <div className="actions">
                    <button
                      className="primary light"
                      onClick={() => navigate("discover")}
                    >
                      Find my next idea <ArrowRight size={17} />
                    </button>
                    <button
                      className="hero-link"
                      onClick={() => navigate("validate")}
                    >
                      I already have an idea <ArrowUpRight size={16} />
                    </button>
                  </div>
                </div>
                <div className="orbit-art" aria-hidden="true">
                  <div className="orbit one" />
                  <div className="orbit two" />
                  <div className="orbit three" />
                  <div className="orbit-core">
                    <Compass size={56} strokeWidth={1} />
                  </div>
                  <span className="orbit-chip c1">
                    <Search size={14} /> Evidence
                  </span>
                  <span className="orbit-chip c2">
                    <ShieldCheck size={14} /> Feasibility
                  </span>
                  <span className="orbit-chip c3">
                    <Sparkles size={14} /> Opportunity
                  </span>
                  <i className="planet p1" />
                  <i className="planet p2" />
                </div>
              </section>
              <section className="stats">
                <Stat
                  label="Ideas explored"
                  value={ideas.length.toString()}
                  detail="Your growing project library"
                  icon={<Lightbulb size={18} />}
                />
                <Stat
                  label="Evidence collected"
                  value={(system.total_cards || 0).toLocaleString()}
                  detail={`${Object.keys(system.source_counts || {}).length} public platforms`}
                  icon={<BookOpen size={18} />}
                />
                <Stat
                  label="Team time available"
                  value={`${profile.available_hours || 0}h`}
                  detail={`${profile.hours_per_week}h/week · ${profile.weeks_available} weeks`}
                  icon={<Activity size={18} />}
                />
                <Stat
                  label="Agent spend"
                  value={money(metrics.cost_usd)}
                  detail="Tracked across your runs"
                  icon={<Terminal size={18} />}
                />
              </section>
              <div className="section-heading">
                <div>
                  <h2>Two ways to move forward</h2>
                  <p>Start with a question, leave with a direction.</p>
                </div>
              </div>
              <div className="path-grid">
                <button
                  className="path-card"
                  onClick={() => navigate("discover")}
                >
                  <span className="icon-box mint">
                    <Compass />
                  </span>
                  <span className="step">01 / EXPLORE</span>
                  <h3>Find the gap.</h3>
                  <p>
                    Discover focused project opportunities from real questions,
                    products, and emerging niches.
                  </p>
                  <span className="card-link">
                    Discover ideas <ArrowUpRight size={18} />
                  </span>
                </button>
                <button
                  className="path-card"
                  onClick={() => navigate("validate")}
                >
                  <span className="icon-box lavender">
                    <FlaskConical />
                  </span>
                  <span className="step">02 / PRESSURE-TEST</span>
                  <h3>Test your thinking.</h3>
                  <p>
                    Bring your idea. Check demand, competition, feasibility, and
                    risk against the evidence.
                  </p>
                  <span className="card-link">
                    Validate an idea <ArrowUpRight size={18} />
                  </span>
                </button>
              </div>
              <div className="section-heading">
                <div>
                  <h2>Your recent thinking</h2>
                  <p>Ideas evolve. Your evidence stays with them.</p>
                </div>
                <button
                  className="text-button"
                  onClick={() => navigate("history")}
                >
                  View library <ArrowRight size={15} />
                </button>
              </div>
              <IdeaList
                ideas={ideas.slice(0, 3)}
                onOpen={async (idea) => {
                  const v = await api("/ideas/" + idea.id + "/versions");
                  setVersions(v);
                  setViewResult(v[0]?.result);
                  setPage("history");
                }}
              />
              <div className="footnote">
                <ShieldCheck size={15} /> Decision support, grounded in
                evidence. A GO is a recommendation, never a promise.
              </div>
            </>
          )}
          {(page === "validate" || page === "discover") && (
            <>
              <div className="eyebrow">
                {page === "validate"
                  ? "PRESSURE-TEST YOUR THINKING"
                  : "FOLLOW THE EVIDENCE"}
              </div>
              <div className="page-title">
                <div>
                  <h1>
                    {page === "validate"
                      ? editIdea
                        ? "A better version starts here."
                        : "Is it worth building?"
                      : "Find a problem worth solving."}
                  </h1>
                  <p>
                    {page === "validate"
                      ? "Your idea, your constraints, six dimensions of evidence."
                      : "Tell us your niche. Agents look for gaps that fit your profile."}
                  </p>
                </div>
              </div>
              <div className="work-grid">
                <section className="panel">
                  <div className="panel-heading">
                    <span className="icon-box mint">
                      {page === "validate" ? (
                        <FlaskConical size={20} />
                      ) : (
                        <Compass size={20} />
                      )}
                    </span>
                    <div>
                      <h2>
                        {editIdea
                          ? "What-if · create a new version"
                          : page === "validate"
                            ? "The idea brief"
                            : "Your exploration"}
                      </h2>
                      <p>Specific beats ambitious. Start focused.</p>
                    </div>
                  </div>
                  {page === "validate" ? (
                    <form
                      key={editIdea?.version || "new"}
                      onSubmit={startValidation}
                    >
                      <label>
                        Project name
                        <input
                          name="title"
                          required
                          minLength={3}
                          maxLength={160}
                          placeholder="e.g. A focused debugging assistant"
                          defaultValue={editIdea?.title || ""}
                        />
                      </label>
                      <label>
                        What problem does it solve?
                        <textarea
                          name="description"
                          required
                          minLength={20}
                          maxLength={12000}
                          rows={5}
                          placeholder="Who has this problem? What will your first version do differently?"
                          defaultValue={editIdea?.description || ""}
                        />
                      </label>
                      <div className="form-row">
                        <label>
                          Niche or search terms
                          <input
                            name="niche"
                            placeholder="e.g. python debugging"
                            defaultValue={editIdea?.niche || ""}
                          />
                        </label>
                        <label>
                          Estimated team hours
                          <input
                            name="hours"
                            type="number"
                            min="1"
                            max="100000"
                            placeholder="Ask me later"
                            defaultValue={editIdea?.estimated_hours || ""}
                          />
                        </label>
                      </div>
                      <label>
                        Required skills, separated by commas
                        <input
                          name="skills"
                          placeholder="python, react"
                          defaultValue={
                            editIdea?.required_skills?.join(", ") || ""
                          }
                        />
                      </label>
                      <label>
                        Maximum spend (USD)
                        <input
                          name="budget"
                          type="number"
                          min="0"
                          max="10"
                          step="0.01"
                          defaultValue="0.05"
                        />
                      </label>
                      <details className="run-options"><summary>Evidence refresh & limits</summary>
                        <label className="checkbox-row"><input name="deepSearch" type="checkbox"/>Refresh public evidence before scoring</label>
                        <label>Maximum new API pages<input name="pages" type="number" min="0" max="100" defaultValue="20"/></label>
                        <p className="form-help">Agents pause for approval before exceeding your limits.</p>
                      </details>
                      <button className="primary" disabled={busy}>
                        {busy
                          ? "Starting…"
                          : editIdea
                            ? "Evaluate new version"
                            : "Run validation"}
                        <ArrowRight size={17} />
                      </button>
                    </form>
                  ) : (
                    <form
                      onSubmit={(e) => {
                        e.preventDefault();
                        const f = new FormData(e.currentTarget);
                        guarded(async () => {
                          const result = await api("/discover", {
                            niche: f.get("niche"),
                            estimated_hours: f.get("hours")
                              ? Number(f.get("hours"))
                              : null,
                            budget_usd: Number(f.get("budget")),
                          });
                          setEvents([]);
                          await watch(result.run_id);
                        });
                      }}
                    >
                      <label>
                        What space interests you?
                        <input
                          name="niche"
                          required
                          minLength={3}
                          placeholder="e.g. python developer tools"
                        />
                      </label>
                      <label>
                        First-version effort estimate (team hours)
                        <input
                          name="hours"
                          type="number"
                          min="1"
                          placeholder="Optional; needed for feasibility"
                        />
                      </label>
                      <label>
                        Maximum spend (USD)
                        <input
                          name="budget"
                          type="number"
                          min="0"
                          max="10"
                          step="0.01"
                          defaultValue="0.05"
                        />
                      </label>
                      <div className="info-box">
                        We look for evidence-backed gaps, then check
                        competition, fit, and risk. Thin evidence leads to an
                        explicit abstention. If your topic is not covered yet,
                        we search public questions within your page budget.
                      </div>
                      <button className="primary" disabled={busy}>
                        Explore opportunities <Sparkles size={17} />
                      </button>
                    </form>
                  )}
                </section>
                <aside className="panel profile-summary">
                  <div className="eyebrow">YOUR STARTING POINT</div>
                  <h3>A project that fits you.</h3>
                  <dl>
                    <dt>Goal</dt>
                    <dd>{profile.goal?.replaceAll("_", " ")}</dd>
                    <dt>Available team time</dt>
                    <dd>{profile.available_hours} hours</dd>
                    <dt>Skills</dt>
                    <dd>{profile.skills?.join(", ")}</dd>
                    <dt>Compute</dt>
                    <dd>{profile.compute?.replaceAll("_", " ")}</dd>
                  </dl>
                  <button
                    className="text-button"
                    onClick={() => navigate("profile")}
                  >
                    Edit your profile <ArrowUpRight size={15} />
                  </button>
                  <div className="info-box subtle">
                    <ShieldCheck size={20} />
                    <p>
                      {system.model_mode === "features"
                        ? "Computed baseline active. Judgment-based dimensions abstain until a scoring model is configured."
                        : "Model scores require valid evidence. The rules engine alone decides the verdict."}
                    </p>
                  </div>
                </aside>
              </div>
              {run && (
                <RunPanel
                  run={run}
                  events={events}
                  onAnswer={(hours) =>
                    guarded(async () => {
                      await api("/runs/" + run.run_id + "/answer", {
                        estimated_hours: hours,
                      });
                      await watch(run.run_id);
                    })
                  }
                  onApproval={(approved) =>
                    guarded(async () => {
                      await api("/runs/" + run.run_id + "/approve", {
                        approved,
                      });
                      await watch(run.run_id);
                    })
                  }
                />
              )}{" "}
              {complete && current && (
                <div ref={resultsSection}>
                  {current.ideas ? (
                    current.ideas.length ? (
                      <div className="result-grid">
                        {current.ideas.map((idea: Any, i: number) => (
                          <section className="panel" key={i}>
                            <VerdictBadge value={idea.verdict} />
                            <h3>{idea.title}</h3>
                            <p>{idea.reason}</p>
                            <p className="muted">{idea.description}</p>
                            <button
                              className="text-button"
                              onClick={() => {
                                setEditIdea(idea);
                                setRun(null);
                                setPage("validate");
                              }}
                            >
                              Develop this idea <ArrowRight size={15} />
                            </button>
                          </section>
                        ))}
                      </div>
                    ) : (
                      <Empty
                        title="No supported gaps found"
                        text={current.empty_reason || "No question or complaint evidence was found for this topic. Try a specific problem, such as cooking ingredient substitutions, or a covered topic such as Python debugging."}
                      />
                    )
                  ) : (
                    <VerdictCard
                      result={current}
                      onWhatif={() => {
                        const idea = ideas.find(
                          (i) => i.id === current.idea_id,
                        );
                        setEditIdea({
                          ...idea?.latest?.data,
                          idea_id: current.idea_id,
                          version: current.version,
                        });
                        setRun(null);
                      }}
                      onChallenge={(claim, ids) =>
                        guarded(async () => {
                          const r = await api(
                            "/ideas/" + current.idea_id + "/challenge",
                            {
                              claim,
                              evidence_ids: ids,
                              version: current.version,
                            },
                          );
                          setNotice(
                            r.action === "defended"
                              ? "Claim defended by its evidence."
                              : "Claim is unsupported and has been removed from supported findings.",
                          );
                          if (r.result) setRun(previous => previous ? {...previous, result:r.result} : previous);
                        })
                      }
                    />
                  )}
                </div>
              )}
            </>
          )}
          {page === "annotations" && <AnnotationLab api={api} user={user} onDirtyChange={setAnnotationDirty} />}
          {page === "history" && (
            <>
              <div className="eyebrow">YOUR IDEA LIBRARY</div>
              <div className="page-title">
                <div>
                  <h1>Good thinking compounds.</h1>
                  <p>
                    Revisit decisions, inspect versions, compare directions.
                  </p>
                </div>
                <button
                  className="primary"
                  onClick={() => navigate("validate")}
                >
                  <Plus size={16} /> New idea
                </button>
              </div>
              <IdeaList
                ideas={ideas}
                selected={selected}
                onSelect={(id) =>
                  setSelected((s) =>
                    s.includes(id)
                      ? s.filter((x) => x !== id)
                      : [...s.slice(-1), id],
                  )
                }
                onOpen={(idea) =>
                  guarded(async () => {
                    const v = await api("/ideas/" + idea.id + "/versions");
                    setVersions(v);
                    setViewResult(v.find((x: Any) => x.result)?.result || null);
                  })
                }
              />
              {selected.length === 2 && (
                <button
                  className="primary compare-button"
                  onClick={() =>
                    guarded(async () =>
                      setComparison(
                        await api(
                          "/compare?left=" +
                            selected[0] +
                            "&right=" +
                            selected[1],
                        ),
                      ),
                    )
                  }
                >
                  Compare selected ideas <ArrowRight size={16} />
                </button>
              )}
              {comparison && (
                <section className="panel">
                  <h2>Side by side</h2>
                  <div className="table-scroll">
                    <table>
                      <thead>
                        <tr>
                          <th>Dimension</th>
                          {comparison.ideas.map((i: Any) => (
                            <th key={i.idea.id}>{i.idea.title}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {Object.entries(names).map(([key, label]) => (
                          <tr key={key}>
                            <td>{label}</td>
                            {comparison.ideas.map((i: Any) => (
                              <td key={i.idea.id}>
                                {i.result.scores.find(
                                  (s: Any) => s.dimension === key,
                                )?.score ?? "Abstained"}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </section>
              )}
              {versions.length > 0 && (
                <div className="version-bar">
                  Versions{" "}
                  {versions.map((v) => (
                    <button
                      key={v.id}
                      className="outline-pill"
                      onClick={() => setViewResult(v.result)}
                    >
                      v{v.version}{" "}
                      {v.result?.verdict?.replaceAll("_", " ") || "Pending"}
                    </button>
                  ))}
                </div>
              )}
              {viewResult && (
                <VerdictCard
                  result={viewResult}
                  onWhatif={() => {
                    const idea = ideas.find((i) => i.id === viewResult.idea_id);
                    setEditIdea({
                      ...idea?.latest?.data,
                      idea_id: viewResult.idea_id,
                      version: viewResult.version,
                    });
                    setPage("validate");
                    setRun(null);
                    setViewResult(null);
                  }}
                />
              )}
            </>
          )}
          {page === "profile" && (
            <>
              <div className="eyebrow">BUILT AROUND YOU</div>
              <div className="page-title">
                <div>
                  <h1>Your constraints are a compass.</h1>
                  <p>Changing your profile changes future recommendations.</p>
                </div>
              </div>
              <section className="panel narrow">
                <form
                  onSubmit={(e) => {
                    e.preventDefault();
                    const f = new FormData(e.currentTarget);
                    guarded(async () => {
                      await api(
                        "/profile",
                        {
                          skills: String(f.get("skills"))
                            .split(",")
                            .map((x) => x.trim())
                            .filter(Boolean),
                          hours_per_week: Number(f.get("hours")),
                          weeks_available: Number(f.get("weeks")),
                          team_size: Number(f.get("team")),
                          goal: f.get("goal"),
                          compute: f.get("compute"),
                          interests: String(f.get("interests"))
                            .split(",")
                            .map((x) => x.trim())
                            .filter(Boolean),
                        },
                        "PUT",
                      );
                      await refresh();
                      setNotice(
                        "Profile saved. Future runs use your updated constraints.",
                      );
                    });
                  }}
                >
                  <label>
                    Your skills
                    <input
                      name="skills"
                      defaultValue={profile.skills?.join(", ")}
                    />
                  </label>
                  <div className="form-row">
                    <label>
                      Team hours per week
                      <input
                        name="hours"
                        type="number"
                        min="1"
                        max="100"
                        defaultValue={profile.hours_per_week}
                        required
                      />
                    </label>
                    <label>
                      Weeks available
                      <input
                        name="weeks"
                        type="number"
                        min="1"
                        max="104"
                        defaultValue={profile.weeks_available}
                        required
                      />
                    </label>
                  </div>
                  <p className="form-help">
                    Hours are the combined weekly allocation for the whole team.
                  </p>
                  <div className="form-row">
                    <label>
                      Team size
                      <input
                        name="team"
                        type="number"
                        min="1"
                        max="20"
                        defaultValue={profile.team_size}
                        required
                      />
                    </label>
                    <label>
                      Primary goal
                      <select name="goal" defaultValue={profile.goal}>
                        <option value="course_project">Course project</option>
                        <option value="portfolio">Portfolio</option>
                        <option value="startup">Startup</option>
                      </select>
                    </label>
                  </div>
                  <label>
                    Compute
                    <select name="compute" defaultValue={profile.compute}>
                      <option value="laptop">Laptop / CPU</option>
                      <option value="free_gpu">Free GPU access</option>
                      <option value="paid">Paid compute</option>
                    </select>
                  </label>
                  <label>
                    Interests
                    <input
                      name="interests"
                      defaultValue={profile.interests?.join(", ")}
                    />
                  </label>
                  <button className="primary" disabled={busy}>
                    Save profile <Check size={17} />
                  </button>
                </form>
              </section>
            </>
          )}
          {page === "evidence" && (
            <>
              <div className="eyebrow">SHOW YOUR SOURCES</div>
              <div className="page-title">
                <div>
                  <h1>Inspect the evidence.</h1>
                  <p>
                    Public sources, stable citations, and no invented claims.
                  </p>
                </div>
              </div>
              <form
                className="search-form"
                onSubmit={(e) => {
                  e.preventDefault();
                  guarded(async () =>
                    setEvidenceResults(
                      (
                        await api(
                          "/kb/search?q=" + encodeURIComponent(evidenceQuery),
                        )
                      ).evidence,
                    ),
                  );
                }}
              >
                <Search size={20} />
                <input
                  aria-label="Search evidence"
                  placeholder="Search a problem, product, or niche"
                  value={evidenceQuery}
                  onChange={(e) => setEvidenceQuery(e.target.value)}
                  required
                />
                <button className="primary">Search</button>
              </form>
              <div className="source-counts">
                {Object.entries(system.source_counts || {}).map(
                  ([key, value]) => (
                    <span className="outline-pill" key={key}>
                      {key} <strong>{String(value)}</strong>
                    </span>
                  ),
                )}
              </div>
              {evidenceResults.map((e) => (
                <EvidenceItem key={e.evidence_id} evidence={e} />
              ))}
              <button
                className="text-button"
                onClick={() =>
                  guarded(async () => setNiches((await api("/niches")).niches))
                }
              >
                Explore niche coverage <ArrowRight size={16} />
              </button>
              {niches.length > 0 && (
                <div className="result-grid">
                  {niches.slice(0, 12).map((n) => (
                    <section className="panel" key={n.name}>
                      <h3>{n.name}</h3>
                      <p>
                        {n.size} cards · {n.trend.replaceAll("_", " ")}
                      </p>
                      <p className="muted">
                        {Object.keys(n.monthly).length} months with published
                        records
                      </p>
                    </section>
                  ))}
                </div>
              )}
            </>
          )}
          {page === "operations" && (
            <>
              <div className="eyebrow">AGENT OPERATIONS</div>
              <div className="page-title">
                <div>
                  <h1>Nothing behind the curtain.</h1>
                  <p>See what ran, what it cost, and where it stopped.</p>
                </div>
              </div>
              <section className="stats">
                <Stat
                  label="Runs"
                  value={String(metrics.runs || 0)}
                  detail={`${metrics.completed || 0} completed`}
                  icon={<Activity size={18} />}
                />
                <Stat
                  label="Total cost"
                  value={money(metrics.cost_usd)}
                  detail="Recorded model spend"
                  icon={<Terminal size={18} />}
                />
                <Stat
                  label="Cache hits"
                  value={String(metrics.cache_hits || 0)}
                  detail="Reused versioned results"
                  icon={<Layers3 size={18} />}
                />
                <Stat
                  label="Fallback events"
                  value={String(metrics.fallbacks || 0)}
                  detail={`${metrics.blocked_injections || 0} injections blocked`}
                  icon={<ShieldCheck size={18} />}
                />
              </section>
              <section className="panel">
                <h2>Agent latency</h2>
                {Object.entries(metrics.agent_latency_ms || {}).length ? Object.entries(metrics.agent_latency_ms).map(([agent, ms]) => <div className="run-row" key={agent}><code>{agent}</code><span>{Math.round(Number(ms))} ms average</span></div>) : <p className="muted">Latency measurements appear after agents complete a run.</p>}
                <h2>Recent runs</h2>
                {metrics.recent_runs?.length ? (
                  metrics.recent_runs.map((r: Any) => (
                    <button
                      className="run-row"
                      key={r.id}
                      onClick={() =>
                        guarded(async () => {
                          setEvents(await api("/runs/" + r.id + "/trace"));
                          setRun(await api("/runs/" + r.id));
                        })
                      }
                    >
                      <code>{r.id}</code>
                      <span>{r.status}</span>
                      <span>{money(r.cost)}</span>
                      <ArrowUpRight size={16} />
                    </button>
                  ))
                ) : (
                  <Empty
                    title="Your agents are ready"
                    text="Start a validation or discovery run to see its activity here."
                  />
                )}
              </section>
              {run && <RunPanel run={run} events={events} />}
            </>
          )}
        </div>
        <footer>
          VERDICTOPS <span>Think clearly. Build deliberately.</span>
          <small>CS4032 · Software Construction & Development</small>
        </footer>
      </main>
    </div>
  );
}

function Auth({ onSuccess }: { onSuccess: (u: Any) => Promise<void> }) {
  const [register, setRegister] = useState(true),
    [error, setError] = useState(""),
    [busy, setBusy] = useState(false);
  return (
    <div className="auth-layout">
      <section className="auth-story">
        <a className="brand" href="#">
          <span className="brand-mark">
            <GitBranch />
          </span>
          Verdict<span>Ops</span>
        </a>
        <div>
          <span className="hero-tag">IDEAS MEET EVIDENCE</span>
          <h1>
            Your next project
            <br />
            deserves a clear
            <br />
            <em>direction.</em>
          </h1>
          <p>
            Discover possibilities. Challenge assumptions.
            <br />
            Build something that fits you.
          </p>
          <div className="auth-proof">
            <ShieldCheck size={18} /> Evidence-backed. Profile-aware.
            Explainable.
          </div>
        </div>
        <small>CS4032 · Idea Generator with Go / No-Go</small>
      </section>
      <section className="auth-form">
        <div className="eyebrow">WELCOME TO YOUR WORKSPACE</div>
        <h2>
          {register ? "Let’s find your next move." : "Good to have you back."}
        </h2>
        <p>
          {register
            ? "Create an account to start exploring."
            : "Sign in to continue your thinking."}
        </p>
        {error && (
          <div role="alert" className="alert error">
            {error}
          </div>
        )}
        <form
          onSubmit={async (e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            setBusy(true);
            setError("");
            try {
              await onSuccess(
                await api(register ? "/auth/register" : "/auth/login", {
                  email: f.get("email"),
                  password: f.get("password"),
                }),
              );
            } catch (e) {
              setError((e as Error).message);
            } finally {
              setBusy(false);
            }
          }}
        >
          <label>
            Email address
            <input
              name="email"
              type="email"
              autoComplete="email"
              placeholder="you@university.edu"
              required
            />
          </label>
          <label>
            Password
            <input
              name="password"
              type="password"
              minLength={10}
              maxLength={128}
              autoComplete={register ? "new-password" : "current-password"}
              placeholder="At least 10 characters"
              required
            />
          </label>
          <button className="primary" disabled={busy}>
            {busy
              ? "Opening workspace…"
              : register
                ? "Create your workspace"
                : "Sign in"}
            <ArrowRight size={18} />
          </button>
        </form>
        <p className="auth-switch">
          {register ? "Already have an account?" : "New here?"}{" "}
          <button
            onClick={() => {
              setRegister(!register);
              setError("");
            }}
          >
            {register ? "Sign in" : "Create an account"}
          </button>
        </p>
        <div className="auth-note">
          <BookOpen size={18} />
          <span>
            Recommendations use public evidence and your profile. When evidence
            is missing, the system says so.
          </span>
        </div>
      </section>
    </div>
  );
}
function Stat({
  label,
  value,
  detail,
  icon,
}: {
  label: string;
  value: string;
  detail: string;
  icon: React.ReactNode;
}) {
  return (
    <div className="stat">
      <div>
        {label}
        {icon}
      </div>
      <strong>{value}</strong>
      <small>{detail}</small>
    </div>
  );
}
function Empty({ title, text }: { title: string; text: string }) {
  return (
    <div className="empty">
      <Lightbulb size={25} />
      <h3>{title}</h3>
      <p>{text}</p>
    </div>
  );
}
function IdeaList({
  ideas,
  onOpen,
  selected = [],
  onSelect,
}: {
  ideas: Any[];
  onOpen: (idea: Any) => void;
  selected?: string[];
  onSelect?: (id: string) => void;
}) {
  return (
    <div className="idea-list">
      {ideas.length ? (
        ideas.map((idea) => (
          <div className="idea-row" key={idea.id}>
            {onSelect && (
              <input
                type="checkbox"
                aria-label={"Compare " + idea.title}
                checked={selected.includes(idea.id)}
                onChange={() => onSelect(idea.id)}
              />
            )}
            <span className="idea-icon">
              <Lightbulb size={19} />
            </span>
            <button onClick={() => onOpen(idea)}>
              <strong>{idea.title}</strong>
              <small>
                {new Date(idea.created_at).toLocaleDateString()} ·{" "}
                {idea.version_count} version
                {idea.version_count === 1 ? "" : "s"}
              </small>
            </button>
            <VerdictBadge value={idea.latest?.result?.verdict} />
            <ArrowUpRight size={17} />
          </div>
        ))
      ) : (
        <Empty
          title="Room for your next big thought"
          text="Your saved ideas and verdicts will appear here."
        />
      )}
    </div>
  );
}
function RunPanel({
  run,
  events,
  onAnswer,
  onApproval,
}: {
  run: Any;
  events: Any[];
  onAnswer?: (hours: number) => void;
  onApproval?: (approved: boolean) => void;
}) {
  const readableRunError = (message: string) =>
    message.includes("HTTPStatusError")
      ? "A scoring service temporarily rejected a request. Retry or fallback was attempted."
      : message;
  const readableTraceError = (event: Any) => {
    if (event.error !== "HTTPStatusError") return event.error;
    if (event.status_code === 503 && event.model === "scorer-natural-v4") {
      return "Local scorer busy; hosted fallback attempted";
    }
    if (event.status_code === 429) {
      return "Hosted scorer rate limited; retry/fallback attempted";
    }
    return "Scoring service request failed; retry/fallback attempted";
  };
  return (
    <section className="panel run-panel" aria-live="polite">
      <div className="section-heading">
        <div>
          <span className="eyebrow">LIVE WORKFLOW</span>
          <h2>{run.status.replaceAll("_", " ")}</h2>
        </div>
        <span className="outline-pill">
          {money(run.cost_usd)} spent · {money(run.reserved_usd)} reserved
        </span>
      </div>
      <div className="run-meta">
        <span>{run.steps} steps</span>
        <span>{run.tokens} tokens reserved</span>
        <code>{run.run_id}</code>
      </div>
      {run.error && (
        <div role="alert" className="alert error">
          {readableRunError(run.error)}
        </div>
      )}
      {run.status === "waiting_answer" && onAnswer && (
        <form
          className="inline-form"
          onSubmit={(e) => {
            e.preventDefault();
            onAnswer(Number(new FormData(e.currentTarget).get("hours")));
          }}
        >
          <label>
            {run.question?.prompt}
            <input name="hours" type="number" min="1" required />
          </label>
          <button className="primary">
            Continue <ArrowRight size={16} />
          </button>
        </form>
      )}
      {run.status === "waiting_approval" && onApproval && (
        <div className="info-box">
          <h3>Approval needed before more work</h3>
          <p>{run.approval_request?.reason}</p>
          <p>
            New cap: {money(run.approval_request?.proposed_limits?.cost)} ·{" "}
            {run.approval_request?.proposed_limits?.tokens} tokens ·{" "}
            {run.approval_request?.proposed_limits?.steps} steps ·{" "}
            {run.approval_request?.proposed_limits?.pages} pages
          </p>
          <div className="actions">
            <button className="primary" onClick={() => onApproval(true)}>
              Approve new limits
            </button>
            <button className="secondary" onClick={() => onApproval(false)}>
              Decline & stop
            </button>
          </div>
        </div>
      )}
      <div className="trace-console">
        {events.length ? (
          events.slice(-30).map((event, i) => (
            <div key={i}>
              <time>{new Date(event.ts).toLocaleTimeString()}</time>
              <strong>{event.agent}</strong>
              <span>{event.decision || event.tool || event.kind}</span>
              {event.cache_hit && <em>cached</em>}
              {event.error && (
                <span className="trace-error">{readableTraceError(event)}</span>
              )}
            </div>
          ))
        ) : (
          <p>Waiting for the first agent event…</p>
        )}
      </div>
    </section>
  );
}
export function VerdictCard({
  result,
  onWhatif,
  onChallenge,
}: {
  result: Any;
  onWhatif?: () => void;
  onChallenge?: (claim: string, ids: string[]) => void;
}) {
  const [challenge, setChallenge] = useState(false);
  const aggregateWithheld = result.verdict === "INSUFFICIENT_EVIDENCE" && result.score == null;
  const scoredDimensions = (result.scores || []).filter((score: Any) => score.score != null);
  const scoredWeight = scoredDimensions.reduce(
    (total: number, score: Any) => total + Number(result.weights?.[score.dimension] || 0),
    0,
  );
  const provisionalScore = scoredWeight
    ? (scoredDimensions.reduce(
        (total: number, score: Any) =>
          total + Number(result.weights?.[score.dimension] || 0) * score.score / 5,
        0,
      ) / scoredWeight) * 100
    : null;
  const provisionalConfidence = scoredWeight
    ? scoredDimensions.reduce(
        (total: number, score: Any) =>
          total + Number(result.weights?.[score.dimension] || 0) * score.confidence,
        0,
      ) / scoredWeight
    : null;
  const showProvisional = aggregateWithheld && provisionalScore != null;
  return (
    <section className="panel verdict-card">
      <div className="section-heading">
        <div>
          <div className="eyebrow">
            THE EVIDENCE-BASED VERDICT{" "}
            {result.version && `· VERSION ${result.version}`}
          </div>
          <h2>
            {result.verdict === "GO"
              ? "A direction worth pursuing."
              : result.verdict === "PIVOT"
                ? "A promising idea. A sharper focus."
                : result.verdict === "NO-GO"
                  ? "A reason to rethink."
                  : "More evidence. A better decision."}
          </h2>
        </div>
        <VerdictBadge value={result.verdict} />
      </div>
      <p>{result.reason}</p>
      <div className="verdict-summary">
        <div>
          <strong>
            {result.score != null
              ? result.score.toFixed(1)
              : showProvisional
                ? provisionalScore!.toFixed(1)
                : "—"}
            <small>/ 100</small>
          </strong>
          <span>
            {showProvisional
              ? `Provisional weighted score · ${scoredWeight}% of dimensions`
              : aggregateWithheld
                ? "Weighted score withheld"
                : "Weighted score"}
          </span>
        </div>
        <div>
          <strong>
            {result.score != null
              ? Math.round(result.confidence * 100)
              : showProvisional
                ? Math.round((provisionalConfidence || 0) * 100)
                : "—"}
            {(result.score != null || showProvisional) && <small>%</small>}
          </strong>
          <span>
            {showProvisional
              ? "Confidence across scored dimensions"
              : aggregateWithheld
                ? "Overall confidence not calculated"
                : "Confidence"}
          </span>
        </div>
        <div>
          <strong className="stability">{result.stability}</strong>
          <span>{result.sensitivity?.flipped || 0} sensitivity flips</span>
        </div>
      </div>
      {aggregateWithheld && (
        <div className="info-box">
          {showProvisional
            ? `The hard evidence gate still withholds the final verdict. This provisional score is normalized over the ${scoredWeight}% of dimension weight with numeric scores; confidence is for those dimensions only. It does not replace the final aggregate.`
            : "The evidence gates stopped the aggregate calculation. Dimension scores below are provisional; the missing evidence requirements are shown in the gate details."}
        </div>
      )}
      <h3>First, the hard gates</h3>
      <div className="gates">
        {Object.entries(result.gates || {}).map(([key, value]) => {
          const gate = value as Any;
          return (
            <div key={key} className={"gate " + gate.status}>
              <span>
                {gate.status === "pass" ? (
                  <Check size={16} />
                ) : gate.status === "fail" ? (
                  <X size={16} />
                ) : (
                  <Search size={16} />
                )}
              </span>
              <strong>{key}</strong>
              <small>{gate.reason}</small>
            </div>
          );
        })}
      </div>
      <h3>Six dimensions. One clear picture.</h3>
      <div className="dimensions">
        {(result.scores || []).map((s: Any) => (
          <div className="dimension" key={s.dimension}>
            <div>
              <strong>{names[s.dimension]}</strong>
              <span>
                {s.score == null ? "Abstained" : s.score.toFixed(1) + " / 5"}{" "}
                <small>· weight {result.weights?.[s.dimension]}%</small>
              </span>
            </div>
            <div className="bar-track">
              <span style={{ width: (s.score || 0) * 20 + "%" }} />
            </div>
            <p>{s.reason}</p>
            <small>
              {Math.round(s.confidence * 100)}% confidence ·{" "}
              {s.evidence_ids?.length || 0} citations
            </small>
          </div>
        ))}
      </div>
      {result.what_would_make_go?.length > 0 && (
        <div className="info-box">
          <h3>What would make this GO?</h3>
          {result.what_would_make_go.map((change: Any, i: number) => (
            <p key={i}>
              {names[change.dimension]}: {change.from} → {change.to}.{" "}
              {change.change}
            </p>
          ))}
        </div>
      )}
      {result.sensitivity?.changes?.length > 0 && (
        <details>
          <summary>What changes the verdict?</summary>
          {result.sensitivity.changes.map((s: Any, i: number) => (
            <p key={i}>
              {s.parameter} {s.change} → {s.verdict} ({s.score})
            </p>
          ))}
        </details>
      )}
      <div className="actions">
        {onWhatif && (
          <button className="primary" onClick={onWhatif}>
            Explore a better version <GitBranch size={16} />
          </button>
        )}
        {onChallenge && (
          <button
            className="secondary"
            onClick={() => setChallenge(!challenge)}
          >
            Challenge a claim <ShieldCheck size={16} />
          </button>
        )}
      </div>
      {challenge && onChallenge && (
        <form
          className="challenge-form"
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            onChallenge(
              String(f.get("claim")),
              String(f.get("ids"))
                .split(",")
                .map((s) => s.trim())
                .filter(Boolean),
            );
          }}
        >
          <label>
            Claim to re-check
            <textarea name="claim" required rows={2} />
          </label>
          <label>
            Evidence IDs (comma separated)
            <input
              name="ids"
              required
              placeholder={result.evidence?.[0]?.evidence_id}
            />
          </label>
          <button className="secondary">Ask the critic</button>
        </form>
      )}
      <details>
        <summary>
          Inspect the source evidence ({result.evidence?.length || 0})
        </summary>
        {result.evidence?.map((e: Any) => (
          <EvidenceItem evidence={e} key={e.evidence_id} />
        ))}
      </details>
      <div className="verdict-version">
        {result.versions?.engine} · rubrics {result.versions?.rubrics} ·{" "}
        {result.scoring_mode} scorer {result.cache_hit && "· cache hit"}
      </div>
    </section>
  );
}
function EvidenceItem({ evidence: e }: { evidence: Any }) {
  return (
    <article className="evidence-item">
      <div>
        <span className="badge neutral">{e.source}</span>
        <code>{e.evidence_id}</code>
      </div>
      <a href={e.url} target="_blank" rel="noreferrer">
        {e.name}
        <ArrowUpRight size={15} />
      </a>
      <blockquote>{e.quote}</blockquote>
      <small>
        Fetched {new Date(e.fetched_at).toLocaleDateString()} · {e.kind}
      </small>
    </article>
  );
}
const root = document.getElementById("root");
if (root) createRoot(root).render(<App />);
