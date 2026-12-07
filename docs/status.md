Report interpretation and screenshot audit: updated report10 pages, separate appendix56 pages. All22 requested screenshot categories are represented, with source/image/page checks and provenance in docs/screenshot-coverage.md. Fresh inventory confirms18 long-running pods/workloads ready; historical Jobs retained. Labels/predictions unchanged; reference disagreement is unadjudicated, not proof of model error.

Current verified Discover completion: run_1c9e9e35a195284d5448, 3 ideas; real browser checks passed on main0a7ff42 / Jenkins40 SUCCESS. PR62/65 recovery fixes preserve guards. Actual hours/signatures and grader access remain manual. Older quota-blocked entries below are historical.

# Implementation status

Current follow-up: PR57 repaired the missing M8-to-M5 internal route and preserved direct-egress isolation. PR59/60 completed the actual two-branch conflict exercise. Jibran's authorized review is posted; Alishba's relayed finding was explicitly authorized and posted under her account; both reviews are labelled post-merge. Names/rolls are user-confirmed; hours/signatures stay blank. Current Discover browser attempts remain quota-blocked (Groq200k/day observed limit); no successful new run or accuracy improvement is claimed. See artifacts/discover-browser-followup-v1/summary.json.

Latest verified delivery checkpoint (7 December): main3369f65 passed backend/frontend/containers and Jenkins36 SUCCESS. Current report is ten pages, separate appendix49 pages, contribution declaration one page. Both actual reviews and the deliberate conflict are recorded. Remaining: adequate provider quota for complete current Discover browser acceptance, actual hours/signatures and grader access. Older dated entries below are historical snapshots and do not override this status.

Latest browser update (7 December): actual Validate, exact-source challenge, version-two, history and trace checks passed after resuming persisted runs. Both verdicts are INSUFFICIENT_EVIDENCE; version two uses hosted fallback and all six scores are null. An earlier HTTP502 during Jenkins28 rollout remains recorded. This is functional acceptance of those screens, not scorer-quality acceptance or fresh Discover browser coverage. See `docs/validation/model-browser-summary-20261207.json`.

## Measured verdict calibration update: 7 December 2026

The user-completed review produced 24 accepted cases, split by idea family into
12 tuning and 12 evaluation cases. The saved adapter completed 144 T4 inference
requests without retraining. All 27 calibration candidates tied at 6/12 tuning
agreement; minimum-change selection retained the existing rules. Held-out
agreement stayed at 5/12 (41.7%), with 10 INSUFFICIENT_EVIDENCE and 2 NO-GO outputs.
No GO or PIVOT was predicted. The zero unsafe-GO count is therefore not evidence
of good discrimination. Strict output validity was 87/144; 57 failed after retry.

Actual raw predictions, settings, input/archive hashes, tuning selection, before/
after confusion matrices and case outcomes are in `artifacts/verdict-calibration-v1/`.
`eval/verdict_labels.json` contains the 12 held-out model-derived inputs only.
No human labels, scorer training data, weights, gate order or thresholds changed.
This completes the calibration experiment requirement with documented poor
results; fresh browser acceptance, real teammate evidence/signatures and the
updated final report remain separate tasks. Older checklist entries below may
describe the pre-experiment state; see the continuation brief for the full handoff.

Latest delivery result: Jenkins build 13 passed tests, retrieval gate, frontend checks, module builds, vulnerability scanning, registry push, Kubernetes rollout and real application smoke. The job tracks main, its agent is online, corrected bootstrap refreshed scoped credentials in place, and normal polling/scheduling is enabled. See artifacts/jenkins-main-restoration/delivery-build-13.json. This releases the baseline application; final trained-model Kubernetes serving, human verdict calibration, retrieval human review and final submission evidence are still pending. Earlier failed delivery and unavailable-cluster notes below describe prior states.

Latest runtime follow-up: the isolated real-model Validate workflow now completed without HTTP read timeouts (367.98 seconds, $0.00684392 reported hosted cost, 45,608 accounted tokens), returning INSUFFICIENT_EVIDENCE with six abstentions. Changed-effort what-if version 2, history/versions, metrics/drift and an evidence-backed challenge passed. The original failed Discover API run was resumed via the engine after its validator fix and completed with three provisional ideas; no effort was supplied and no fresh browser or numeric-score-quality acceptance is claimed. See artifacts/app-integration-followup-v1/acceptance.json. Jenkins/registry/agent and the existing cluster were restored; live SCM is main and verification build 10 passed. Automatic delivery builds exposed stale credential/bootstrap problems; corrected bootstrap applied in place and delivery is being rechecked. Earlier failure notes below are historical. Human calibration and final deployed-model verification remain incomplete.

