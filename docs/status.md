# Implementation status

Date: 29 November 2026, Asia/Karachi. This document distinguishes implemented code from demonstrated outcomes.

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
| Discover debate | Baseline only | Evidence-derived proposals and bounded critique; complete model-driven debate remains |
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
| Report PDF and required screenshots | Requires final assembly | Checklist below |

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
- [ ] Report PDF, at most 10 pages excluding screenshots.
- [ ] Three decision records, AI-usage log, signed contribution table.

The interface/Jenkins screenshots and machine-readable verification receipts are already saved. The remaining checklist is for the final academic submission, including actual teammate review/contributions, merge-conflict evidence, any required terminal/GitHub screenshots, human labels and a trained-model comparison. Four decision records and the AI log are present; contribution signatures are intentionally blank.

## Next work

1. Open **Annotation lab** and create the 12-case pilot. Curate the context and relevant excerpts, label the six dimensions, and add your registered teammate for evaluation review. Expand the bank to reach at least 300 training rows and 60 independently checked evaluation rows; the full bank supports 408/72. Earlier standalone files remain unlabeled legacy drafts. Do not call drafts or practice labels training examples.
2. Run the LoRA/QLoRA pipeline with at least 300 training examples after the idea-level holdout. Compare base/fine-tuned/hosted models and activate the validated scorer. Complete the model-driven Discover debate rather than relying on its current templates.
3. Label separate verdict tuning/test cases, calibrate weights/thresholds, and save before/after confusion matrices.
4. Collect remaining platform/merge-conflict evidence, finish the report and obtain real teammate review/contributions. After review and merge, switch the configured Jenkins delivery branch to protected main.

## Limits to explain

The source corpus favors Python/developer tools and includes metadata-only product cards. Source count is not relevance or truth. Stack Exchange is an explicitly disclosed alternative third public source. Independent keys and exact-text deduplication do not fully identify cross-platform syndication.

The portable local fallback uses lexical hashed vectors, not semantic embeddings. The KB container uses a real local semantic model. The critic's extractive check is deliberately conservative and cannot validate arbitrary paraphrases. Training scripts are not evidence of successful training or improved accuracy.

Run state survives process restarts. A gracefully interrupted run returns to queued; a forcibly interrupted running run is reclaimed after 15 minutes without a checkpoint. Unknown provider charges are conservatively retained. Long-running schema-changing migrations require a separate production migration strategy.
