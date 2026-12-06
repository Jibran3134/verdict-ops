# Actual scorer experiment evidence

These are real outputs from the fixed 60-task comparison, with unsuccessful outputs preserved. The adapter is saved outside Git under `data/models/scorer-natural-v4-trained/adapter`. Its hashes, settings, training history and run statuses are included here. The reviewed dataset and both user-edited review workbooks were preserved.

See [the experiment report](../../docs/scorer-training-run.md) for the protocol, measured results and failure analysis. The model remains inactive because numeric coverage and scoring agreement are inadequate. `numeric-baseline.json` is a training-only modal-score diagnostic, not generated model predictions.

`comparison.json` can be reproduced using the command in the report. `manifest.json` freezes these evidence files and the comparison implementation hash. All per-model prediction files contain the same 60 example IDs exactly once. Model weights, API keys and Colab connection details are absent.