Latest integration acceptance: PRs #26 (Alishba: scorer validation/runtime) and #27 (Jibran: Compose wiring) are merged. Main commit 974a528 passed required CI (run 47662741888). GitHub publishing has resumed. The isolated full-app CPU test passed UI serving, registration, profile retrieval and submission, but failed acceptance during parallel scoring: malformed abstentions triggered retries and a queued call exceeded 300 seconds. Full integration is not complete; request scheduling/timeouts need correction. No hosted credentials were used in this test. The configured Kubernetes API refused connection. See artifacts/app-local-model-v1/progress.json. Historical paused-publication and one-prompt smoke notes below describe earlier stages.

Current next step (local work; GitHub publishing paused): the merged serving archive is verified and the trained model is running in an isolated local CPU container. Both health/readiness endpoints returned 200, direct /score returned a schema-valid abstention in 41.48 seconds, and the application M10 -> M5 -> runtime path passed in about 41.7 seconds. All eight archived files matched their manifest hashes. CPU float32 is used because this laptop exposes AVX2 without native float16 support; a Docker memory sample was about 6.1 GiB under an 8 GiB cap. This verifies one validation-case serving smoke, not accuracy improvement or the complete UI/deployed stack. The default application model mode has not been activated globally. Full Discover/Validate integration, human verdict calibration and final delivery/report evidence remain pending. Evidence: artifacts/scorer-serving-v2/. No more Colab work is needed for this packaging step.

Latest decoding validation: on the same 36 validation cases, neutral repetition penalty produced numeric scores on 30/33 numeric references and within-one agreement on 20/33 (60.6%), with only 1/3 required abstentions correct. This is validation evidence, not updated final-test accuracy. Original test results remain preserved. No further optional ML experiments are currently planned.

Latest validation follow-up: the completed user-run Colab handoff produced all 72 paired adapter responses with unchanged weights. Clarification reduced numeric coverage from 17/33 to 1/33 and within-one agreement from 13/33 to 1/33, with eight malformed abstentions. The experimental prompt is rejected for the adapter; the runtime default and original test report remain unchanged. See [the diagnosis](scorer-validation-diagnosis.md). The model remains inactive.

Latest GPU execution and final comparison: Qwen2.5-1.5B QLoRA completed two epochs on a Tesla T4 with the unchanged reviewed 672/156/144 split. The selected checkpoint has validation loss 0.122317; its adapter is preserved locally with verified hashes. All three models attempted the same fixed 60 hand-checked test tasks. Fine-tuning achieved 59/60 schema-valid responses, but numeric coverage was 23/50 and within-one agreement was only 17/50 (34%), below the training-only modal-score diagnostic (62%). Excessive abstention is the main observed failure. Base and Groq outputs failed the strict task format; Groq also had one retained API failure. **The trained model is not activated.** See the [execution report and limitations](scorer-training-run.md). This supersedes historical no-training statements below.

Latest review confirmation: the user confirms all dataset labels were reviewed and Jibran and Alishba checked final-test cases. The [reviewed snapshot](../data/training/scorer-natural-v4-reviewed/README.txt) passes the actual [PDF requirements](training-requirements.md): 672 train / 156 validation / 144 checked test examples. Review dates and separately named peer records are not mandatory. Earlier arbitrary per-dimension/split coverage and percentage gates are advisory diagnostics; quality limitations are retained. No training or empirical accuracy is claimed. This supersedes the historical draft-only status below.

6 December 2026 label follow-up: [972 AI draft scores](../data/training/scorer-natural-v4-draft/README.txt) now cover the 162 natural proposals, with 75 deliberate abstentions (7.7%). New-only source grouping yields 672 train / 156 validation / 144 test rows. The separate [scored workbook](../artifacts/Natural-Proposals-v4-Scored-Review.xlsx) shows assumptions, six-score case overview, reasons, exact excerpts and an editable review export. No human checks or training are claimed. Remaining evidence/anchor/class-dominance warnings are real blockers, not waived checks; review and correct these labels before final dataset freeze. Older pools/banks and the user-edited curation workbook remain preserved.

