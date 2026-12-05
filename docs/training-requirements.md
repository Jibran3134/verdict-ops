# Training requirements verified against the PDFs

Sources: `Project (1).pdf`, page 4, M10; `Project_Guide.pdf`, page 4, section 6.1. Checked after the user requested that only actual project requirements be mandatory.

| Written requirement | Current reviewed snapshot |
| --- | --- |
| At least 300 training examples (M10) | 672 |
| All six scoring dimensions and all score levels (guide 6.1.1) | All six dimensions and 0?5 present across training |
| At least 60 hand-checked examples, marked and used for evaluation (6.1.2) | 144 test rows; user confirms Jibran and Alishba checked them |
| Split by idea; no training on the separate verdict-label set (6.1.3) | Idea/family/source isolation and forbidden-verdict-ID checks enforced |
| JSON scoring examples with confidence, evidence IDs and reason (6.1.4) | Schema validated and exported |

The phrase ?all six dimensions and all score levels? is implemented as corpus-level coverage. The PDF does not explicitly specify every dimension-by-score combination in every split. Per-dimension gaps remain visible in the draft audit; the corpus-level interpretation is not a claim that every rubric anchor is well represented.

Neither PDF requires a review date or two separately named reviewers per scoring row. The user explicitly confirms joint test review; no date or individual annotation allocation was invented. The original labeler remains Codex, with human confirmation recorded separately. The guide's later suggestion that both members independently label verdict cases concerns the separate verdict-calibration set, not a date requirement for scorer examples.

Previous tooling also imposed 60 validation rows, every anchor in every dimension/split, a 35% maximum class share and a 20% abstention ceiling per dimension. These are quality diagnostics, not quoted project requirements. They are no longer the default training gate. `validate_project_three_way` enforces the written minimums and technical schema/evidence/isolation safeguards; the old `validate_three_way` remains available as a stricter historical diagnostic.

The reviewed snapshot is `data/training/scorer-natural-v4-reviewed`; both user-edited workbooks and the immutable AI draft are preserved. Its manifest freezes the reviewed annotations, user-confirmation record, preflight and GPU-format exports. Review dates are optional. Hand-checked evaluation flags are confined to test rows; review of training labels is recorded separately.

Demand remains concentrated at score 2 and some per-dimension anchors are missing. Those limitations affect expected model quality and must be reported in the actual base/fine-tuned/hosted comparison; passing minimum requirements does not guarantee useful learning. No GPU training or model improvement is claimed yet.
