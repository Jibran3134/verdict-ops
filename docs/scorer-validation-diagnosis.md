# Scorer validation diagnosis and Colab handoff

Latest result: the user completed the account-handoff inference and supplied its real results ZIP. All 72 responses completed successfully, with the unchanged adapter. The clarified contract regressed substantially for the adapter and is rejected. The trained model remains inactive. See the completed-run section below.

The original model and frozen 60-case final-test report remain unchanged. This follow-up uses a separate precommitted 36-case validation selection, six tasks per dimension, covering the score anchors observed in validation. Reference answers are removed before inference. No weights were fitted.

The static training/validation audit found that output field names lacked explicit JSON types, all stored retrieval relevance values were zero, and score values represented about 2.08% of serialized training-target text tokens. Competition and risk training abstention rates were 23/112 and 21/112, so their prior all-abstention model predictions cannot be explained by a majority-null training class alone. Token allocation and metadata observations are diagnostic hypotheses, not measured causal explanations.

The clarified experimental prompt specifies field types and the exact dimension, explains the conditional status of project assumptions, preserves the need for relevant citations, and still requires abstention when essential information is missing. Schema and assumption explanations were tested together; this pilot does not isolate their individual effects. The runtime application's default prompt is unchanged.

The user explicitly authorized sending the selected validation prompts to Groq. Both variants completed all 36 cases with the same `openai/gpt-oss-20b` settings and no reference answers. The subset contains 33 numeric references and three abstentions.

| Groq validation metric | Original prompt | Clarified contract |
| --- | ---: | ---: |
| Schema/task-valid responses | 1/36 | 35/36 |
| Valid numeric coverage | 1/33 | 26/33 |
| Within one point, all numeric references | 1/33 | 19/33 (57.6%) |
| Correct required abstentions | 0/3 | 1/3 |
| MAE on covered numeric cases | 1.0 on one case | 1.1538 on 26 cases |

The original prompt produced list-valued features in 35 cases and invalid dimension names in seven. Clarification fixed most formatting failures, but six numeric-reference cases still abstained and two required abstentions instead received numeric scores. One risk case with unspecified deployment conditions received score 5 at confidence 0.95. The clarification is not ready for automatic production activation. The training-only modal-score diagnostic reaches 20/33 within-one agreement, above the clarified model's 19/33; conditional MAEs must be read with their different coverage.

[Raw outputs, metrics and failure examples](../artifacts/scorer-validation-diagnosis-v1/) are preserved. Total hosted token-price equivalent is $0.01998908; actual billing is not measured. These are stratified validation results, not new final-test accuracy.

The existing adapter was restored to a T4 with a matching SHA-256 and the paired validation job started. The last retrieved progress was ten outputs per variant. Colab then disconnected and refused GPU reconnection because of account usage limits. Complete adapter outputs were not retrieved, so no paired adapter metrics are claimed.

At the user's request, a private account-handoff bundle is saved at `data/runtime/colab-account-handoff/scorer-validation-restore.zip`. It contains the verified adapter, inference source, pinned dependency requirements, validation inputs and frozen selection; it excludes credentials and training/final-test examples. The checksum is in [account-handoff.json](../artifacts/scorer-validation-diagnosis-v1/account-handoff.json). Model weights stay outside Git.

Open [Continue-Scorer-Validation.ipynb](../artifacts/Continue-Scorer-Validation.ipynb) in the user-chosen Google account and upload the private bundle. This clean notebook restores the already-trained model, runs a separate validation inference attempt in a foreground cell, and exports actual outputs. Its initially empty cells are not claimed execution evidence. The assistant opened the account chooser and leaves account selection to the user. No additional fitting or production activation is authorized by this handoff.

## Completed account-handoff run

The user executed the prepared continuation notebook in the chosen Colab account and provided the downloaded ZIP. This is a separate completed inference attempt; the unavailable earlier attempt remains preserved as incomplete. The new run completed 36 cases under each prompt in 607.79 seconds on a Tesla T4. Its adapter, validation data, selection, prompt policy and executed implementation hashes match the prepared handoff. No weights were fitted. The restored base cache revision is recorded as `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`.