6 December 2026 freeze audit: **dataset not frozen for final training**. A title-suffix-only lookup learned from v3 training labels predicts 115/144 final-test labels (79.86%) and 100% competition/differentiation, so balance and family separation alone are insufficient. The user reports manual review of v3; its files and review metadata are preserved. New [natural-source curation material](../data/curation/natural-proposals-v4/README.txt) contains 162 candidates (126 public problem/feature requests + 36 existing YC concepts) and 972 **unlabeled** tasks with 289 selected YC/GitHub/Stack Exchange source/context cards. Proposed new-only splits are 678 train / 144 validation / 150 final-test tasks across 76 connected source groups. This is an expansion pool, not a corrected training-ready bank: case design, semantic source review, actual labels, selective abstentions, independent test review and a final audit remain. No training or improved accuracy is claimed.

Balanced v3 follow-up: [the review bank](../data/training/scorer-balanced-v3/README.txt) now has **1,152 AI draft rows: 864 train / 144 validation / 144 test**, with 192 proposed scenarios grouped into 24 independent research families. Each dimension in every split contains 0â€“5, low/middle/high cases and 12.5% abstention; no class exceeds 35%. It uses the selected YC/GitHub/Stack Exchange sources, with 265 selected source/provenance records and explicit hypothetical scope/profile conditions. High competition-room cases are bounded inventory exercises, not verified global competitor absence. Train/validation/test share neither families nor source cards. The [workbook](../artifacts/Scorer-Balanced-v3-Review.xlsx), 60-row independent-review queue and [GPU bundle](../artifacts/scorer-balanced-v3-gpu.zip) are prepared. All rows fit 3,072 tokens (maximum 2,660). Counts/structural coverage now exceed project minimums, but **zero genuine human checks**, source-use/relevance review and empirical model evaluation remain blockers. The trainer now keeps final-test data out of fitting and validation loss. Old pilots and HN banks remain untouched.

Dataset AI audit follow-up: the original 60-row pilot is insufficient for training (48 train / 12 evaluation, zero human checks and missing numeric coverage). All 59 saved excerpts matched cached sanitized M5 responses, but 17/19 issues were closed, 16/20 questions answered, and 35/39 dated sources older than two years. The original had 54 examples over 2,048 tokens (maximum 2,618). A separate [audited workbook](../artifacts/YC-Pilot-Audited-Review.xlsx) and [audited dataset](../data/training/yc-pilot-audited-v2/README.txt) correct context/citations and fit all 60 examples within 2,048 (maximum 1,860). Numeric judgments still need manual review. Minimum count expansion: 50 additional complete idea cases; practical plan: 100 distinct cases / 600 rows with separate train, validation and final-test families. No model training or human checking is claimed.

Dataset follow-up, 5 December: the user selected YC, GitHub and Stack Exchange. A separate [ten-case pilot](../data/training/yc-pilot-v1/README.txt) and [review workbook](../artifacts/YC-Pilot-Review.xlsx) contain 60 AI draft rows (48 training / 12 evaluation), real short source excerpts, citation/provenance records and zero human checks. YC uses the unofficial yc-oss mirror. Thirty competition/differentiation/risk rows abstain pending better evidence and assessment. The pilot does not meet full training counts, class coverage or human review requirements; the older HN bank is preserved. Alishba's account now has verified repository write access.

Two-person module ownership, remaining task assignments, cross-review duties and completion criteria are recorded in [contributions.md](contributions.md). Assigned ownership is separate from the still-pending evidence of actual student contributions.

## Audit: 5 December 2026 (Asia/Karachi)

Compared against all six pages of `Project (1).pdf` and all eight pages of `Project_Guide.pdf`. This audit separates source implementation, saved deployment evidence, and still-missing academic results.

Current local verification: **95 backend tests and 2 UI component tests pass**; production UI build, Ruff, configured mypy (two files), retrieval gate, and structural validation of 99 Kubernetes objects pass. Dependency audit reports zero vulnerabilities. Lexical retrieval reproduces Recall@5 **0.90**, MRR **0.7375** on 20 AI-authored queries. These are local checks, not a new Kubernetes deployment or live-model experiment.

