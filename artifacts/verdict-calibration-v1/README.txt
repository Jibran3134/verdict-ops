VERDICT CALIBRATION: MEASURED RESULTS

The user's returned ZIP completed inference using the existing trained adapter.
No fitting was performed. Reference verdicts stayed local during inference.

                        Before       After
Tuning (12 cases)         6/12 50%      6/12 50%
Held-out (12 cases)       5/12 41.7%    5/12 41.7%
NO-GO -> GO errors        0/4          0/4
Held-out GO predictions  0            0

All 27 candidates tied on tuning agreement. The declared minimum-change rule
keeps the baseline weights and thresholds. Mandatory gates stay unchanged.

Held-out confusion matrix (rows human, columns predicted), identical before/after:
                          GO   PIVOT   NO-GO   INSUFFICIENT_EVIDENCE
GO                        0      0       0             3
PIVOT                     0      0       0             2
NO-GO                     0      0       2             2
INSUFFICIENT_EVIDENCE     0      0       0             3

Tuning confusion matrix, identical before/after:
                          GO   PIVOT   NO-GO   INSUFFICIENT_EVIDENCE
GO                        0      0       1             1
PIVOT                     0      0       0             2
NO-GO                     0      0       3             2
INSUFFICIENT_EVIDENCE     0      0       0             3

144 final model responses: 87 strict valid (62 numeric, 25 abstentions),
57 invalid after retry (53 invalid abstentions with citations, three malformed
JSON responses, one unknown citation). Risk failed validation in 23/24 cases.
Invalid responses are preserved; M11 receives explicit unavailable assessments.
The experiment does not show useful GO/PIVOT discrimination. Zero unsafe GO
errors cannot be treated as demonstrated safety when GO is never predicted.

This measures fixed-evidence model-plus-M11 agreement, not live retrieval,
UI acceptance or scorer score accuracy. The small case bank, reference rationales
influenced by starting presets, unavailable source omissions, intentional human
versus evidence-first gate disagreements and GPU/CPU arithmetic differences
limit the result. Source counts do not establish semantic corroboration.

Files:
- predictions.jsonl: raw attempts, strict status and validated scores
- predictions.settings.json / process-status.json: actual run settings and status
- import-receipt.json: original ZIP and returned-file SHA256 hashes
- selection.json: all tuning trials, baseline and selected configuration
- comparison.json: before/after tuning and held-out matrices, failures/limitations
- case-results.json: actual M11 outcomes for all 24 cases
- verdict-labels-with-inputs.json: all 24 references with model-derived M11 inputs
- selected-config.json: unchanged baseline
- run-summary.json: verified counts and interpretation
- files-sha256.json: byte hashes for these saved results

Reproduce without GPU from the repository root:
python -m jobs.calibrate_verdict data/evaluation/verdict-reviewed-v1 artifacts/verdict-calibration-v1/predictions.jsonl --contexts data/evaluation/verdict-reviewed-v1/verdict-calibration-inference-v2/case-contexts.json --output data/runtime/verdict-calibration-reproduction-v1
Choose a new output directory; preserve the original measured artifacts.
Only the 12 held-out inputs are copied to eval/verdict_labels.json.
