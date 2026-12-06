# Reviewed natural-proposal scorer experiment

Qwen2.5-1.5B-Instruct completed a real two-epoch QLoRA run on a Colab Tesla T4. The reviewed dataset was unchanged during fitting. The adapter is preserved locally, with its archive and adapter checksums in [artifact-preservation.json](../artifacts/scorer-natural-v4-evaluation/training/artifact-preservation.json). Weights and credentials are excluded from Git.

| Setting | Executed value |
| --- | --- |
| Dataset | Reviewed natural v4; 672 training / 156 validation / 144 final test |
| Dataset SHA-256 | `b81c9da34c272a669135849ee1ddd1c4ce902f17b34d76ffad2adb4e8c1c948b` |
| Training implementation | `989fa4b`; actual versions and GPU in run metadata |
| Quantization | NF4, double quantization, FP16 compute |
| LoRA | Rank 16; alpha 32; dropout 0.05; q/k/v/o projections |
| Optimization | 2 epochs; 168 optimizer steps; learning rate 0.0002; batch 1; accumulation 8; seed 42 |
| Context | 2,560-token limit; dynamic padding; overlength inputs rejected |
| Validation | Batch 1; loss only; final test excluded from validation loss |
| Selection | Lowest validation loss: epoch 2, checkpoint 168 |
| Validation loss | 0.2576 after epoch 1; 0.122317 after epoch 2 |
| Mean training loss | 0.393163 |
| Duration | 1,741.62 seconds inside trainer/save; 1,768.33 seconds including process startup |
| Peak GPU allocation | 6,767,127,552 bytes, as reported by PyTorch; excludes other GPU allocations |
| Recovery | Checkpoint every 20 steps; same-dataset hash and complete state required for resume |

These are training measurements, not final-test scoring accuracy. The [actual history](../artifacts/scorer-natural-v4-evaluation/training/log-history.json) and [run metadata](../artifacts/scorer-natural-v4-evaluation/training/run-metadata.json) retain the measurements.

A tokenizer preflight first failed because Transformers 5 returned a BatchEncoding; explicit `return_dict=False` fixed compatibility before fitting. The first actual GPU attempt then completed one epoch but failed during validation with evaluation batch size 8. Its weights were not saved. After the memory and recovery fixes, the second attempt completed both epochs on the same frozen dataset. The failed attempt statuses remain alongside the successful run. No failed attempt is represented as a successful experiment.

The students' review confirmation is the provenance recorded in the reviewed dataset. This experiment adds no human annotations, signatures or review dates. Original AI hypotheses about student resources and project scope remain hypotheses.

## Comparison protocol

The [fixed selection](../eval/scorer-comparison-v4.json) contains 60 hand-checked final-test tasks, ten per dimension, and was committed before any test prediction. It is a stratified subset of the 144 final-test tasks. All three models receive the same system/user messages; the reference assistant answer is removed. No test result selects a checkpoint. The other 84 test tasks are not included in this comparison.

Both GPU models use the same Qwen base, NF4 configuration, greedy decoding and a 512-new-token limit. Groq uses `openai/gpt-oss-20b`, temperature 0, low reasoning effort, JSON-object mode and a 1,500-completion-token limit including reasoning. These provider-specific execution differences remain part of the comparison. JSON-object mode constrains parsing, while scorer field types and dimension names are validated separately. No response is repaired or retried for a better score.

Groq's HTTP 429 responses were retried using Retry-After. One HTTP 400 stopped the initial runner after 49 successful responses. That failed case was retained without retry; its body and latency were not retained, and its usage cost is conservatively estimated. Resume continued only the ten unattempted cases. The improved runner records subsequent provider failures directly. Successful usage-derived charges are published token-price equivalents, not an invoice or a measurement of free credits. [Groq publishes the model prices](https://console.groq.com/docs/models).

MAE applies only to valid numeric predictions, so it must be read with numeric coverage. Within-one agreement uses all numeric reference cases, counting schema failures and unexpected abstentions as misses. Abstention agreement is reported separately. `valid_json_rate` retains the historical schema-valid meaning; `schema_valid_rate` names it explicitly and `parseable_json_rate` measures parsing alone. Citation validity checks membership in supplied evidence, not factual entailment. GPU `cost_usd: 0` means no hosted API call; GPU/account charges were not measured. GPU latency includes tokenization, generation and decoding; hosted latency covers an HTTP request, excludes rate-limit waiting, and is unavailable for the one original HTTP 400.

