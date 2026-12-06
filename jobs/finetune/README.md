# Fine-tuning workflow

The reviewed natural-v4 GPU run has completed. See [the execution report](../../docs/scorer-training-run.md) and [recorded metadata](../../artifacts/scorer-natural-v4-evaluation/training/run-metadata.json). The selected adapter is local at `data/models/scorer-natural-v4-trained/adapter`; it is excluded from Git. Historical draft workflows below remain for provenance.

The current reproducible comparison uses the frozen 60-task selection for every model. GPU prediction requires the Colab GPU environment; the hosted command uses the ignored local `.env` key. Do not upload the key to Colab.

```powershell
python -m jobs.finetune.predict data/training/scorer-natural-v4-reviewed/export/test.jsonl --selection eval/scorer-comparison-v4.json --output data/runtime/base-new.jsonl
python -m jobs.finetune.predict data/training/scorer-natural-v4-reviewed/export/test.jsonl --selection eval/scorer-comparison-v4.json --adapter data/models/scorer-natural-v4-trained/adapter --output data/runtime/fine-tuned-new.jsonl
python -m jobs.finetune.predict_hosted data/training/scorer-natural-v4-reviewed/export/test.jsonl --selection eval/scorer-comparison-v4.json --output data/runtime/groq-new.jsonl
python -m jobs.finetune.compare data/training/scorer-natural-v4-reviewed/export/test-labels.jsonl data/runtime/base-new.jsonl data/runtime/fine-tuned-new.jsonl data/runtime/groq-new.jsonl --selection eval/scorer-comparison-v4.json --output data/runtime/comparison-new.json
```

Use fresh output paths to preserve previous results. Hosted `--resume` verifies the frozen settings and skips the exact saved prefix, including recorded failures. It never retries a completed case for a better answer. These commands perform inference only; training is not repeated.


## Current user-reviewed training snapshot

Use `data/training/scorer-natural-v4-reviewed/annotations.jsonl`: 672 train / 156 validation / 144 test examples. The user confirms reviewing the dataset and that Jibran and Alishba checked all final-test cases. The review date was not supplied and is optional. AI label authorship is preserved separately from human confirmation; no individual annotation allocation is invented. Both edited workbooks and all older drafts remain untouched.

[The verified PDF requirements](../../docs/training-requirements.md) govern the default `validate_project_three_way` gate. Training and export enforce 300 training examples, six dimensions and scores 0?5 across training, 60 hand-checked final-test examples, valid schema/evidence and idea/family/source separation. Per-dimension/split anchor quotas and percentage ceilings are advisory diagnostics, not additional project requirements. Older sections below describe historical stricter tooling and are superseded by this section where they conflict. The known demand imbalance and coverage warnings remain recorded; this is not a guarantee of model quality.

GPU command after installing `requirements.txt` and `requirements-ml.txt` on Colab/Kaggle: `python -m jobs.finetune.train data/training/scorer-natural-v4-reviewed/annotations.jsonl --qlora --max-length 2560`. The tokenizer measured a maximum of 2,294; final test remains excluded from fitting/checkpoint selection. The reviewed `export/` contains train, validation, test and hand-checked test labels. No GPU run has been performed.

## AI-scored natural proposals for verification (6 December 2026)

The [scored review workbook](../../artifacts/Natural-Proposals-v4-Scored-Review.xlsx) now supplies all six draft scores for the 162 natural proposals: **972 labeled rows**, including **75 deliberate abstentions (7.7%)**. The [draft bank](../../data/training/scorer-natural-v4-draft/README.txt) has 672 train / 156 validation / 144 test rows, regrouped across all sources actually used for these labels. The original curation pool remains unchanged and unlabeled; your locally edited curation workbook is not overwritten.

Every student adaptation, profile, effort estimate, available test resource and deployment condition is an explicit AI hypothesis, not an observed implementation. Cases exposes complete inputs and a six-score overview. Labels/Evidence provides task-specific reasons and exact excerpts; Review export is the editable label/review sheet. A separate 60-row final-test queue suggests 30 checks per student without recording them as completed work. `jobs.finetune.apply_reviews` accepts the exported UTF-8 CSV and this bank's annotations into a fresh reviewed JSONL. Input corrections must be made in a copied case/annotation file; score CSV import does not change profiles or scope.

