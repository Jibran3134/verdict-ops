USER-REVIEWED SCORER v4

672 train / 156 validation / 144 test. The user confirms reviewing all labels and that Jibran and Alishba checked the final test. No review date was provided or invented; the PDF does not require one. AI label authorship and explicit planning assumptions are preserved. Both edited workbooks and the draft bank are untouched.

Project guide page 4 requires 300 examples, six dimensions/all score levels, 60 hand-checked evaluation examples and idea-level separation. M10 requires 300 training examples. Project preflight enforces these with schema, evidence and isolation checks. All score levels are checked across the training corpus, not every dimension/split combination. Stronger historical checks remain available as diagnostics; the 25 class/anchor warnings are advisory and are not hidden. This satisfies the implemented reading of the written minimums, not a guarantee of model quality.

Use annotations.jsonl with jobs.finetune.export or jobs.finetune.train --qlora --max-length 2560. Final test remains excluded from fitting and checkpoint selection. No model training has been performed.