The corpus has documented per-dimension score gaps, class concentrations and hypothetical contexts. Sixty stratified tasks cannot establish population-wide or production accuracy. Model activation, merged serving weights, verdict calibration and live deployment validation remain separate work.

## Measured held-out results

The reference subset contains 50 numeric scores and 10 abstentions. All 60 attempts per model are retained.

| Metric | Base Qwen | Fine-tuned Qwen | Groq GPT OSS 20B |
| --- | ---: | ---: | ---: |
| Parseable JSON | 0/60 | 59/60 | 59/60 |
| Schema-valid / task-valid responses | 0/60 | 59/60 | 0/60 |
| Valid numeric coverage | 0/50 | 23/50 (46%) | 0/50 |
| Within one point, all numeric references | 0/50 | 17/50 (34%) | 0/50 |
| MAE on valid numeric predictions | Unavailable | 0.8261 | Unavailable |
| Abstention agreement | 0/10 | 9/10 (90%) | 0/10 |
| Supplied-evidence citation membership | Unavailable | 100% of emitted citations | Unavailable |
| Mean measured latency | 7,885.79 ms | 7,845.29 ms | 1,024.20 ms, 59 measurements |
| Mean API token-price equivalent | $0 | $0 | $0.00025053 |
| Provider errors | 0 | 0 | 1 HTTP 400 |

Raw predictions, settings, execution receipts, [machine-readable metrics](../artifacts/scorer-natural-v4-evaluation/comparison.json) and [dimension-level results](../artifacts/scorer-natural-v4-evaluation/comparison-by-dimension.json) are retained. GPU inference took 487.94 seconds for the base model and 484.42 seconds for the fine-tuned model, including model initialization and process overhead. Total Groq token-price equivalent is $0.01503175, including one conservative estimate; GPU costs are not measured.

Fine-tuning learned the response format, but it did not produce a sufficiently reliable numeric scorer. It abstained on 35/60 cases: nine expected abstentions and 26 cases whose reviewed reference was numeric. One additional response failed schema validation. It produced 24 numeric outputs, of which 23 had numeric references and one should have abstained. Competition and risk each had zero numeric coverage. The [training-only modal-score diagnostic](../artifacts/scorer-natural-v4-evaluation/numeric-baseline.json) reaches 62% within-one agreement with 100% numeric coverage, compared with 34% for the fine-tuned model. That diagnostic generates no reasons or citations and is not an alternative validated model.

The base model commonly used Markdown fences, incorrect dimension names and list-valued features. Groq returned parseable JSON for its 59 successful calls but also used list-valued features, and some dimension names were invalid. Their unavailable MAEs do not mean zero error. These results measure compatibility with the locked task prompt; they do not establish a general ranking of the models' reasoning ability. No schema repair or prompt adjustment was applied after seeing test results.

A concrete case where training did not deliver the required score is `request-2414379f46690889:competition`. Its reviewed reference is 2, based on named alternatives in an established product category. The fine-tuned model abstained, saying there were too few active product descriptions. The base response contained the number 2 but used an invalid dimension name, Markdown fences and list-valued features; neither model delivered a valid correct numeric scorer response. Two further over-abstention examples are preserved in [failure-cases.json](../artifacts/scorer-natural-v4-evaluation/failure-cases.json), including a null-score response whose reason inconsistently says it gives score 0.

The trained adapter is retained as an experimental artifact and is **not activated as the project scorer**. No further fitting or dataset changes were performed after this comparison. The immediate follow-up is to investigate excessive abstention and strengthen the task contract using validation data before considering another training run or evaluating a new final test. The current test results remain frozen.

To reproduce these metrics without repeating inference:

```powershell
python -m jobs.finetune.compare data/training/scorer-natural-v4-reviewed/export/test-labels.jsonl artifacts/scorer-natural-v4-evaluation/base.jsonl artifacts/scorer-natural-v4-evaluation/fine-tuned.jsonl artifacts/scorer-natural-v4-evaluation/groq.jsonl --selection eval/scorer-comparison-v4.json --output data/runtime/reproduced-scorer-comparison.json
```