The labels cite 284 records: 242 GitHub, 36 YC and six explicitly selected relevant Stack Exchange records. Source feature requests are classified as complaint/problem evidence for the runtime feature contract, retaining original_kind. Added comparison metadata does not prove market share or absence of competition. Closed reports remain historical motivation; inactive/acquired company records do not establish current competitor strength. The resource-blocked physical projects and two explicit permission-denial counterfactuals receive the corresponding low feasibility/risk scores.

The current dataset is **not a final training freeze**. Demand is concentrated at 2, and some justified anchors are absent (notably widespread pain with growth and adequately covered no-direct-competitor evidence). Missing anchors/dominant classes remain reported in audit.json and are not waived in the training gate. All new human review fields remain pending. The visible title-suffix predictor has zero seen-suffix coverage/lift over a majority predictor on this final-test split; that removes this particular repeated-title shortcut, but does not establish model generalization or correct labels. The actual tokenizer maximum is 2,294 tokens; use at least 2,560 after final review and rerun token auditing if inputs change. No GPU run, measured accuracy or confidence calibration is claimed.

Reproduce into fresh paths with `jobs.finetune.natural_context`, `jobs.finetune.natural_labels --tokenizer-dir <official-cached-tokenizer>`, and `scripts.natural_scored_handoff`. Source contexts, explicit per-case plans and artifact hashes are retained. Review the draft labels, resolve documented evidence/coverage gaps, then freeze and package the final dataset before fine-tuning.

## Natural proposal expansion and freeze status (6 December 2026)

Do not freeze v3 for final training merely because its numeric distribution is balanced. `python -m jobs.finetune.proposal_audit data/training/scorer-balanced-v3/annotations.jsonl` reproduces a train-derived, title-suffix-only lookup: 115/144 correct final-test labels (79.86%), with 100% competition/differentiation accuracy. All abstentions occur in its thin-proposal pattern. The user reports manual review of v3; this audit concerns corpus design independently of that review, and stored reviewer identities/dates are unchanged.

The [new workbook](../../artifacts/Natural-Proposals-v4-Curation.xlsx) and [curation card](../../data/curation/natural-proposals-v4/README.txt) contain 126 natural GitHub problem/feature requests across 42 topic families plus 36 existing YC company concepts, with 289 selected source/context cards from YC, GitHub and Stack Exchange. There are 972 **blank, unlabeled** dimension tasks, prospectively split 678/144/150; these are not abstentions and have no approved score distribution. Natural proposals and source context do not establish student skills, effort, deployment safety or market-wide competitor coverage. Related-source search matches still require semantic review.

Use **Case design** to record a bounded implementation and explicit profile/effort/safeguards, then **Annotation tasks** for actual evidence-backed labels. Recompute global family/source grouping before combining pools; the new-only grouping does not make concatenation with v3 safe. Rerun evidence/consistency, selective abstention, shortcut and token audits on the final labeled corpus before freezing and packaging the GPU run. The ordinary training/export loader rejects the expansion as unlabeled. No new human review, labels or model outcomes are claimed.

To reproduce into fresh paths: run `jobs.finetune.proposal_collect`, then `jobs.finetune.proposal_yc`, `jobs.finetune.proposal_pack` and `scripts.proposal_handoff`. Collection uses the M5 allowlist, robots, sanitization, rate limits and ignored resumable caches. Known missing sources remain recorded rather than fabricated. Source snapshot manifests and workbook hashes preserve provenance. Historical v3/pilot files are unchanged.

## Balanced three-way bank v3

The current [review workbook](../../artifacts/Scorer-Balanced-v3-Review.xlsx) and [GPU bundle](../../artifacts/scorer-balanced-v3-gpu.zip) contain 1,152 AI draft dimension rows: 864 training, 144 validation and 144 final test. The 192 scenarios belong to 24 research families; they are not 192 observed startups. All six dimensions cover integer scores 0–5 in every split, abstentions are 12.5%, and no individual class exceeds the 35% gate. [The dataset card](../../data/training/scorer-balanced-v3/README.txt) distinguishes real excerpts/API observations from hypothetical scopes, profiles, effort and judgments. High competition-room labels are explicitly closed-inventory exercises; source completeness, style generalization and human label agreement are not established by balance alone.

