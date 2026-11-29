# Fine-tuning workflow

This pipeline is provided for execution on a CUDA-capable Colab/Kaggle GPU. It has not been trained merely by being added to the repository.

1. Export real-card annotation tasks: `python -m jobs.finetune.prepare --ideas 60`. This creates 360 **unlabeled** tasks in `data/runtime/annotation_tasks.jsonl`.
2. Draft or manually assign rubric labels. Every row must have `label_status: labeled`, a score, confidence and evidence-backed reason. Have a student check at least 60 examples, set `human_checked: true`, and record their annotator identity. Cover all six dimensions and score levels.
3. Keep a separate human verdict set in `eval/verdict_labels.json`. Its ideas are forbidden from model training/evaluation data. Use a separate subset for threshold tuning and a final untouched test subset.
4. Install `requirements.txt` and `requirements-ml.txt` in the GPU environment. Run `python -m jobs.finetune.train data/runtime/annotation_tasks.jsonl --qlora`. Default base: `Qwen/Qwen2.5-1.5B-Instruct`. Record actual GPU, dependency versions, settings and elapsed time.
5. The script splits by idea. All ideas with hand-checked rows are reserved for evaluation, plus a deterministic portion of the rest. It validates dataset minimums and masks prompt/padding tokens from the training loss. Retain an evaluation set with sufficient human-checked examples; do not review every idea and thereby leave no training set.
6. Merge: `python -m jobs.finetune.merge data/models/scorer-lora data/models/scorer-merged`. Model artifacts are ignored by Git. Publish through an appropriate model registry/release only when ready.
7. Build `services/model-runtime/Dockerfile`, mount merged artifacts read-only at `/models/scorer`, and expose only inside the service network. The runtime is offline and refuses to download model files. Set M5 `LOCAL_MODEL_URL=http://model-runtime:8080/v1`, `LOCAL_MODEL_NAME=scorer-lora`, and M10 `MODEL_MODE=local`. Add the explicit M5-to-model-runtime NetworkPolicy permission. Do not expose the model directly to the browser.
8. Generate predictions for the same held-out hand-checked cases from base, fine-tuned and hosted models. Save JSONL with `example_id`, raw `output`, `latency_ms`, and `cost_usd`. Labels must include the same `example_id`, `evidence`, `score`, and `human_checked`. Run `python -m jobs.finetune.compare <labels.jsonl> <base.jsonl> <finetuned.jsonl> <hosted.jsonl>`.
9. Report MAE, agreement within one point, JSON validity, citation validity, latency, cost, and at least one case where training did not help. Include abstentions; do not compute attractive agreement numbers by hiding failed examples.

The model produces **one dimension score**, matching the assignment's training format. M9 coordinates these calls into four agents, with competition/differentiation and feasibility/learning paired. Only M11 determines a verdict. Optional model blocker/duplicate assessments require supporting excerpts before becoming hard-gate findings.

The code checks counts, idea-level separation, row validity and annotator presence. Students must also inspect class/score coverage, source relevance and label quality. A count check cannot establish that labels are correct.