| PDF requirement | Verified state | Work still required |
| --- | --- | --- |
| U1-U10: accounts, profiles, Discover/Validate, live progress, approval, verdicts, what-if, challenge, history/comparison | Implemented baseline, with saved browser receipts | Recheck against the final deployed model; extractive challenge and model-free default remain limited |
| M1-M9, M11-M14 service architecture, deterministic rules, AgenticOps and delivery | Source present; historical Kubernetes, network isolation, rollout/rollback and Jenkins receipts exist | Refresh final deployment evidence; verify current Jenkins service and delivery branch |
| M6/M6i: at least 1,500 cards / three sources | 1,545 packaged cards: HN 153, GitHub 692, Stack Exchange 700 | Disclose alternate third source and developer-topic bias |
| At least 20 retrieval queries | 20 AI-authored queries; lexical 0.90 / 0.7375, historical semantic 0.95 / 0.90 | Human-check relevance; guide requests hand-written queries; current 0.75 gate is below the measured baseline and needs a justified policy |
| M8 bounded model debate | Local source and recorded-response tests pass | Deploy follow-up and evaluate with a real configured model |
| M10/M10t training data | 624 AI draft rows, 528 train / 96 evaluation, disjoint families; export/training safety checks present | Confirm context, fill missing score anchors and genuinely check at least 60 held-out rows; **zero human checks exist**, including in `reviewed-annotations.jsonl` |
| Fine-tuned 1B-3B scorer in its own container | Training/serving pipeline only | Run GPU LoRA/QLoRA, record settings/losses, merge and serve weights, measure resources, deploy and verify fallback |
| Base / fine-tuned / hosted comparison | Not performed | Report MAE, within-one accuracy, JSON/citation validity, latency/cost and one failure case on checked held-out data |
| Human verdict calibration | `eval/verdict_labels.json` is empty | Independently label separate ideas, tune on a disjoint set, retain before/after confusion matrices and false-GO errors |
| Protected main, PRs and green CI | PR #1 open at audit start; main at bootstrap `69e3a62`, feature at `0e94c86`; latest feature CI green | Publish verified local changes, merge after all checks, verify main CI; Jenkins must then track main |
| Two real contributors / peer reviews / deliberate conflict | Contribution table pending; no conflict PR evidence found | Both students must contribute and review; link tasks to PRs, resolve a real deliberate conflict in a PR and capture it |
| Final submission | Eight-page report draft, 22-page screenshot appendix, four decision records and AI log present | Insert actual experiments, refresh missing GitHub/platform captures, complete signed contribution table and grader access |

The user authorized regular development commits and automatic feature-to-main merging after green checks, and explicitly removed review approval as a merge condition. Required CI checks must remain enabled. This differs from Guide section 4.2's teammate-review merge rule; genuine peer review remains outstanding for academic compliance. Future agents should follow `AGENTS.md` and never invent reviews or experimental results.

Priority order: (1) preserve and publish verified local work and establish green main; (2) real annotation checks and score coverage; (3) GPU training, serving and three-model evaluation; (4) independent verdict calibration; (5) final deployment and submission evidence. The sections below retain historical evidence and dates.

Date: 30 November 2026, Asia/Karachi. This document distinguishes implemented code from demonstrated outcomes.

The baseline application is deployed at **http://localhost:8088**. Final verification passed **61 backend tests, 2 UI component tests and 12 real Chromium scenarios**. The saved cluster snapshot contains 19 healthy pods across 17 workload types, including gateway autoscaling to three replicas. Network isolation, a controlled failed rollout/rollback, persistent trace export and deterministic replay were verified. See [validation/verification.json](validation/verification.json), [validation/browser.json](validation/browser.json), and [screenshots](screenshots/README.md).

The packaged snapshot contains 1,545 real cards. Its measured semantic retrieval result is Recall@5 **0.95**, MRR **0.90**, on the same 20 AI-authored queries used for the lexical baseline. The live refresh test additionally fetched eight real API pages across three sources, paused for four approvals, and made no paid model calls. The live catalog can therefore exceed the packaged snapshot count.

Follow-up Discover correction: a real Cooking run returned no ideas because its retrieved evidence contained only products. Discover now retrieves questions separately and, when none are available, performs one budgeted topic-specific public Q&A search. Cooking/food, fitness, gardening, travel and photography route to their corresponding communities; other searches use Stack Overflow. Unsupported topics can still return an explicit empty state. The expanded backend suite passes 65 tests, including source selection, product crowding, budget pause/resume and honest empty results.

The live Cooking regression produced three visible opportunities from 12 newly collected questions, using one API page and zero paid-model cost. See [the cold-search receipt](validation/discovery-cold-search.json). The interface also brings completed results into view below the workflow log; [the repeat browser check](validation/discovery-fix.json) verifies visibility using the stored question evidence.

