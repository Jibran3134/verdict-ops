CURRENT DISCOVER FOLLOW-UP: ACCEPTANCE NOT YET PASSED

PR57 repaired the real missing internal idea-generator -> tool-gateway network path.
The live internal readiness check returned200 while direct generator internet access
remained blocked. Regression failed before the fix and passed afterwards.

All three actual unsuccessful attempts are retained. The first made no model calls.
The second completed ideator/skeptic but hit Groq daily quota at gap_analyst.
The third was rejected at ideator before model output was billed. No successful
new Discover result, accuracy improvement, training or label changes are claimed.

Checkpoint correction: M8 fingerprints include run_id. Budget-approval resumption
within a run reuses its stages; new submissions do not reuse an earlier run's stages.
Wait for sufficient provider quota for the whole multi-step workflow before a new
submission. One retry-after interval for a single request does not ensure enough
capacity for the entire workflow. Keep the selected model/frozen comparison intact.

Publication copies mask only provider organization identifiers in error messages.
Original bytes remain in ignored local runtime storage. Other error counts, model
responses, costs, run IDs and reference data are preserved. No credentials or
model weights are included.

When quota is available, the manual browser check is:
python -m scripts.browser_discover_model_check
It creates a synthetic test account unless --storage-state is provided. --resume
requires the original owner's saved session and reopens an existing active run.
--retry-of links a diagnosed failed attempt while making a NEW submission; it
is not an existing-run checkpoint resume. Secrets/session files stay ignored.
