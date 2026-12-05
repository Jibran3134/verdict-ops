BALANCED SCORING BANK v3 -- COMPLETE DRAFT HANDOFF, HUMAN CHECKS PENDING

Open artifacts/Scorer-Balanced-v3-Review.xlsx, starting with Start here and Coverage.
The GPU/source handoff is artifacts/scorer-balanced-v3-gpu.zip.

COUNTS
1,152 dimension rows from 192 hypothetical proposal/profile scenarios across
24 independent public research families. These are NOT 192 observed startups
or measured startup-success outcomes. Each family has eight substantively
contrasting scopes/profiles; all variants remain together in one split.

Training:   864 rows, 18 research families.
Validation: 144 rows, 3 research families.
Final test: 144 rows, 3 different research families.
Every dimension in every split contains all integer score anchors 0-5.
Abstentions are 12.5%, not the majority. Feasibility also includes fractional
boundary cases. See audit.json for exact per-class counts, confidence and limits.
The normal pipeline refuses any class exceeding 35% or abstentions above 20%.

FACTS VERSUS SCENARIOS
The 265 selected source/provenance records come from YC (the explicitly unofficial
yc-oss mirror), GitHub and Stack Exchange. Source quotations are real sanitized
excerpts. Composite count records summarize actual saved GitHub search responses;
their two parent records are retained. No source posts, reviews, customer studies
or observed build times were invented. Unselected noisy search hits are excluded.

Project proposals, student resources, privacy/data-handling conditions, confidence
and scores are AI-authored counterfactual judgments. Names such as clone, teaching
or diagnostic describe stipulated scope differences, not observed commercial data.
Confidence is a draft heuristic, not measured calibration. Every label needs review.

IMPORTANT COMPETITION LIMIT
Scores 4/5 for competition use a stated CLOSED candidate-inventory/primary-workflow
exercise. They do not claim that no competing product exists on the Internet or
that unmentioned product features are absent. These controlled labels must be
rejected or revised if you want exclusively open-market judgments. Keep their
scope_kind provenance; do not report them as verified market research.

WHAT IS COVERED
- Exact capability reproduction, branding-only changes and minor improvements.
- Narrower student workflows, diagnostic designs and two-report combinations.
- User claims contradicted by a supplied published capability.
- Missing scope/effort, empty context and generic insufficient evidence.
- Hours below/at/above effort, missing prerequisites and unavailable GPU compute.
- Course/portfolio/startup goals, solo/pair profiles and three compute categories.
- Consent-denied privacy blockers, material risks, mitigations and fixture-only
  low-risk exercises (conditional on their stated safeguards, not a safety audit).
- Fractional feasibility boundaries and untrusted user instructions to output GO.
- Low, middle and high scores and varied uncalibrated confidence levels.

LIMITATIONS THAT BALANCE DOES NOT FIX
The research is developer-tool focused. The same pedagogical blueprints recur
across families, so family holdout does not prove generalization to natural
proposals, new industries or new writing styles. Human-check final-test wording
and score rationale; do not inflate claims from success on a templated benchmark.
Open reports may be unconfirmed; closed/answered records may be resolved or old.
Public access is not a blanket redistribution/training license: review source use.
Numeric coverage is not evidence that all AI judgments are correct or that a model
will improve. Measure actual performance after genuine independent annotation.

MANUAL REVIEW
Review export contains the importer-compatible fields. The Cases/Labels sheets
explain each scope; Evidence contains the ACTUAL context for each dimension.
Different dimensions of one case can have different evidence. Check the linked
task context rather than assuming the first dimension's excerpts apply to all six.

The Final test queue / final-test-review-plan.csv assigns 60 representative test
rows (10 per dimension) covering 0-5, abstention and a fractional boundary.
Suggested annotator/reviewer names are an allocation, NOT completed human checks.
Both students must actually perform the work, make corrections and record dates.
For train/validation, record context confirmation and an actual annotator after
review. human_checked is reserved for independently checked final-test rows.
Human-check count is ZERO; all contexts are unconfirmed in the shipped drafts.

Export Review export as UTF-8 CSV, then write to a NEW path:
  python -m jobs.finetune.apply_reviews data/training/scorer-balanced-v3/annotations.jsonl YOUR-REVIEW.csv --output data/runtime/scorer-v3-reviewed.jsonl

Validate/export after actual review:
  python -m jobs.finetune.export data/runtime/scorer-v3-reviewed.jsonl --output data/runtime/scorer-v3-ready
The three-way validator requires 300+ training rows, 60+ validation rows, 60+
checked final-test rows, score coverage and disjoint idea/family/source sets.
An unchanged draft fails. Never set review flags just to pass the gate.

TRAINING AND TESTING
The measured maximum is below 3,072 tokens but 48 examples exceed 2,048. Use:
  python -m jobs.finetune.train data/runtime/scorer-v3-reviewed.jsonl --qlora --max-length 3072
Targets are never silently truncated. The trainer fits only train and uses only
validation for checkpoint/loss decisions. Final test is never passed to Trainer.
Run the checked-in Colab notebook from the extracted bundle for a GPU handoff.
No training has been run and no weights or measured accuracy are shipped.

Compare base / fine-tuned / hosted predictions on the same checked final-test
labels after training. Report numeric agreement/coverage, JSON/task validity,
real citations, abstention behavior, latency/cost and failure cases. Never tune
thresholds or choose checkpoints using final-test performance. Separate human
verdict calibration cases remain in eval/verdict_labels.json and must not be
added to scoring-model training data.

PROVENANCE AND REPRODUCTION
Source research: data/snapshots/yc-research-v3. Specifications and AI selection
policies: jobs/finetune/corpus_specs.json, research_peers.json and full_bank.py.
Run research, research_curate and research_finalize in that order into fresh
paths to repeat collection; their cached responses are local and ignored.
Run full_bank with --tokenizer-dir to compile a NEW output directory. Obtain the
official Qwen2.5-1.5B-Instruct tokenizer and match audit.json hashes if no local
cache exists. Use scripts.full_bank_handoff with new destinations to rebuild
review/GPU artifacts. manifest.json records every dataset file and artifact hash.
Old pilot and scorer-v2 banks remain untouched and are not mixed into this bank.
