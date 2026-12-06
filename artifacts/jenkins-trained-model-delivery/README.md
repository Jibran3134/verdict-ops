# Verified model-inclusive delivery

Builds23,24and25 have actual Jenkins SUCCESS receipts, archived release records
and validation smoke results. Build25 delivered main160f0f2, including the longer
bounded CPU window and the corrected hosted ideation contract. GitHub main CI
47691265808 also passed on that commit.

Build23's fresh smoke took188.94seconds and returned INSUFFICIENT_EVIDENCE: five
dimensions abstained, one hosted competition score was1.0. Its explanation
incorrectly treated related Q&A as competitors. This is not scoring-quality
acceptance. Saved trace analysis also found local CPU truncation and Groq daily
quota errors, which are reported separately.

Build24 reused the cached verdict in6.23seconds; build25 also reused it in4.15s.
These runs verify delivery and the application contract, not fresh accuracy or
decoding performance. The inference-version tag was subsequently changed to
`scorer-natural-v4-reviewed-serving-v3` to separate corrected runtime results from
the older cache. Weights and training data are unchanged.

Actual screenshots are under `docs/screenshots/submission/20261207-001935/`.
The explicitly labeled platform command-output captures and live M11/M5 egress
test are under `docs/screenshots/platform/20261207-001001/`.
