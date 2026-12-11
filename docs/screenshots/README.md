# Interface verification screenshots

Captured from the running local Kubernetes application using `python -m scripts.browser_check`. These are actual browser captures, not UI mockups. The baseline scorer remains explicitly labeled in the interface.

| Image | Caption |
| --- | --- |
| [01-account.png](01-account.png) | Account creation and sign-in entrance. |
| [02-overview.png](02-overview.png) | Workspace overview after profile and evidence counts load. |
| [03-profile.png](03-profile.png) | Editable student constraints and saved team-hour allocation. |
| [04-verdict.png](04-verdict.png) | Deterministic verdict card with explicit insufficient evidence. |
| [05-challenge.png](05-challenge.png) | Critic checks an actual source excerpt and defends the supported claim. |
| [06-version-two.png](06-version-two.png) | Applying a changed effort estimate creates and evaluates version 2. |
| [07-history-and-comparison.png](07-history-and-comparison.png) | Saved idea versions and comparison across all six dimensions. |
| [08-discover.png](08-discover.png) | Evidence-derived Discover candidates with baseline verdicts. |
| [09-evidence.png](09-evidence.png) | Public source evidence with stable citation IDs and URLs. |
| [10-agent-activity.png](10-agent-activity.png) | Agent events, measured latency, cache activity and recorded spend. |
| [11-mobile-overview.png](11-mobile-overview.png) | Responsive overview at 390 pixels wide without horizontal overflow. |
| [12-budget-approval.png](12-budget-approval.png) | A real source refresh pauses before exceeding the page budget. |
| [13-source-refresh.png](13-source-refresh.png) | The approved refresh completes across three official public APIs. |
| [14-cooking-discovery.png](14-cooking-discovery.png) | Cooking opportunities after targeted question collection; completed results automatically enter the viewport. |
| [15-jenkins-pipeline.png](15-jenkins-pipeline.png) | Actual Jenkins pipeline history and stage results. |
| [16-jenkins-failing-gate.png](16-jenkins-failing-gate.png) | Controlled strict retrieval gate failure, before image delivery. |
| [17-jenkins-delivery.png](17-jenkins-delivery.png) | Successful release including image scanning, registry push, rollout and smoke test. |
| [18-jenkins-nightly.png](18-jenkins-nightly.png) | Successful bounded ingestion and evaluation against the running KB. |
| [19-annotation-pilot.png](19-annotation-pilot.png) | Private 12-case pilot with empty labels, in excluded practice mode. |
| [20-annotation-labels.png](20-annotation-labels.png) | Six saved practice labels, chosen citations and an explicit rubric. No qualifying training rows. |
| [21-annotation-review.png](21-annotation-review.png) | Separate-account practice review locks the case; practice data remains excluded from training. |
| [22-annotation-mobile.png](22-annotation-mobile.png) | Annotation workspace at 390 pixels without horizontal overflow. |

## Refreshed evidence: 7 December 2026

Historical entries above retain their original baseline/practice scope. The following images are actual deployed-model browser captures or clearly labelled recorded measurement outputs.

