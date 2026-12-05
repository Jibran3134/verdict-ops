# Verification receipts

These artifacts record tests against the local Kubernetes deployment, not a claim that the final academic project is complete.

`completion.json` is a separate **30 November local-source check**, not a cluster receipt: 87 backend tests, two UI tests, production build, Ruff, configured mypy checks, 99 manifest objects and lexical retrieval Recall@5 0.90/MRR 0.7375 passed. It records hashes for the eight-page report and 22-page screenshot appendix. The new model-driven debate uses recorded responses in tests. Docker was unavailable, so this follow-up makes no new deployment, live-model, training or human-label claims.

`dataset.json` records the offline GPU handoff: 624 AI-labeled draft rows (528 training / 96 held-out), exact source-excerpt checks, family isolation, hashes, Qwen token lengths and a CSV roundtrip that retains zero human checks. All 95 backend tests, Ruff and configured mypy checks passed. The exporter refused unreviewed data as expected. The notebook's JSON structure was checked; it was not executed on a GPU. Missing per-dimension anchors remain explicit in the dataset manifest.

- `verification.json`: healthy workloads and their actual image tags, persistent trace count, replay result and browser/source-refresh summary.
- `browser.json`: 12 real Chromium scenarios, API/JavaScript errors, and the source refresh's four approvals/eight API pages/zero paid-model cost.
- `semantic-evaluation.json`: semantic retrieval on the packaged 1,545-card snapshot; 20 AI-authored queries, Recall@5 0.95, MRR 0.90. Human relevance review remains required.
- `replay.json`: the saved validation's deterministic verdict replay matches.
- `rollback.json`: an intentionally unavailable image failed rollout while the prior replica remained available; rollback restored the original image.
- `autoscaler.json`: API gateway HPA configuration and observed status during browser workload.
- `resources.txt`: actual `kubectl top pods` output. The KB startup batch was reduced after an observed OOM; its cold-indexing memory was about 480 MiB. Other service defaults are not claimed as a full load-test result.

The network-policy test passed with external access blocked from M11 and allowed from M5. Docker Compose configuration validation passed. GitHub Actions runs are linked in PR #1. The local shared-backend image scan found zero **fixable critical** vulnerabilities; this is not a claim of zero vulnerabilities at every severity.

No model was fine-tuned or human labels fabricated. Training remains an offline GPU task after real annotation.

Annotation follow-up: `annotations.json` records seven actual Chromium scenarios using an explicitly excluded practice batch. They cover context curation, six labels and citations, reload persistence, self-review rejection, separate-account review, export exclusion and mobile layout. The check created zero qualifying training rows and zero human-evaluation rows. `annotation-release.json` is the actual successful Jenkins #7 release receipt. Screenshots 19–22 show practice data, not completed student annotation. The expanded backend suite passes 77 tests; both UI component tests and the production build pass.

CI/CD follow-up: `jenkins.json` records actual green delivery/nightly builds and the controlled strict-gate failure. `jenkins-release.json`, `jenkins-nightly.json` and `jenkins-failing-gate.json` are retrieved from the builds' archived artifacts. The security-gated delivery found zero fixable critical vulnerabilities. `github-ci.json` and `github-quality-gate.json` link the genuine green and controlled failing Actions runs. The fault-injection PR was closed without merging; none of these automated experiments substitutes for teammate contributions or review. See [CI/CD operations](../ci-cd.md).

The follow-up `python -m scripts.discovery_check` exercises Cooking through the actual interface and saves a separate `discovery-fix.json` receipt and screenshot. `discovery-cold-search.json` preserves the first successful run: 12 new questions, one API page, three opportunity cards and no paid-model cost. The repeat check verifies that the result cards enter the viewport automatically and existing questions are reused. It covers a topic outside the original developer-focused snapshot. The public collector uses the official [Stack Exchange advanced-search API](https://api.stackexchange.com/docs/advanced-search), preserves question URLs and license notices, and stays within the run's approved page budget. The original receipts above describe the initial deployment; the follow-up receipts record the correction separately.
