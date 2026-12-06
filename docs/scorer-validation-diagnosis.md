# Scorer validation diagnosis and Colab handoff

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