| Image | Caption |
| --- | --- |
| [01-overview.png](model-acceptance/20261207-095422/01-overview.png) | 7 Dec: actual deployed local-mode workspace overview after reopening the saved session. |
| [03-verdict.png](model-acceptance/20261207-095422/03-verdict.png) | 7 Dec: existing Validate result, INSUFFICIENT_EVIDENCE with five null scores; functional evidence, not quality acceptance. |
| [04-challenge.png](model-acceptance/20261207-095422/04-challenge.png) | 7 Dec: the critic defends an exact source excerpt. |
| [05-version-two.png](model-acceptance/20261207-095422/05-version-two.png) | 7 Dec: same persisted version-two run reopened after rollout; all scores null, hosted fallback recorded. |
| [06-history.png](model-acceptance/20261207-095422/06-history.png) | 7 Dec: actual persisted idea/version history. |
| [07-trace-and-metrics.png](model-acceptance/20261207-095422/07-trace-and-metrics.png) | 7 Dec: visible workflow trace and measured costs; reopen wait is not fresh inference latency. |
| [failure.png](model-acceptance/20261207-094336/failure.png) | 7 Dec: preserved failed browser attempt during an HTTP502 polling interruption coinciding with Jenkins28 deployment; later same-run continuation passed. |
| [run-summary.png](verdict-calibration/20261207-094245/run-summary.png) | 7 Dec: screenshot of actual measured JSON rendered locally; held-out verdict agreement41.7%, no improvement; not a Colab UI screenshot. |
| [comparison.png](verdict-calibration/20261207-094245/comparison.png) | 7 Dec: actual saved before/after confusion-matrix JSON rendered locally; raw data in artifacts/verdict-calibration-v1/comparison.json. |
| [jenkins-28.png](delivery/20261207-101048/jenkins-28.png) | 7 Dec: actual successful Jenkins28 delivery for calibration-results commit c4f1370. |
| [jenkins-29.png](delivery/20261207-101048/jenkins-29.png) | 7 Dec: actual Jenkins29 GitHub-fetch failure before pipeline stages; retained alongside automatic recovery. |
| [jenkins-30.png](delivery/20261207-101207/jenkins-30.png) | 7 Dec: actual successful Jenkins30 delivery for c516862 after transient checkout failure; 4.20s smoke is not a fresh-inference benchmark. |
| [deployments.png](platform/20261207-001001/deployments.png) | 7 Dec: recorded actual deployments command output rendered locally; provenance and original output in the same folder. This is command evidence, not a Kubernetes dashboard screenshot. |
| [model-rollout.png](platform/20261207-001001/model-rollout.png) | 7 Dec: recorded actual model-rollout command output rendered locally; provenance and original output in the same folder. This is command evidence, not a Kubernetes dashboard screenshot. |
| [network-policies.png](platform/20261207-001001/network-policies.png) | 7 Dec: recorded actual network-policies command output rendered locally; provenance and original output in the same folder. This is command evidence, not a Kubernetes dashboard screenshot. |
| [pods.png](platform/20261207-001001/pods.png) | Historical actual pod inventory during a model rollout, including a not-yet-ready replica and retained failed/completed Jobs; not the current all-ready check. See the fresh submission-audit readiness capture. |
| [tools-public-egress.png](platform/20261207-001001/tools-public-egress.png) | 7 Dec: recorded actual tools-public-egress command output rendered locally; provenance and original output in the same folder. This is command evidence, not a Kubernetes dashboard screenshot. |
| [verdict-public-egress.png](platform/20261207-001001/verdict-public-egress.png) | 7 Dec: recorded actual verdict-public-egress command output rendered locally; provenance and original output in the same folder. This is command evidence, not a Kubernetes dashboard screenshot. |

## Additional required evidence: actual API/file outputs

These screenshots render actual authenticated GitHub API responses or previously saved real measurements. They are not screenshots of GitHub Settings/Actions web pages or a newly executed rollback/model experiment. Source JSON, original dates/scopes and supporting URLs remain in the same folder.

