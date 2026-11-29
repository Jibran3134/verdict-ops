# AI-usage log

| Date | Tool | Request / generated work | Changes and checks | Reason |
| --- | --- | --- | --- | --- |
| 2026-11-29 | Codex | Read both project PDFs; design a compressed implementation plan | Compared guide interfaces, gates, deployment rules and submission minimums | Prioritize a working end-to-end system |
| 2026-11-29 | Codex | Generate application, UI, data connectors, tests, containers, deployment and training scripts | Ran backend tests; fixed compilation/type issues; checked dependency advisories; preserved abstentions | Build the first implementation rapidly |
| 2026-11-29 | Codex | Prepare retrieval queries and annotation tasks | Retrieval labels explicitly AI-authored; annotation tasks explicitly unlabeled; no human checks claimed | Keep evaluation provenance honest |
| 2026-11-29 | Codex | Deploy and verify the baseline | Verified Kubernetes, egress policy, rollback, deterministic replay and browser flows; fixed KB OOM, loading state, robots wildcard matching and terminal SSE handling | Address observed failures before handoff |
| 2026-11-29 | Codex | Prepare offline model-data tooling | Added profile-aware tasks, held-out human-review checks, training-count validation and abstention-aware comparison tests; did not train or invent labels | Make the remaining model work concrete and reviewable |
| 2026-11-29 | Codex | Investigate a user-reported empty Cooking discovery | Found a completed run with only product evidence; added separate question retrieval, targeted public Q&A collection and four regression tests | Cover interests outside the initial Python-heavy snapshot without fabricating gaps |
| 2026-11-29 | Codex | Establish local Jenkins CI/CD | Configured a separate agent, read-only Git deploy key, authenticated registry, scoped delivery, image scanning and live nightly evaluation; exercised controlled failing quality gates in Jenkins and an isolated unmerged GitHub PR | Verify delivery before the remaining model changes; these automated experiments are not student contribution/review evidence |

All initial implementation code was AI-authored in this development session. Both students must review, understand, modify as appropriate, and add their own entries. This log does not claim student review or signatures.