CI/CD is now exercised: Jenkins #1 demonstrates a controlled retrieval-gate failure; #2 completes build/push/rollout/smoke; #3 completes three-source ingestion and live-KB nightly evaluation (Recall@5 0.95); #4 completes the final release including the fixable-critical image scan. All 68 backend tests pass. GitHub Actions has a genuine green run and an isolated controlled failing run; its demonstration PR was closed without merging. See [CI/CD operations](ci-cd.md) and [Jenkins receipts](validation/jenkins.json). This local development delivery does not replace required teammate approval of protected main.

| Requirement | Status | Evidence / remaining work |
| --- | --- | --- |
| Profile, login, history, comparison | Implemented | API integration tests and React interface |
| Validate and Discover | Implemented baseline | Four scorer groups; default abstentions on judgment-only dimensions |
| Deterministic verdict engine | Implemented and tested | Gate/threshold boundaries, PDF worked example, sensitivity, what-if targets |
| Real knowledge base | Collected | 1,545 deduplicated records across HN, GitHub, Stack Exchange |
| Retrieval evaluation | Both backends measured | Lexical Recall@5 0.90/MRR 0.7375; semantic Recall@5 0.95/MRR 0.90; human relevance review pending |
| Semantic retrieval | Deployed and verified | Local BGE ONNX model, persisted vectors and hybrid reranking |
| Live events, approval, clarification | Implemented and tested | SSE and persisted pause/resume; budget reservations cannot oversubscribe |
| Challenge | Conservative implementation | Exact supporting excerpts; unsupported matching score reasons are removed and engine reruns |
| Discover debate | Implemented; live model evaluation pending | Offline templates remain the default. Configured model mode proposes, checks objections, revises/drops; one round, bounded retries/fallback and resumable stages |
| Fine-tuning | Pipeline implemented, not trained | Annotation export, validation, idea-level split, LoRA/QLoRA training, merge, serving and comparison |
| Annotation workspace | Deployed and browser-verified | Private team batches, curated context, rubrics, citations, peer review and practice-data exclusion; human labeling remains |
| 300 labels / 60 human checks | Not completed | Exported annotation tasks are explicitly unlabeled and do not satisfy this requirement |
| Base / fine-tuned / hosted comparison | Not completed | Requires actual model predictions and human-checked held-out labels |
| Human verdict tuning | Not completed | Separate label file intentionally empty; no fabricated matrices |
| Traces, budgets, cache, metrics | Implemented | JSON logs + SQL persistence; Redis cache with SQL fallback; checkpoint reuse |
| Drift reports and replay | Implemented baseline | Coverage/distribution report; deterministic verdict replay from recorded results |
| Containers and Kubernetes | Deployed and verified | Healthy workloads, source refresh, probes, HPA, persistent traces, egress restriction, rollback and smoke test |
| GitHub Actions | Verified on the private implementation PR | Backend, frontend and container checks; protected main requires checks and a teammate review |
| Jenkins | Deployed and verified | Separate agent, authenticated registry, immutable delivery, image gate, smoke test, controlled failing gate and live nightly evaluation |
| Contributions and reviews | Requires both students | No synthetic commits/reviews/signatures |
| Report PDF and required screenshots | Draft assembled; final evidence incomplete | Eight-page report and separate 22-page captioned screenshot appendix; missing experiments/captures are explicit |

## Submission evidence

Annotation follow-up: Jenkins #7 delivered the private annotation workspace. The expanded suite passes 77 backend tests; seven actual Chromium annotation scenarios passed using an excluded practice batch. The committed draft bank contains 80 cases (480 potential dimension examples), with a 12-case pilot, fixed family-level splits, contextual editing, selected citations, revision checks, audit history, separate-account evaluation review and guarded JSONL export. The automated check created zero qualifying training or human-review rows. See [annotation instructions](annotation-guide.md), [browser receipt](validation/annotations.json) and [delivery receipt](validation/annotation-release.json).

- [ ] Protected main; real PR with required checks; review by the other member.
- [ ] Deliberate merge conflict resolved in a PR.
- [x] Green and failing GitHub Actions runs; isolated fault-injection PR closed without merging.
- [x] Green and controlled failing Jenkins runs; delivery/nightly screenshots and artifacts saved.
- [ ] All required pods; rollout and rollback.
- [ ] NetworkPolicy: external request blocked from non-M5, allowed from M5.
- [ ] Profile, Discover, verdict, challenge, what-if v2, insufficient evidence.
- [ ] Trace, metrics dashboard, drift report.
- [ ] Retrieval result and actual three-model comparison.
- [x] Report PDF draft, at most 10 pages excluding screenshots (eight pages; experiment gaps explicitly marked).
- [ ] Three decision records, AI-usage log, signed contribution table.

