# Fine-tuning workflow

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
