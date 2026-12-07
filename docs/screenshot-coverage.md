# Screenshot appendix coverage

Audited against Project (1).pdf page6 section6 and the Guide conflict exercise.

**22/22 required categories represented; 56 captioned image pages; no missing, blank or clipped image pages.** The report is10 pages, separately. The older pod image was captured during a rollout; a fresh all-ready capture now covers readiness.

Page numbers refer to the updated screenshot PDF. API, command and historical-result captures are explicitly labelled; they are not presented as service website UI or new experiments. Coverage does not establish instructor acceptance of rendered-record evidence. Full-resolution images are embedded; zoom long captures for small text.

| Required screenshot | PDF page(s) | Evidence type / limits |
| --- | --- | --- |
| Protected main | 37 | Authenticated GitHub API record, rendered locally; approval-gate exception explicit |
| Pull request with required checks | 38 | Authenticated GitHub PR/check API records, rendered locally |
| Merge-conflict pull request | 46, 47 | Actual Git/PR API observations before/after; not GitHub web UI |
| Green GitHub Actions run | 39 | Actual saved Actions/job API record, rendered locally |
| Failing GitHub Actions run | 40 | Actual historical Actions/job API record, rendered locally |
| Green Jenkins run | 55 | Actual Jenkins UI; full release verified against API/artifacts |
| Failing Jenkins run | 16 | Actual Jenkins UI, controlled retrieval gate failure before deployment |
| All long-running pods Running/Ready | 56 | Fresh read-only kubectl inventory rendered in Chrome; historical Job outcomes retained separately |
| Rollout | 32, 55 | Historical actual rollout-history command plus successful full deployment UI |
| Rollback | 43 | Historical saved controlled bad-image/restore receipt; no new rollback claimed |
| NetworkPolicy test | 35, 36 | Actual commands: M5 public request succeeds; M11 fails; rendered locally |
| Profile interface | 3 | Actual baseline application UI; profile functionality distinct from model quality |
| Discover results interface | 50 | Actual completed current model-mode UI; three IE outcomes |
| Verdict card interface | 20 | Actual deployed-model UI |
| Challenge interface | 21 | Actual exact-source-excerpt challenge UI |
| What-if version2 interface | 22 | Actual persisted version2 UI |
| INSUFFICIENT_EVIDENCE interface | 20, 50 | Actual UI rule outcomes; not independent numeric correctness adjudication |
| Trace | 53 | Actual completed workflow trace UI |
| Dashboard | 24 | Actual Agent Operations UI with runs/cost/cache/fallback/latency dashboard |
| Drift report | 42 | Actual saved drift API response, rendered locally; not a separate drift web UI |
| Retrieval result | 44 | Actual saved evaluation result, rendered locally |
| Fine-tuning comparison | 45 | Actual saved original three-model measurements, rendered locally; reference agreement interpretation applies |

Machine-readable file/image/page checks: [screenshot-appendix-audit.json](validation/screenshot-appendix-audit.json).
