# Preserve evidence provenance and abstain when judgments are unavailable

Status: accepted for the initial implementation.

Context: Public data and model availability are uncertain, and rubric judgments cannot be replaced with fabricated confidence.

Decision: Collect official-API metadata from HN/GitHub and public Q&A from Stack Exchange. Preserve URLs, timestamps, canonical identities and stable chunk IDs. Keep a compressed offline snapshot. Baseline mode computes limited features and abstains on unsupported judgment-only dimensions. Model outputs must validate and cite supplied evidence; invalid output retries once and a local model may fall back to a configured hosted provider.

Alternatives: manufacture demo evidence; silently use a heuristic as a trained model; require all external services for every development run. These would undermine reproducibility or grading evidence.

Evidence: The initial snapshot contains 1,545 real cards. The initial 20-query lexical evaluation achieved Recall@5 0.90; labels were AI-authored and need human review.

Cost: The third source differs from the examples in the project description; disclose it. Metadata and public Q&A do not establish market demand by themselves. Exact-excerpt claim verification is conservative.

AI use: Drafted and initially implemented by Codex; student review pending.