The interface/Jenkins screenshots and machine-readable verification receipts are already saved. The remaining checklist is for the final academic submission, including actual teammate review/contributions, merge-conflict evidence, any required terminal/GitHub screenshots, human labels and a trained-model comparison. Four decision records and the AI log are present; contribution signatures are intentionally blank.

## Next work

1. Open **Annotation lab** and create the 12-case pilot. Curate the context and relevant excerpts, label the six dimensions, and add your registered teammate for evaluation review. Expand the bank to reach at least 300 training rows and 60 independently checked evaluation rows; the full bank supports 408/72. Earlier standalone files remain unlabeled legacy drafts. Do not call drafts or practice labels training examples.
2. Run the LoRA/QLoRA pipeline with at least 300 training examples after the idea-level holdout. Compare base/fine-tuned/hosted models and activate the validated scorer. Deploy and evaluate the new model-driven Discover debate against an actual configured model.
3. Label separate verdict tuning/test cases, calibrate weights/thresholds, and save before/after confusion matrices.
4. Collect remaining platform/merge-conflict evidence, finish the report and obtain real teammate review/contributions. After review and merge, switch the configured Jenkins delivery branch to protected main.

## 30 November follow-up

M8 now supports a single model-driven debate round in hosted/local modes. Proposal, objection and resolution schemas reject unknown citations and invalid candidates. Only extractively supported objections can justify dropping an idea. Revisions retain real gap citations; models never set verdicts. Successful stages are saved under run/profile/evidence/model/prompt fingerprints and reused after budget pauses. Local calls retry once before hosted fallback. Ten recorded-response tests cover orchestration, empty/defeated results, malformed responses, unsupported objections, citation rejection, fallback and pause/resume. Actual live-model quality and delivery of this change remain unverified.

Local verification passed **87 backend tests**, **two UI tests**, the production build, Ruff, the configured mypy checks and basic validation of **99 Kubernetes objects**. Lexical retrieval reproduced Recall@5 **0.90**, MRR **0.7375** on 20 queries. See [the local-source receipt](validation/completion.json); these checks do not replace the historical cluster/browser receipts.

The report is [report.pdf](report.pdf), with editable prose in `report-source.json`; the separate [screenshot appendix](screenshot-appendix.pdf) packages 22 existing captures with captions. Rebuild using `python -m scripts.build_report` after installing `requirements-report.txt`. Its eight body pages satisfy the page limit, but missing training, human calibration, signatures and final screenshots still prevent a complete academic submission. Existing platform receipts describe 29 November. Docker was unavailable during this follow-up, so no new deployment or live-cluster verification is claimed.

## Limits to explain

Offline dataset follow-up: [the GPU bundle](../artifacts/gpu-training-bundle.zip) contains 624 AI-labeled drafts (528 train / 96 evaluation; 104 cases across 25 disjoint families). It includes an editable review CSV, raw annotations, source provenance, chat-format previews and a Colab notebook. There are **zero human checks**. At least 60 genuine held-out checks and context inspection remain required. The manifest lists missing score anchors; the new bank is not evidence of complete class coverage or human labeling. See [the training guide](../jobs/finetune/README.md). Qwen token audit measured a maximum of 1,734 tokens; the trainer now defaults to 2,048 and refuses silent target truncation. The original UI draft bank is preserved.

The source corpus favors Python/developer tools and includes metadata-only product cards. Source count is not relevance or truth. Stack Exchange is an explicitly disclosed alternative third public source. Independent keys and exact-text deduplication do not fully identify cross-platform syndication.

The portable local fallback uses lexical hashed vectors, not semantic embeddings. The KB container uses a real local semantic model. The critic's extractive check is deliberately conservative and cannot validate arbitrary paraphrases. Training scripts are not evidence of successful training or improved accuracy.

Run state survives process restarts. A gracefully interrupted run returns to queued; a forcibly interrupted running run is reclaimed after 15 minutes without a checkpoint. Unknown provider charges are conservatively retained. Long-running schema-changing migrations require a separate production migration strategy.
