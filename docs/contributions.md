# Two-person work allocation and contribution record

Assigned on 5 December 2026. Member 1 is Jibran (`Jibran3134`); Member 2 is Alishba (`AlishbaNasir-eng`). The user confirmed the registered names/rolls: Muhammad Jibran (i24-3134) and Alishba Nasir (i24-3176). Actual hours and signatures remain for the students to enter. These are responsibilities for development, verification and explanation, not claims of past authorship. The existing implementation and AI assistance remain recorded in the AI-usage log.

Both students share this laptop and assistant. Select the relevant GitHub login and commit author for each person's work, as detailed in `AGENTS.md`. Both credentials were verified on 5 December. Alishba initially lacked repository access; a write-access invitation (ID `348907525`) was then sent with the user's approval. She accepted the invitation and write access was verified; each later push still requires checking the selected account. Existing commits are not reassigned.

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

## Work status and acceptance evidence

This table supersedes the initial allocation checklist; assignment requirements do not add review dates or per-student row quotas.

| Order | Task | Lead | Other member's role | Done when |
| --- | --- | --- | --- | --- |
| 1 | Reviewed scorer dataset | Alishba | Both students reported review | Complete: 672 train / 156 validation / 144 test, idea/source isolation; both students confirmed final-test checks. User attestation is provenance; no invented dates or row allocation. |
| 1 | Twenty retrieval queries | Alishba | User completed workbook | Complete: human-written queries imported; lexical Recall@5 .85 / MRR .550833, live semantic Recall@5 .85 / MRR .791667. |
| 2 | GPU training and model comparison | Alishba | Jibran integrated serving/platform | Complete: saved QLoRA adapter, training settings and frozen base/fine-tuned/hosted measurements. Low quality and abstention remain documented. |
| 3 | Reviewed verdict bank and calibration | Jibran | User completed review | Complete: 12 tuning / 12 held-out cases; 27 candidates tied, rules unchanged, held-out agreement 5/12 (41.7%). |
| 3 | Final Discover/Validate integration | Jibran | Alishba owns model/debate modules | Validate/challenge/version2/history/trace passed. M8-to-M5 network repaired in PR57. Current Discover browser acceptance passed on main0a7ff42 / Jenkins40 after PR62/65; all failure and passing receipts retained. |
| 4 | Jenkins delivery tracking main | Jibran | Model settings remain separately attributed | Complete through verified main0a7ff42 / Jenkins40 SUCCESS; final publication checkpoints are recorded separately. |
| 4 | Demonstrate a deliberate merge conflict | Jibran (M14) | Alishba may inspect the resolution; no participation is assumed | Actual two-branch conflict resolved in [PR59](https://github.com/Jibran3134/verdict-ops/pull/59); both useful changes retained; raw before/after evidence in docs/screenshots/conflict/20261207-113845/ |
| 5 | Finish report and submission | Both | Each reviews the other's sections | Report at most 10 pages excluding screenshots; real results/captions, grader access, AI log, at least three decision records and signed contribution table complete |

Each lead opens one issue per task and links its small feature PRs. The other member records a real review using their own account. Auto-merge proceeds after the required checks pass without an approval gate, as requested by the user; peer review is still an academic deliverable. Neither signatures nor contribution counts may be generated on behalf of a student. Distinguish functional execution evidence from scoring quality, and label any rendered API-output screenshots clearly. For delivery evidence, record the tested commit alongside backend, frontend, containers and Jenkins outcomes.

## Actual contribution record â€” complete from evidence

| Area | Muhammad Jibran / i24-3134 | Alishba Nasir / i24-3176 |
| --- | --- | --- |
| Assigned modules | M1, M2, M3, M11, M13, M14 | M4, M5, M6, M6i, M7, M8, M9, M10, M10t, M12 |
| Modules actually implemented/reviewed | See per-file Git history and contribution-source.json; assigned ownership is not proof of unaided human work | See per-file Git history and contribution-source.json; disclosed AI assistance applies |
| PRs authored | 25 through PR65, all states; links in contribution-source.json | 29 through PR65, all states; links in contribution-source.json |
| PRs reviewed | [PR51](https://github.com/Jibran3134/verdict-ops/pull/51#pullrequestreview-6216619263): Jibran confirmed reading it and finding no issues; actual authorized post-merge review recorded | [PR57](https://github.com/Jibran3134/verdict-ops/pull/57#pullrequestreview-6217910646): her finding was relayed by Jibran and posted after explicit authorization, honestly labelled post-merge |
| Dataset review | User confirms both students reviewed final-test cases; see reviewed dataset attestation | Same user-confirmed review; no independent timing or case allocation invented |
| Approximate hours | Enter actual hours | Enter actual hours |
| Signature | Student to sign | Student to sign |

Entries must match real Git history and annotation records. Assignment of a module does not retroactively establish authorship of existing code.