After actual context review, apply Review export's UTF-8 CSV with `jobs.finetune.apply_reviews` to a fresh JSONL file. The 60-row Final test queue suggests 30 annotations per student with independent cross-review; suggested names are not completed review fields. Train/validation rows require confirmed context; test gold requires an actual separate reviewer/date. `jobs.finetune.export` produces `train.jsonl`, `validation.jsonl`, `test.jsonl` and the checked `test-labels.jsonl`. `jobs.finetune.train <reviewed.jsonl> --qlora --max-length 3072` fits train and uses only validation for model selection. Final test is not supplied to Trainer. All shipped labels remain unreviewed and deliberately fail this gate.

The same Qwen tokenizer measured a maximum of 2,660 tokens; 48 rows exceed 2,048, and all fit 3,072. No answer is silently truncated. The notebook and bundle are prepared but no GPU training, calibrated confidence or model improvement is claimed. Legacy two-way files remain supported with explicit legacy labeling in training settings; they do not establish an independent final test.

## Historical YC / GitHub / Stack Exchange review pilot

Use [the audited workbook](../../artifacts/YC-Pilot-Audited-Review.xlsx), starting with **AI audit**, before manual checking. The [audited dataset](../../data/training/yc-pilot-audited-v2/README.txt) preserves the original pilot and narrows context to relevant excerpts. All 60 examples now fit 2,048 tokens (maximum 1,860); the original had 54 overlength examples, maximum 2,618. Source matching confirmed the saved excerpts, but did not establish truth or rubric correctness. Most dated evidence is historical and most issues/questions were already closed or answered. Closed does not necessarily mean fixed, and an answer does not necessarily resolve the user's need.

The 48 training / 12 evaluation rows are insufficient: training needs at least 300 rows after holdout, plus at least 60 genuinely checked evaluation rows and full six-dimension score coverage. Three dimensions currently have only abstentions and learning is always 3. Do not fix this by duplicating or padding drafts. The minimum count expansion is 42 training cases plus eight evaluation cases, each with six dimensions. A practical target is 100 distinct cases: 480 training rows, 60 validation rows and 60 untouched final-test rows. That target still needs evidence quality, anchor coverage and empirical validation. The current training command uses its evaluation split as validation; isolate final-test families before the final model comparison.

The older scorer-v2 bank below is preserved as historical work; do not combine it with the selected-source pilot without checking source selection and family overlap.

This pipeline is provided for execution on a CUDA-capable Colab/Kaggle GPU. It has not been trained merely by being added to the repository.

## Prepared offline dataset

The self-contained [GPU bundle](../../artifacts/gpu-training-bundle.zip) contains **624 AI-labeled drafts**: **528 training rows** (367 numeric, 161 abstentions) and **96 held-out rows** (71 numeric, 25 abstentions), across 104 synthetic project/profile cases and 25 disjoint families. The [dataset folder](../../data/training/scorer-v2) includes raw annotations, training/evaluation chat previews, a CSV review sheet, 51 attributable public source cards, a manifest and a Colab notebook. Existing UI batches remain unchanged.

The labels and effort assumptions are AI-authored. Human-check count is **zero**. Inspect and correct all labels/contexts; have a separate student check at least 60 held-out rows across the six dimensions. Preserve family splits. Do not convert draft review flags into claims of completed human work. The manifest reports absent score anchors and the one public card shared across splits. Strong differentiation/high-demand anchors require additional evidence; the draft bank does not satisfy full score-level coverage merely by reaching its row count.

Edit `review.csv` using the raw JSONL/source index for context, or directly edit a copy of `annotations.jsonl`. The CSV supports corrected scores, reasons, citation IDs and explicit context/reviewer fields. Apply actual CSV edits and validate/export:

```powershell
python -m jobs.finetune.apply_reviews data/training/scorer-v2/annotations.jsonl review.csv --output reviewed-annotations.jsonl
python -m jobs.finetune.export reviewed-annotations.jsonl --output data/runtime/reviewed
python -m jobs.finetune.train reviewed-annotations.jsonl --qlora --max-length 2048
```

The exporter retains checked gold labels separately in `evaluation-labels.jsonl` for the three-model comparison. An unchanged draft is intentionally refused by the review gate. The Colab notebook accepts either the edited CSV or reviewed JSONL and stops if validation fails.

Token audit with the official Qwen tokenizer/template measured 898–1,734 tokens per example; all 624 fit in 2,048. The previous 1,536 limit would truncate 128 full examples. The trainer now rejects overlength sequences, checks the assistant boundary, and masks only prompt/padding tokens. It validates the dataset before importing the GPU stack and tokenizes before loading model weights. This is data/token validation, not a completed GPU training run.

