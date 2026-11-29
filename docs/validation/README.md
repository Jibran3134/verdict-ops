# Verification receipts

These artifacts record tests against the local Kubernetes deployment, not a claim that the final academic project is complete.

- `verification.json`: healthy workloads and their actual image tags, persistent trace count, replay result and browser/source-refresh summary.
- `browser.json`: 12 real Chromium scenarios, API/JavaScript errors, and the source refresh's four approvals/eight API pages/zero paid-model cost.
- `semantic-evaluation.json`: semantic retrieval on the packaged 1,545-card snapshot; 20 AI-authored queries, Recall@5 0.95, MRR 0.90. Human relevance review remains required.
- `replay.json`: the saved validation's deterministic verdict replay matches.
- `rollback.json`: an intentionally unavailable image failed rollout while the prior replica remained available; rollback restored the original image.
- `autoscaler.json`: API gateway HPA configuration and observed status during browser workload.
- `resources.txt`: actual `kubectl top pods` output. The KB startup batch was reduced after an observed OOM; its cold-indexing memory was about 480 MiB. Other service defaults are not claimed as a full load-test result.

The network-policy test passed with external access blocked from M11 and allowed from M5. Docker Compose configuration validation passed. GitHub Actions runs are linked in PR #1. The local shared-backend image scan found zero **fixable critical** vulnerabilities; this is not a claim of zero vulnerabilities at every severity.

No model was fine-tuned or human labels fabricated. Training remains an offline GPU task after real annotation. Jenkins pipeline code is supplied but its execution has not been claimed.
