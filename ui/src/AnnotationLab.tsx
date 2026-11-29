import { useEffect, useState } from "react";
import { ArrowRight, Check, ClipboardCheck, Download, Plus, Search } from "lucide-react";

type Any = Record<string, any>;
type Props = { api: (path: string, data?: unknown, method?: string) => Promise<any>; user: Any; onDirtyChange: (value: boolean) => void };
const dimensions: Record<string, string> = {
  demand_pain: "Demand & pain", competition: "Competition", differentiation: "Differentiation",
  feasibility: "Feasibility", risk: "Risk", learning: "Learning value",
};
const copy = (value: Any) => JSON.parse(JSON.stringify(value));

export function AnnotationLab({ api, user, onDirtyChange }: Props) {
  const [batches, setBatches] = useState<Any[]>([]), [batch, setBatch] = useState<Any | null>(null);
  const [active, setActive] = useState<Any | null>(null), [busy, setBusy] = useState(false);
  const [error, setError] = useState(""), [notice, setNotice] = useState(""), [dirty, setDirty] = useState(false);
  const [labelsDirty, setLabelsDirty] = useState(false);
  const [focusScores, setFocusScores] = useState(false);
  const [idea, setIdea] = useState<Any>({}), [profile, setProfile] = useState<Any>({}), [labels, setLabels] = useState<Any>({});
  const [projectSkills, setProjectSkills] = useState(""), [studentSkills, setStudentSkills] = useState("");
  const [evidence, setEvidence] = useState<Any[]>([]), [selectedEvidence, setSelectedEvidence] = useState<string[]>([]);
  const [dimension, setDimension] = useState("demand_pain"), [editContext, setEditContext] = useState(true), [confirmed, setConfirmed] = useState(false);
  const [query, setQuery] = useState(""), [found, setFound] = useState<Any[]>([]);
  const [reviewConfirmed, setReviewConfirmed] = useState(false), [reviewNotes, setReviewNotes] = useState("");

  async function action(work: () => Promise<void>) {
    setError(""); setNotice(""); setBusy(true);
    try { await work(); } catch (error) { setError((error as Error).message); } finally { setBusy(false); }
  }
  useEffect(() => { api("/annotations/batches").then(setBatches).catch(error => setError(error.message)); }, [api]);
  useEffect(() => {
    onDirtyChange(dirty);
    const warn = (event: BeforeUnloadEvent) => { if (dirty) { event.preventDefault(); event.returnValue = ""; } };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty, onDirtyChange]);
  useEffect(() => () => onDirtyChange(false), [onDirtyChange]);
  useEffect(() => { if (active) document.getElementById("annotation-editor")?.scrollIntoView({ behavior: "smooth", block: "start" }); }, [active?.id]);
  useEffect(() => {
    if (focusScores && !editContext) {
      document.getElementById("annotation-scores")?.scrollIntoView({ behavior: "smooth", block: "start" });
      setFocusScores(false);
    }
  }, [focusScores, editContext]);

  function hydrate(item: Any) {
    if (item.id !== active?.id) setDimension("demand_pain");
    setActive(item); setIdea(copy(item.idea)); setProfile(copy(item.profile)); setLabels(copy(item.labels));
    setProjectSkills(item.idea.required_skills.join(", ")); setStudentSkills(item.profile.skills.join(", "));
    setEvidence(item.evidence); setSelectedEvidence(item.evidence.map((e: Any) => e.evidence_id));
    setEditContext(!item.context_confirmed); setConfirmed(false); setReviewConfirmed(false); setReviewNotes("");
    setDirty(false); setLabelsDirty(false); setFound([]); setQuery("");
  }
  async function loadBatch(id: string) {
    const next = await api("/annotations/batches/" + id); setBatch(next);
    if (next.cases.length) hydrate(await api("/annotations/cases/" + next.cases[0].id));
  }
  async function refreshCase() {
    const [next, updated] = await Promise.all([api("/annotations/cases/" + active!.id), api("/annotations/batches/" + batch!.id)]);
    setBatch(updated); hydrate(next);
  }
  function canLeave() { return !dirty || window.confirm("Discard your unsaved annotation edits?"); }
  function changeIdea(key: string, value: any) { setIdea({ ...idea, [key]: value }); setDirty(true); }
  function changeProfile(key: string, value: any) { setProfile({ ...profile, [key]: value }); setDirty(true); }
  function changeLabel(value: Any) { setLabels({ ...labels, [dimension]: { ...labels[dimension], ...value } }); setDirty(true); setLabelsDirty(true); }
  async function download(requireReady: boolean) {
    const response = await fetch(`/api/annotations/batches/${batch!.id}/export?require_ready=${requireReady}`, { credentials: "same-origin" });
    if (!response.ok) throw new Error((await response.json()).detail);
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a"); link.href = url; link.download = `${batch!.id}-${requireReady ? "training" : "partial"}.jsonl`; link.click();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }
  const label = labels[dimension] || {}, rubric = batch?.rubrics[dimension];
  const locked = active?.status === "reviewed";
  const memberName = (id: string) => batch?.members.find((member: Any) => member.id === id)?.email || id;

  return <div className="annotation-lab">
    <div className="eyebrow">FROM EVIDENCE TO TRAINING DATA</div>
    <div className="page-title"><div><h1>Teach the scorer.</h1><p>Curate the context, apply the rubric, then let your teammate check the held-out cases.</p></div><ClipboardCheck size={30} /></div>
    {error && <div className="annotation-error" role="alert">{error}</div>}
    {notice && <div className="info-box" role="status">{notice}</div>}
    <section className="panel">
      <div className="annotation-toolbar">
        <label>Your review batches<select aria-label="Review batch" disabled={busy} value={batch?.id || ""} onChange={event => { if (canLeave()) action(() => loadBatch(event.target.value)); }}>
          <option value="" disabled>Select a batch</option>{batches.map(item => <option key={item.id} value={item.id}>{item.name}{item.purpose === "practice" ? " (practice)" : ""}</option>)}
        </select></label>
        <form className="annotation-create" onSubmit={event => {
          event.preventDefault(); const form = new FormData(event.currentTarget); if (!canLeave()) return;
          action(async () => { const next = await api("/annotations/batches", { name: form.get("name"), purpose: form.get("practice") ? "practice" : "annotation" }); setBatches(await api("/annotations/batches")); await loadBatch(next.id); });
        }}>
          <label>Batch name<input name="name" minLength={3} maxLength={100} required defaultValue="Scorer review pilot" /></label>
          <label className="checkbox-row"><input name="practice" type="checkbox" />Practice only; excluded from training</label>
          <button className="primary" disabled={busy}><Plus size={15} />Create 12-case pilot</button>
        </form>
      </div>
      <p className="muted">Draft bank: 80 cases across 20 idea families and four hypothetical student profiles. Each case has six dimensions. Labels start empty.</p>
    </section>
    {!batch && <section className="panel annotation-intro"><ClipboardCheck size={34} /><h2>Start with a small calibration batch.</h2><p>Create the pilot, review its proposed project scopes, then label one dimension at a time. Add your teammate by their registered email for independent evaluation review.</p><p>The full bank supports 408 training rows and 72 evaluation rows. These are potential examples until you complete the work.</p></section>}
    {batch && <>
      {batch.purpose === "practice" && <div className="info-box">Practice workspace. Its labels and reviews never count toward training or human-check minimums, and training export is disabled.</div>}
      <div className="annotation-stats">
        {[ ["Labels saved", `${batch.stats.saved_labels} / ${batch.stats.tasks}`], ["Training rows", `${batch.stats.training_rows} / 300`], ["Peer-checked evaluation", `${batch.stats.reviewed_evaluation_rows} / 60`], ["Awaiting review", batch.stats.needs_review] ].map(([title, value]) => <div className="stat" key={title}><span>{title}</span><strong>{value}</strong></div>)}
      </div>
      <section className="panel annotation-team">
        <div><strong>Your review team</strong><p className="muted">{batch.members.map((member: Any) => member.email).join(" · ")}</p></div>
        {batch.owner_id === user.id && <form className="inline-form" onSubmit={event => { event.preventDefault(); const email = new FormData(event.currentTarget).get("email"); action(async () => { await api(`/annotations/batches/${batch.id}/members`, { email }); setBatch(await api(`/annotations/batches/${batch.id}`)); setNotice("Teammate added. They can open this batch from their account."); }); }}>
          <label>Teammate email<input name="email" type="email" required placeholder="Their registered account email" /></label><button className="outline-pill" disabled={busy}>Add teammate</button>
        </form>}
      </section>
      <div className="annotation-workspace">
        <aside className="panel annotation-queue"><div className="eyebrow">REVIEW QUEUE · {batch.cases.length}</div>
          {batch.cases.map((item: Any, index: number) => <button type="button" disabled={busy} key={item.id} className={`annotation-case ${active?.id === item.id ? "selected" : ""}`} onClick={() => { if (canLeave()) action(async () => hydrate(await api("/annotations/cases/" + item.id))); }}>
            <span>{String(index + 1).padStart(2, "0")} · {item.split}</span><strong>{item.title}</strong><small>{item.profile.hours_per_week * item.profile.weeks_available}h available · {item.status} · {item.saved_labels}/6</small>
          </button>)}
          {batch.cases.length < batch.total_available && batch.owner_id === user.id && <button className="text-button" disabled={busy} onClick={() => action(async () => { await api(`/annotations/batches/${batch.id}/expand`, {}); setBatch(await api(`/annotations/batches/${batch.id}`)); })}>Add remaining {batch.total_available - batch.cases.length} cases <Plus size={14} /></button>}
        </aside>
        {active && <div className="annotation-editor" id="annotation-editor">
          <section className="panel">
            <div className="section-heading"><div><div className="eyebrow">{active.split.toUpperCase()} · {active.group_id}</div><h2>{active.idea.title}</h2></div><span className="annotation-tag">{active.status}</span></div>
            <p className="muted">Idea-family variants stay in the same split. Effort estimates are total team hours; weekly hours already cover the whole team.</p>
            {editContext ? <form onSubmit={event => { event.preventDefault(); action(async () => {
              const skills = (text: string) => text.split(",").map(item => item.trim()).filter(Boolean);
              await api(`/annotations/cases/${active.id}/context`, { revision: active.revision, idea: { ...idea, required_skills: skills(projectSkills) }, profile: { ...profile, skills: skills(studentSkills) }, evidence_ids: selectedEvidence, confirmed }, "PUT"); await refreshCase(); setFocusScores(true); setNotice("Context saved. You can now label the six dimensions.");
            }); }}>
              <fieldset className="annotation-context-fields" disabled={busy}>
              <div className="info-box">{active.context_status}</div>
              <label>Annotation project title<input required value={idea.title} maxLength={160} onChange={event => changeIdea("title", event.target.value)} /></label>
              <label>Project scope<textarea required minLength={20} rows={4} value={idea.description} onChange={event => changeIdea("description", event.target.value)} /></label>
              <div className="annotation-fields"><label>Estimated build hours<input type="number" min="1" value={idea.estimated_hours ?? ""} placeholder="Leave blank if unknown; feasibility must abstain" onChange={event => changeIdea("estimated_hours", event.target.value ? Number(event.target.value) : null)} /></label>
                <label>Project skills<input value={projectSkills} onChange={event => { setProjectSkills(event.target.value); setDirty(true); }} /></label>
                <label>Scenario student skills<input value={studentSkills} onChange={event => { setStudentSkills(event.target.value); setDirty(true); }} /></label>
                <label>Scenario team hours per week<input type="number" min="1" max="100" required value={profile.hours_per_week} onChange={event => changeProfile("hours_per_week", Number(event.target.value))} /></label>
                <label>Scenario weeks available<input type="number" min="1" max="104" required value={profile.weeks_available} onChange={event => changeProfile("weeks_available", Number(event.target.value))} /></label>
                <label>Scenario team size<input type="number" min="1" max="20" required value={profile.team_size} onChange={event => changeProfile("team_size", Number(event.target.value))} /></label>
                <label>Scenario goal<select value={profile.goal} onChange={event => changeProfile("goal", event.target.value)}><option value="course_project">Course project</option><option value="portfolio">Portfolio</option><option value="startup">Startup</option></select></label>
                <label>Scenario compute<select value={profile.compute} onChange={event => changeProfile("compute", event.target.value)}><option value="laptop">Laptop</option><option value="free_gpu">Free GPU</option><option value="paid">Paid compute</option></select></label>
              </div>
              <div className="annotation-evidence-search"><label>Find supporting evidence<input value={query} onChange={event => setQuery(event.target.value)} /></label><button className="outline-pill" type="button" disabled={busy || query.trim().length < 3} onClick={() => action(async () => setFound((await api("/kb/search?q=" + encodeURIComponent(query))).evidence))}><Search size={14} />Search</button></div>
              {found.length > 0 && <div className="annotation-search-results">{found.map(item => <div key={item.evidence_id}><span>{item.name} · {item.source}</span><button type="button" className="text-button" disabled={selectedEvidence.includes(item.evidence_id)} onClick={() => {
                if (selectedEvidence.length >= 6) { setError("Unselect an excerpt before adding another. The model receives at most six."); return; }
                if (!evidence.some(e => e.evidence_id === item.evidence_id)) setEvidence([...evidence, { ...item, quote: item.quote.slice(0, 450) }]);
                setSelectedEvidence([...selectedEvidence, item.evidence_id]); setDirty(true);
              }}>Add excerpt <Plus size={13} /></button></div>)}</div>}
              <div className="annotation-source-list">{evidence.map((item, index) => <article key={item.evidence_id}>
                <label className="checkbox-row"><input type="checkbox" checked={selectedEvidence.includes(item.evidence_id)} onChange={event => { if (event.target.checked && selectedEvidence.length >= 6) { setError("Select at most six excerpts."); return; } setSelectedEvidence(event.target.checked ? [...selectedEvidence, item.evidence_id] : selectedEvidence.filter(id => id !== item.evidence_id)); setDirty(true); }} />E{index + 1} · {item.name}</label>
                <p>{item.quote}</p><a href={item.url} target="_blank" rel="noreferrer">{item.source} · Read source ↗</a><code>{item.evidence_id}</code>
              </article>)}</div>
              <label className="checkbox-row"><input type="checkbox" required checked={confirmed} onChange={event => { setConfirmed(event.target.checked); setDirty(true); }} />I reviewed the scope, student constraints and supplied excerpts.</label>
              <button className="primary" disabled={busy}>Confirm context <ArrowRight size={15} /></button>
              </fieldset>
            </form> : <>
              <p>{active.idea.description}</p><div className="info-box">Student skills: {active.profile.skills.join(", ")} · Project skills: {active.idea.required_skills.join(", ") || "Not specified"} · {active.profile.hours_per_week * active.profile.weeks_available} team hours available · {active.idea.estimated_hours ?? "Unknown"} build hours · {active.profile.compute.replaceAll("_", " ")} · {active.profile.goal.replaceAll("_", " ")}</div>
              <details className="annotation-sources" open><summary>Supplied model evidence · {active.evidence.length} excerpts</summary><div className="annotation-source-list">{active.evidence.map((item: Any, index: number) => <article key={item.evidence_id}><strong>E{index + 1} · {item.name}</strong><p>{item.quote}</p><a href={item.url} target="_blank" rel="noreferrer">{item.source} · Read source ↗</a><code>{item.evidence_id}</code></article>)}</div></details>
              {!Object.keys(active.labels).length && <button className="text-button" onClick={() => { setEditContext(true); setDirty(true); }}>Edit context</button>}
            </>}
          </section>
          {!editContext && <section className="panel" id="annotation-scores">
            <div className="section-heading"><h2>Apply the rubric.</h2><span className="annotation-tag">{Object.keys(labels).length}/6 selected</span></div>
            <p className="muted">Higher scores are more favorable. For risk, a higher score means lower residual risk. Abstain when these excerpts cannot support a judgment.</p>
            <div className="annotation-tabs">{Object.entries(dimensions).map(([key, name]) => <button type="button" disabled={busy} key={key} className={dimension === key ? "active" : ""} onClick={() => setDimension(key)}>{labels[key]?.decision && <Check size={12} />}{name}</button>)}</div>
            <div className="annotation-rubric"><strong>{dimensions[dimension]} · v1</strong><dl>{Object.entries(rubric.anchors).map(([score, description]) => <div key={score}><dt>{score}</dt><dd>{String(description)}</dd></div>)}</dl></div>
            <label>Score for {dimensions[dimension]}<select disabled={locked || busy} value={!label.decision ? "" : label.decision === "abstain" ? "abstain" : String(label.score)} onChange={event => {
              const value = event.target.value;
              if (!value) { const next = { ...labels }; delete next[dimension]; setLabels(next); setDirty(true); setLabelsDirty(true); return; }
              changeLabel(value === "abstain" ? { decision: "abstain", score: null, confidence: 0, evidence_ids: [] } : { decision: "score", score: Number(value), confidence: label.decision === "score" ? label.confidence : "", evidence_ids: label.evidence_ids || [] });
            }}><option value="">Choose a score or abstain</option><option value="abstain">Abstain — insufficient supplied evidence</option>{[0, 1, 2, 3, 4, 5].map(score => <option key={score} value={score}>{score} · {rubric.anchors[String(score)]}</option>)}</select></label>
            {label.decision === "score" && <><label>Confidence for {dimensions[dimension]}<input disabled={locked || busy} type="number" min="0.05" max="1" step="0.05" value={label.confidence ?? ""} onChange={event => changeLabel({ confidence: event.target.value ? Number(event.target.value) : "" })} /></label><fieldset className="annotation-citations"><legend>Which excerpts support this score?</legend>{active.evidence.map((item: Any, index: number) => <label key={item.evidence_id} className="checkbox-row"><input disabled={locked || busy} type="checkbox" aria-label={`Cite evidence ${index + 1} for ${dimensions[dimension]}`} checked={(label.evidence_ids || []).includes(item.evidence_id)} onChange={event => changeLabel({ evidence_ids: event.target.checked ? [...(label.evidence_ids || []), item.evidence_id] : label.evidence_ids.filter((id: string) => id !== item.evidence_id) })} />E{index + 1} · {item.name}</label>)}</fieldset></>}
            {label.decision && <label>Reason for {dimensions[dimension]}<textarea disabled={locked || busy} rows={3} minLength={20} maxLength={2000} value={label.reason || ""} placeholder="Explain what the supplied evidence supports, or which facts are missing. At least 20 characters." onChange={event => changeLabel({ reason: event.target.value })} /></label>}
            <div className="annotation-actions">{!locked && <button className="primary" disabled={busy || !labelsDirty} onClick={() => action(async () => {
              for (const [key, item] of Object.entries(labels) as [string, Any][]) {
                if ((item.reason || "").trim().length < 20) throw new Error(`Explain ${dimensions[key]} in at least 20 characters before saving.`);
                if (item.decision === "score" && (!(item.confidence > 0) || item.confidence > 1 || !item.evidence_ids?.length)) throw new Error(`Add confidence and supporting citations for ${dimensions[key]}.`);
              }
              await api(`/annotations/cases/${active.id}/labels`, { revision: active.revision, labels }, "PUT"); await refreshCase(); setNotice("Labels saved. They survive page reloads.");
            })}>Save labels <Check size={15} /></button>}
              {dirty && <button className="outline-pill" disabled={busy} onClick={() => action(async () => hydrate(await api("/annotations/cases/" + active.id)))}>Discard unsaved edits</button>}
              {Object.keys(active.labels).length > 0 && <button className="text-button" disabled={busy || dirty} onClick={() => action(async () => { await api(`/annotations/cases/${active.id}/reopen`, { revision: active.revision }); await refreshCase(); setNotice("Case reopened. Prior labels remain in the audit history; current labels and review were cleared."); })}>Reopen and clear labels</button>}
              {dirty && <span className="muted">Unsaved changes</span>}
            </div>
            {active.annotator_id && <p className="muted">Labeled by {memberName(active.annotator_id)}{active.reviewer_id ? ` · Reviewed by ${memberName(active.reviewer_id)}` : ""} · Revision {active.revision}</p>}
          </section>}
          {active.split === "evaluation" && active.status === "labeled" && <section className="panel">
            <h3>Independent evaluation review</h3>{active.annotator_id === user.id ? <p>Your teammate must check this case from their own account. Its six labels count toward the human-checked evaluation target only after that review.</p> : <form onSubmit={event => { event.preventDefault(); action(async () => {
              await api(`/annotations/cases/${active.id}/review`, { revision: active.revision, confirmed: reviewConfirmed, notes: reviewNotes }); await refreshCase(); setNotice("Evaluation review recorded and labels locked.");
            }); }}><label>Review notes<textarea required minLength={10} maxLength={2000} value={reviewNotes} onChange={event => { setReviewNotes(event.target.value); setDirty(true); }} /></label><label className="checkbox-row"><input required type="checkbox" checked={reviewConfirmed} onChange={event => { setReviewConfirmed(event.target.checked); setDirty(true); }} />I checked all six labels against the supplied context, evidence and rubric.</label>{labelsDirty && <p className="muted">Save your label revisions first. A different teammate must review revised labels.</p>}<button className="primary" disabled={busy || labelsDirty}>Approve evaluation review <ClipboardCheck size={15} /></button></form>}
          </section>}
          {!!active.audit?.length && <details className="panel"><summary>Case audit · {active.audit.length} events</summary><ul>{active.audit.map((event: Any) => <li key={event.revision}>{event.action.replaceAll("_", " ")} · {memberName(event.actor_id)} · {new Date(event.created_at).toLocaleString()} · revision {event.revision}</li>)}</ul></details>}
        </div>}
      </div>
      <section className="panel annotation-export"><div><h3>Export reviewed data.</h3><p className="muted">Exports include complete training cases and peer-reviewed evaluation cases. The training loader checks the minimum counts and keeps idea families disjoint.</p><p className="muted">{batch.stats.numeric_scores} numeric labels · {batch.stats.abstentions} abstentions. Review score coverage and source relevance before training.</p></div><div className="annotation-actions"><button className="outline-pill" disabled={busy || dirty || batch.purpose === "practice"} onClick={() => action(() => download(false))}><Download size={14} />Download current labels</button><button className="primary" disabled={busy || dirty || !batch.stats.minimum_counts_met} onClick={() => action(() => download(true))}><Download size={14} />Download training dataset</button></div></section>
    </>}
  </div>;
}