To regenerate into a fresh output directory, install `requirements-data.txt`, obtain `tokenizer.json` and `tokenizer_config.json` for `Qwen/Qwen2.5-1.5B-Instruct`, then run `python -m jobs.finetune.package_data --output data/training/new-draft --bundle artifacts/new-draft.zip --tokenizer-dir <tokenizer-directory>`. Existing dataset and archive paths are preserved rather than overwritten.

Recommended labeling path: use **Annotation lab** in the running application. Start with the 12-case pilot, add your teammate, curate the contexts and citations, then expand to the full bank as needed. See [the annotation guide](../../docs/annotation-guide.md). The bank contains 80 unlabeled cases across 20 idea families and four profiles; its fixed split supports 408 training rows and 72 independently checked evaluation rows. No labels or human checks are prefilled. Practice batches are excluded from training.

UI exports already include explicit family-level train/evaluation assignments. The loader preserves those assignments, rejects duplicate rows and family leakage, keeps selected citations, and builds the same rubric/context messages as inference. Legacy files without assignments retain their deterministic held-out-group split. Evidence must have the complete scorer metadata and at most six 450-character excerpts; old unlabeled drafts need conversion or fresh export before training.

1. Export real-card annotation tasks: `python -m jobs.finetune.prepare --ideas 80`. This creates 480 **unlabeled** tasks with explicit synthetic student profiles. The command refuses to overwrite an existing annotation file; use `--output` to choose a new path.
2. Refine each proposed project's scope/effort and profile before assigning labels. Add relevant independent evidence; a single source cannot justify every high score. Every finished row must have `label_status: labeled`, a score, confidence and evidence-backed reason. An explicit abstention uses a null score, zero confidence, and a reason. Have a student check at least 60 examples, set `human_checked: true`, and record their annotator identity. Cover all six dimensions and score levels.
3. Keep a separate human verdict set in `eval/verdict_labels.json`. Its ideas are forbidden from model training/evaluation data. Use a separate subset for threshold tuning and a final untouched test subset.
4. Install `requirements.txt` and `requirements-ml.txt` in the GPU environment. Run `python -m jobs.finetune.train data/runtime/annotation_tasks.jsonl --qlora`. Default base: `Qwen/Qwen2.5-1.5B-Instruct`. Record actual GPU, dependency versions, settings and elapsed time.
5. The script preserves explicit idea-family split assignments from the UI. For legacy unassigned files, hand-checked families are reserved for evaluation plus a deterministic portion of the rest. It validates dataset minimums and masks prompt/padding tokens from the training loss. `--max-length` defaults to 2,048; an example exceeding the configured length fails before model loading rather than truncating its answer. Retain an evaluation set with sufficient human-checked examples; do not mark training rows as held-out checks.
6. Merge: `python -m jobs.finetune.merge data/models/scorer-lora data/models/scorer-merged`. Model artifacts are ignored by Git. Publish through an appropriate model registry/release only when ready.
7. Build `services/model-runtime/Dockerfile`, mount merged artifacts read-only at `/models/scorer`, and expose only inside the service network. The runtime is offline and refuses to download model files. Set M5 `LOCAL_MODEL_URL=http://model-runtime:8080/v1`, `LOCAL_MODEL_NAME=scorer-lora`, and M10 `MODEL_MODE=local`. Add the explicit M5-to-model-runtime NetworkPolicy permission. Do not expose the model directly to the browser.
8. Generate predictions for the same held-out hand-checked cases from base, fine-tuned and hosted models. Save JSONL with `example_id`, raw `output`, `latency_ms`, and `cost_usd`. Labels must include the same `example_id`, `evidence`, `score`, and `human_checked`. Run `python -m jobs.finetune.compare <labels.jsonl> <base.jsonl> <finetuned.jsonl> <hosted.jsonl>`.
9. Report MAE, agreement within one point, JSON validity, citation validity, latency, cost, and at least one case where training did not help. Include abstentions; do not compute attractive agreement numbers by hiding failed examples.

The model produces **one dimension score**, matching the assignment's training format. M9 coordinates these calls into four agents, with competition/differentiation and feasibility/learning paired. Only M11 determines a verdict. Optional model blocker/duplicate assessments require supporting excerpts before becoming hard-gate findings.

The code checks that at least 300 examples remain in training after the idea-level split, plus at least 60 hand-checked examples reserved for evaluation. It also checks profile/row validity and annotator presence. Students must inspect class/score coverage, source relevance and label quality. A count check cannot establish that labels are correct.
