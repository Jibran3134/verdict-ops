# Two-person work allocation and contribution record

Assigned on 5 December 2026. Member 1 is Jibran (`Jibran3134`); Member 2 is Alishba (`AlishbaNasir-eng`). The user confirmed the registered names/rolls: Muhammad Jibran (i24-3134) and Alishba Nasir (i24-3176). Actual hours and signatures remain for the students to enter. These are responsibilities for development, verification and explanation, not claims of past authorship. The existing implementation and AI assistance remain recorded in the AI-usage log.

Both students share this laptop and assistant. Select the relevant GitHub login and commit author for each person's work, as detailed in `AGENTS.md`. Both credentials were verified on 5 December. Alishba initially lacked repository access; a write-access invitation (ID `348907525`) was then sent with the user's approval. Her first push requires acceptance and a fresh permission check. Existing commits are not reassigned.

## Ownership

| Area | Member 1: Jibran | Member 2: teammate |
| --- | --- | --- |
| Primary responsibility | Application, deterministic decisions and delivery | Evidence, agent intelligence and model experiments |
| Modules | M1 UI/gateway; M2 profiles, sessions and cache; M3 orchestration; M11 verdict engine; M13 AgenticOps; M14 platform | M4 scouts; M5 tool layer; M6 KB; M6i ingestion; M7 niche analysis; M8 ideation; M9 validators; M10 scoring model; M10t training; M12 critic |
| Main code areas | `ui/`, `app/main.py`, `app/db.py`, `app/orchestrator.py`, `app/verdict.py`, `app/agentops.py`, `k8s/`, `.github/`, `infra/`, delivery scripts | `app/tools.py`, `app/retrieval.py`, `app/embeddings.py`, `app/discovery.py`, `app/agents.py`, `app/scoring.py`, `jobs/finetune/`, collection/ingestion jobs, `rubrics/` |
| Tests and integration | UI/API, workflow state, deterministic gates, budgets, delivery/smoke and end-to-end tests | Collection, retrieval, model response handling, injection defence, dataset splits, training/export and comparison tests |
| Report ownership | Architecture, verdict design/calibration, AgenticOps, CI/CD, Kubernetes and resource measurements | Sources/card counts, retrieval, rubrics, annotation provenance, fine-tuning settings, model comparison and failure analysis |
| Review partner | Review Member 2's PRs and evidence | Review Member 1's PRs and evidence |

Module count is not an estimate of effort. GPU training/model evaluation dominates Member 2's work; application integration, verdict calibration and platform verification dominate Member 1's. Both must understand and explain the entire system.

## Remaining tasks and acceptance evidence

| Order | Task | Lead | Other member's role | Done when |
| --- | --- | --- | --- | --- |
| 1 | Confirm annotation context, repair missing score coverage, retain at least 300 training rows after family-level holdout | Member 2 | Member 1 reviews context and leakage checks | Reviewed dataset, provenance and disjoint splits pass export validation; draft flags are changed only after actual inspection |
| 1 | Complete at least 60 genuine checked evaluation rows | Both | Each checks the other's assigned cases | Split held-out families into two balanced sets of at least 30 rows, covering all dimensions; one annotates and the other independently reviews each row; record identities, corrections and dates |
| 1 | Human-check/write the 20-query retrieval set and relevance labels | Member 2 | Member 1 independently reviews 10 queries; Member 2 reviews Member 1's 10 | All 20 queries have genuine student authorship/review; reproduce lexical and semantic metrics and justify the CI quality floor |
| 2 | Run GPU LoRA/QLoRA and prepare the model runtime | Member 2 | Member 1 reviews reproducibility and integrates runtime networking/resources | Actual training settings/losses and model artifact reference saved; weights excluded from Git; serving health/schema/fallback verified |
| 2 | Compare base, fine-tuned and hosted models | Member 2 | Member 1 checks held-out isolation and reproduces the comparison | Report MAE, within-one accuracy, JSON/citation validity, latency/cost and one case where fine-tuning did not help |
| 3 | Build separate human verdict labels and calibrate rules | Member 1 | Both label the same cases independently, then reconcile disagreements | Separate tuning/test cases, before/after confusion matrices, false-GO errors and justified final configuration saved; cases never enter scorer training |
| 3 | Integrate and evaluate final Discover/Validate flows | Member 1 | Member 2 owns model/debate/critic fixes | Live model runs and UI tests demonstrate citations, bounded debate, abstention, challenge, approvals and what-if version 2 |
| 4 | Restore local delivery and track main in Jenkins | Member 1 | Member 2 reviews deployment/model settings | Docker/Jenkins/cluster available; Jenkins follows main; actual green release/nightly, smoke, rollback, egress and resource evidence saved |
| 4 | Demonstrate a deliberate merge conflict | Jibran (M14) | Alishba may inspect the resolution; no participation is assumed | Actual two-branch conflict resolved in [PR59](https://github.com/Jibran3134/verdict-ops/pull/59); both useful changes retained; raw before/after evidence in docs/screenshots/conflict/20261207-113845/ |
| 5 | Finish report and submission | Both | Each reviews the other's sections | Report at most 10 pages excluding screenshots; real results/captions, grader access, AI log, at least three decision records and signed contribution table complete |

Each lead opens one issue per task and links its small feature PRs. The other member records a real review using their own account. Auto-merge proceeds after the required checks pass without an approval gate, as requested by the user; peer review is still an academic deliverable. Neither signatures nor contribution counts may be generated on behalf of a student. Distinguish functional execution evidence from scoring quality, and label any rendered API-output screenshots clearly. For delivery evidence, record the tested commit alongside backend, frontend, containers and Jenkins outcomes.

## Actual contribution record — complete from evidence

| Area | Member 1: Jibran / roll number pending | Member 2: full name / roll number pending |
| --- | --- | --- |
| Assigned modules | M1, M2, M3, M11, M13, M14 | M4, M5, M6, M6i, M7, M8, M9, M10, M10t, M12 |
| Modules actually implemented/reviewed | Pending evidence | Pending evidence |
| PRs authored | Pending evidence | Pending evidence |
| PRs reviewed | [PR51](https://github.com/Jibran3134/verdict-ops/pull/51#pullrequestreview-6216619263): Jibran confirmed reading it and finding no issues; actual authorized post-merge review recorded | [PR57](https://github.com/Jibran3134/verdict-ops/pull/57#pullrequestreview-6217910646): her finding was relayed by Jibran and posted after explicit authorization, honestly labelled post-merge |
| Annotation/review case IDs | Pending genuine checks | Pending genuine checks |
| Approximate hours | Enter actual hours | Enter actual hours |
| Signature | Student to sign | Student to sign |

Entries must match real Git history and annotation records. Assignment of a module does not retroactively establish authorship of existing code.
