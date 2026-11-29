# Implementation status

Date: 29 November 2026, Asia/Karachi. This document distinguishes implemented code from demonstrated outcomes.

| Requirement | Status | Evidence / remaining work |
| --- | --- | --- |
| Profile, login, history, comparison | Implemented | API integration tests and React interface |
| Validate and Discover | Implemented baseline | Four scorer groups; default abstentions on judgment-only dimensions |
| Deterministic verdict engine | Implemented and tested | Gate/threshold boundaries, PDF worked example, sensitivity, what-if targets |
| Real knowledge base | Collected | 1,545 deduplicated records across HN, GitHub, Stack Exchange |
| Retrieval evaluation | Initial baseline measured | 20 AI-authored queries, Recall@5 0.90, MRR 0.7375; human review pending |
| Semantic retrieval | Implemented | Local BGE ONNX model in KB image; report semantic evaluation separately |
| Live events, approval, clarification | Implemented and tested | SSE and persisted pause/resume; budget reservations cannot oversubscribe |
| Challenge | Conservative implementation | Exact supporting excerpts; unsupported matching score reasons are removed and engine reruns |
| Discover debate | Baseline only | Evidence-derived proposals and bounded critique; complete model-driven debate remains |
| Fine-tuning | Pipeline implemented, not trained | Annotation export, validation, idea-level split, LoRA/QLoRA training, merge, serving and comparison |
| 300 labels / 60 human checks | Not completed | Exported annotation tasks are explicitly unlabeled and do not satisfy this requirement |
| Base / fine-tuned / hosted comparison | Not completed | Requires actual model predictions and human-checked held-out labels |
| Human verdict tuning | Not completed | Separate label file intentionally empty; no fabricated matrices |
| Traces, budgets, cache, metrics | Implemented | JSON logs + SQL persistence; Redis cache with SQL fallback; checkpoint reuse |
| Drift reports and replay | Implemented baseline | Coverage/distribution report; deterministic verdict replay from recorded results |
| Containers and Kubernetes | Implementation and verification in progress | See validation artifacts and current cluster status; do not infer deployment from YAML alone |
| GitHub Actions / Jenkins | Pipeline code supplied | Account/repository checks and actual run evidence must be recorded separately |
| Contributions and reviews | Requires both students | No synthetic commits/reviews/signatures |
| Report PDF and required screenshots | Requires final assembly | Checklist below |

## Submission evidence

- [ ] Protected main; real PR with required checks; review by the other member.
- [ ] Deliberate merge conflict resolved in a PR.
- [ ] Green and failing GitHub Actions runs.
- [ ] Green and failing Jenkins runs.
- [ ] All required pods; rollout and rollback.
- [ ] NetworkPolicy: external request blocked from non-M5, allowed from M5.
- [ ] Profile, Discover, verdict, challenge, what-if v2, insufficient evidence.
- [ ] Trace, metrics dashboard, drift report.
- [ ] Retrieval result and actual three-model comparison.
- [ ] Report PDF, at most 10 pages excluding screenshots.
- [ ] Three decision records, AI-usage log, signed contribution table.

## Limits to explain

The source corpus favors Python/developer tools and includes metadata-only product cards. Source count is not relevance or truth. Stack Exchange is an explicitly disclosed alternative third public source. Independent keys and exact-text deduplication do not fully identify cross-platform syndication.

The portable local fallback uses lexical hashed vectors, not semantic embeddings. The KB container uses a real local semantic model. The critic's extractive check is deliberately conservative and cannot validate arbitrary paraphrases. Training scripts are not evidence of successful training or improved accuracy.

Run state survives process restarts. A gracefully interrupted run returns to queued; a forcibly interrupted running run is reclaimed after 15 minutes without a checkpoint. Unknown provider charges are conservatively retained. Long-running schema-changing migrations require a separate production migration strategy.
