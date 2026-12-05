VerdictOps scorer dataset - AI-drafted labels, human review pending

624 labeled draft examples: 528 train / 96 held-out, split by 25 idea families.
104 synthetic scopes/profiles, six dimensions each. Exact public snapshot excerpts.
No human checks or context confirmations are claimed. Null scores are explicit abstentions.
train.draft.jsonl and evaluation.draft.jsonl are previews of the inference-matched chat format.
Do not use the evaluation file as training data. Read manifest.json for coverage limitations.

1. Inspect every scope, effort assumption, source, citation and AI label in annotations.jsonl.
2. Confirm context_confirmed only after real inspection. Correct labels and record annotator.
3. Have a separate student check at least 60 held-out rows across all dimensions; record reviewer,
   reviewed_at (ISO date/time) and human_checked:true only after that actual check.
4. Preserve example_id, group_id and split. Save edited file as reviewed-annotations.jsonl.
   Or edit review.csv, then apply only your actual reviews:
   python -m jobs.finetune.apply_reviews data/training/scorer-v2/annotations.jsonl review.csv
       --output reviewed-annotations.jsonl
5. python -m jobs.finetune.export reviewed-annotations.jsonl --output data/runtime/reviewed
6. On CUDA: python -m jobs.finetune.train reviewed-annotations.jsonl --qlora --max-length 2048

Clone/cosmetic/minor-improvement contrasts add differentiation labels; high-demand/growth
and strong unmet-feature claims remain unsupported. Additional
curated competitor/feature/growth evidence is needed for full per-dimension anchor coverage.
Effort estimates are assumptions. Source snippets are reused across some families; evaluate
generalization cautiously. sources.jsonl retains public URLs and original attribution text.
Do not treat inclusion as a blanket license to redistribute all upstream product content.