| Adapter validation metric | Original prompt | Clarified contract |
| --- | ---: | ---: |
| Schema-valid JSON | 36/36 | 36/36 |
| Task-valid responses | 36/36 | 28/36 |
| Valid numeric coverage | 17/33 (51.5%) | 1/33 (3.0%) |
| Within one point, all numeric references | 13/33 (39.4%) | 1/33 (3.0%) |
| Correct required abstentions | 3/3 | 3/3 |
| Raw abstentions on numeric-reference cases | 16/33 | 32/33 |
| Malformed abstentions | 0 | 8 |
| MAE on covered numeric cases | 1.1176 on 17 cases | 0 on one case |

The zero MAE in the clarified condition reflects only one covered numeric case; it is not a scoring improvement. Eight clarified outputs emitted a null score with nonempty evidence IDs, violating the explicit abstention contract despite parsing as the score schema. All failures remain in the metrics and raw files. The same locked prompt change therefore improved Groq's formatting while worsening this adapter's scoring and task compliance. This pilot does not identify which part of the bundled clarification caused the regression.

The clarified prompt is **rejected for the adapter**. The original runtime prompt remains unchanged, and neither the adapter nor the experimental contract is activated. The original adapter still trails the training-only modal-score diagnostic on this stratified subset (13/33 versus 20/33 within one point). Another prompt-only fix is not established by this experiment. A further validation study should examine score decisions and abstention calibration with the existing adapter before proposing additional fitting; no new training run was started.

[Raw completed adapter outputs and receipts](../artifacts/scorer-validation-diagnosis-v1/adapter-account-handoff/) and [the combined comparison](../artifacts/scorer-validation-diagnosis-v1/account-handoff-comparison.json) preserve all attempts. The original frozen final-test report and reviewed dataset are unchanged.

Reproduce the combined validation metrics locally:

```powershell
python -m jobs.finetune.validation_report data/training/scorer-natural-v4-reviewed/export/validation.jsonl --selection eval/scorer-validation-diagnosis-v1.json --adapter artifacts/scorer-validation-diagnosis-v1/adapter-account-handoff/predictions.jsonl --hosted artifacts/scorer-validation-diagnosis-v1/groq/predictions.jsonl --output data/runtime/reproduced-handoff-comparison.json
```

## Neutral repetition-penalty validation

This local follow-up completed all 36 cases with the original prompt, unchanged adapter, pinned base revision and explicit `repetition_penalty=1.0`. The run recorded an inherited penalty of 1.1. It took 364.56 seconds on the same T4/software stack and performed no fitting. The earlier 1.1 baseline is preserved.

| Validation metric | Inherited 1.1 baseline | Explicit 1.0 |
| --- | ---: | ---: |
| Valid numeric coverage | 17/33 (51.5%) | 30/33 (90.9%) |
| Within one point, all numeric references | 13/33 (39.4%) | 20/33 (60.6%) |
| Unnecessary abstentions on numeric references | 16 | 3 |
| Correct required abstentions | 3/3 | 1/3 |
| Task-valid responses | 36/36 | 36/36 |
| MAE on covered numeric cases | 1.1176 on 17 cases | 1.4333 on 30 cases |

The same 17 cases with numeric outputs in both conditions have identical aggregate MAE of 1.1176. The increased overall MAE includes newly covered, harder cases, so the conditional MAEs alone do not describe the coverage improvement. Across all 36 tasks, seven become correct and two previously correct abstentions become incorrect numeric outputs; fourteen remain correct in both conditions and thirteen in neither.

The default model config applies repetition penalties to tokens already present in the input. Local tokenizer analysis found score digit tokens 0-5 in every selected prompt and the standalone null token in none. The score-probability probe (36 completed cases, unchanged weights) and controlled full-response results support decoding bias as one contributor to excess abstention. They do not establish that the remaining numeric errors or insufficient-evidence handling are solved.

The corrected condition still incorrectly scores a risk case with missing deployment details and a demand case whose reference abstains. Its numeric within-one agreement equals the training-only modal-score diagnostic (20/33). Consequently the model remains inactive. No further prompt experiments or fitting were started. The original final-test report remains unchanged; these are validation-only results, not fresh final-test accuracy.

The explicit neutral penalty is applied locally in the standalone scorer predictor and offline serving code, with a regression test against inherited 1.1 defaults. The application has not been activated or deployed. [The complete comparison and raw evidence](../artifacts/scorer-neutral-generation-v1/comparison.json) remain local while GitHub publishing is paused at the user's request.