| Image | Caption |
| --- | --- |
| [protected-main.png](required-evidence/20261207-102151/protected-main.png) | Actual branch-protection API response rendered locally; not a screenshot of GitHub Settings UI. Approval count zero is the user-requested exception. Source: GitHub REST API: branches/main/protection. |
| [checked-pull-request.png](required-evidence/20261207-102151/checked-pull-request.png) | Actual merged PR and required-check API responses rendered locally; not a GitHub PR UI screenshot. Source: GitHub REST API: PR54 and head check-runs. |
| [actions-green.png](required-evidence/20261207-102151/actions-green.png) | Actual Actions run/job API response rendered locally; preserved historical outcome, not a GitHub UI screenshot. Source: GitHub REST API: actual Actions run and jobs. |
| [actions-failed.png](required-evidence/20261207-102151/actions-failed.png) | Actual Actions run/job API response rendered locally; preserved historical outcome, not a GitHub UI screenshot. Source: GitHub REST API: actual Actions run and jobs. |
| [agentops-metrics.png](required-evidence/20261207-102151/agentops-metrics.png) | Actual saved AgenticOps API response from the successful browser continuation, rendered locally; not a new measurement or dashboard UI screenshot. Source: Saved actual browser receipt: model-browser-20261207-095422.json. |
| [agentops-drift.png](required-evidence/20261207-102151/agentops-drift.png) | Actual saved AgenticOps API response from the successful browser continuation, rendered locally; not a new measurement or dashboard UI screenshot. Source: Saved actual browser receipt: model-browser-20261207-095422.json. |
| [rollout-rollback.png](required-evidence/20261207-102151/rollout-rollback.png) | Actual saved measurement/receipt rendered locally; original experiment scope and date remain those of the source. No new experiment claimed. Source: docs/validation/rollback.json. |
| [retrieval-results.png](required-evidence/20261207-102151/retrieval-results.png) | Actual saved measurement/receipt rendered locally; original experiment scope and date remain those of the source. No new experiment claimed. Source: artifacts/jenkins-report-refresh-20261207/evaluation.json. |
| [fine-tuning-comparison.png](required-evidence/20261207-102151/fine-tuning-comparison.png) | Actual saved measurement/receipt rendered locally; original experiment scope and date remain those of the source. No new experiment claimed. Source: artifacts/scorer-natural-v4-evaluation/comparison.json. |

## Actual deliberate merge-conflict exercise

Both branches were Jibran-authored with AI assistance. These images render actual Git output and authenticated PR59 observations; they are not GitHub web-UI screenshots or evidence of Alishba participation.

| Image | Caption |
| --- | --- |
| [before.png](conflict/20261207-113845/before.png) | PR59 actually reported a conflict; Git returned1 with UU docs/contributions.md. Raw source is before.json. |
| [after.png](conflict/20261207-113845/after.png) | Actual two-parent resolution preserved both intentions; PR59 merged after backend/frontend/containers passed. Raw source is after.json. |

## Current Discover follow-up (unsuccessful attempts preserved)

| Image | Caption |
| --- | --- |
| [failure.png](discover-model/20261207-111430/failure.png) | Actual Discover failure before model usage due to the subsequently repaired M8-to-M5 internal route. |
| [failure.png](discover-model/20261207-131225/failure.png) | Actual new Discover attempt stopped on Groq daily quota; no successful current Discover result is claimed. |

## Completed current Discover acceptance

| Screenshot | Caption |
| --- | --- |
| [02-model-discover-results.png](discover-model/20261207-182349/02-model-discover-results.png) | Actual model-mode Discover results with six dimension assessments; functional completion does not establish scoring accuracy. |
| [03-develop-generated-idea.png](discover-model/20261207-182349/03-develop-generated-idea.png) | Develop this idea prefills Validate from the generated proposal, without submitting another model run. |
| [04-generated-idea-history.png](discover-model/20261207-182349/04-generated-idea-history.png) | Generated ideas persist in the signed-in test account history. |
| [05-discovery-trace.png](discover-model/20261207-182349/05-discovery-trace.png) | Actual visible trace for the completed model-debate Discover workflow. |
| [jenkins-40.png](delivery/20261207-180039/jenkins-40.png) | Actual Jenkins40 UI after successful full delivery of the checked main commit containing both runtime fixes. |

## Report and screenshot audit update

| Screenshot | Caption |
| --- | --- |
| [jenkins-41.png](delivery/20261207-183422/jenkins-41.png) | Actual Jenkins41 UI: complete successful delivery of main47c7a1f, verified against archived release and smoke receipts. |
| [pods-ready.png](submission-audit/20261207-192612/pods-ready.png) | Fresh actual kubectl inventory rendered in Chrome: all18 long-running pods Running/Ready and18 workloads ready; historical Job outcomes are separately retained. |
