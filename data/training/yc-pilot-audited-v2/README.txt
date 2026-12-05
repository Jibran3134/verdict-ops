AUDITED YC / GITHUB / STACK EXCHANGE PILOT -- STILL NOT TRAINING-READY

Open artifacts/YC-Pilot-Audited-Review.xlsx and read the AI audit sheet first.
Then use Case index and Review export. Source register shows links, dates,
resolution status from saved responses, attribution and usage notes.

The original yc-pilot-v1 dataset/workbook are preserved. This separate version
contains the same ten hypothetical ideas/profiles and 60 draft rows, with more
relevant context and citations. Forty of the 59 registered excerpts are used;
the remaining nineteen remain in the source register for audit transparency.
No human review flags, identities or signatures have been filled in.

CORRECTIONS
- Four excerpts per context instead of five/six. Actual Qwen token audit:
  maximum 1,860 tokens, zero above 2,048. The original maximum was 2,618 and
  54 of its 60 examples exceeded the trainer's default sequence length.
- Demand citations select the two relevant problem signals. Unrelated log
  filtering, generic definitions and other weak matches are no longer used
  as score support. The tentative numeric scores remain subject to review.
- Original excerpts matched all 59 saved sanitized M5 responses. This confirms
  provenance, not truth, current accuracy or correct rubric judgment.
- Recorded 17/19 issues as closed, 16/20 questions as answered (12 accepted).
  These are states in saved responses, not a new live check. Historical or
  resolved reports do not prove a current unmet need. 35/39 dated records
  were more than two years old at the 5 December 2026 audit.

TRAINING BLOCKERS
- Only 48 training rows; need at least 300 after the holdout.
- Only 12 held-out rows; need capacity for at least 60 genuine human checks.
- Human-checked rows: zero. Confirmed contexts: zero.
- Competition, differentiation and risk contain only abstentions; learning
  is always 3. Demand lacks high anchors and feasibility lacks score 1.
- Profiles/scopes/build hours are AI hypotheses. Source descriptions are not
  measured build-time or learning evidence. Correct them during review.
- Narrow developer-tool, laptop, course-project coverage limits generalization.
- YC uses an unofficial public mirror. Source usage permissions still need review.

MINIMUM EXPANSION
Add at least 42 training idea cases and 8 evaluation cases, each with six
dimensions: 50 added cases give 300 train + 60 evaluation rows overall.
Do not duplicate rows or rename one idea to manufacture case counts.

PRACTICAL TARGET
100 diverse cases: 80 training (480 rows), 10 validation (60 rows), and 10
untouched final-test cases (60 independently hand-checked rows). This is a
planning target, not proof that accuracy will be sufficient. Cover all six
dimensions and 0-5 levels with genuine evidence, plus appropriate abstentions.
Keep related idea/company families in one split. Current trainer uses its
evaluation split for validation: add final-test isolation before final comparison.

REVIEW
Read each original source and score reason. Confirm context only after real work.
For training rows, record annotator and context confirmation after review.
human_checked=true is reserved for actual held-out rows checked by a separate
reviewer with a recorded date. Only twelve such rows exist in this pilot.
Review export edits labels, not evidence: replace weak evidence in a fresh
annotations JSONL copy and rerun the audit. Preserve originals.

Apply your edited UTF-8 review CSV to a fresh output:
  python -m jobs.finetune.apply_reviews data/training/yc-pilot-audited-v2/annotations.jsonl YOUR-REVIEW.csv --output data/runtime/yc-pilot-human-reviewed.jsonl

Audit without GPU or paid calls:
  python -m jobs.finetune.audit analyze --dataset data/training/yc-pilot-audited-v2 --tokenizer-dir data/runtime/qwen-tokenizer --output data/runtime/new-pilot-audit.json
The local tokenizer path is an ignored cache; obtain the tokenizer for
Qwen/Qwen2.5-1.5B-Instruct and verify its hashes against audit.json if absent.

Read audit.json, manifest.json, curation.json and source-verification.json for
measured counts, missing anchors, hashes, curation choices and source matching.
