# Reviewed final-verdict cases

The user confirmed completing `artifacts/Verdict-Calibration-Review.xlsx`.
Its bytes are preserved; SHA-256 is
`1516f0c767df262dce317ec329ba03043f579ac8ffb4d445bd1b5a813761a7b5`.

There are 24 accepted cases across 12 families: 12 tuning and 12 evaluation. The two
regex cases marked Exclude/revise remain recorded separately. Accepted labels
are 6 INSUFFICIENT_EVIDENCE, 9 NO-GO, 5 GO and 4 PIVOT. Profiles/scope/effort remain declared
hypothetical planning conditions; original case design was AI-assisted. Review
provenance is the user's attestation, not invented reviewer identities or dates.

The original scorer training corpus and saved adapter remain unchanged. Case IDs
and titles were checked against it; the workbook also records semantic-overlap
judgments. Related topics remain a small-benchmark limitation. Family variants
stay in the same split. Human verdicts/reasons are never included in the GPU ZIP.

## Evidence preparation

Of 69 referenced sources, 29 match the existing snapshot and 35 have usable bounded
original web excerpts. Forty web references were fetched conservatively: 37 returned
content, two 404s and one robots-policy failure were retained. Two nominally
successful pages were unsuitable (a challenge page and a generic redirected
training catalogue), so they are omitted too. No unavailable page or supplied
paraphrase is presented as an original quotation.

Each case records omitted references. Sources were materialized in a separate
evaluation KB, with 64 actual evidence IDs verified against stored source chunks.
The deployed live KB was not changed. Original workbook IDs map to canonical
evaluation IDs in `verdict-calibration-inference-v2/evaluation-kb-id-map.json`.
Raw page bodies are kept only in ignored runtime storage; no full web pages or
model weights are committed here. The exported source excerpts are short and
may omit context the human reviewer used.

The [Docker guide](https://docs.docker.com/learn/content/how-image-layers-and-the-build-cache-work/)
also offers simulated browser terminals; avoiding a Docker
daemon alone does not establish uniqueness. Preserve the user's GO label, but
do not endorse that absence claim as an established fact. Other human reasons
use rough score estimates under the starting presets, limiting independence.
Some NO-GO judgments intentionally prioritize hours despite thin evidence; the
course requires evidence-first gates. Measure these disagreements rather than
changing the gate order or silently editing labels.

## Inference and calibration status

**Model inference and before/after calibration results have not run yet.**
The prepared v2 notebook evaluates 144 dimension requests using the saved adapter,
with at most one retry and no fitting or hosted API calls. Sources, prompts and
input hashes are frozen before predictions. Explicit B-case references to the
"same lab/simulator" include their A-case scope, without its verdict/reason.

The longest prompt is 2,595 tokens; the inference allowance is 4,096 including up to 512
new tokens. This is an inference setting, not a change to the original 2,560-token
training budget. GPU FP16 arithmetic differs from the CPU FP32 deployment.
This is fixed-evidence model-plus-M11 evaluation, not fresh end-to-end live
retrieval or browser acceptance.

The weights-containing ZIP is deliberately outside Git:
`data/runtime/verdict-calibration-inference-v2.zip` in the main workspace.
Open `artifacts/Verdict-Calibration-Inference-v2.ipynb` in Colab, select a T4 GPU,
upload that ZIP and run the three code cells. Return the downloaded result ZIP.
The final cell resumes only unfinished inputs on identical hashes/settings.

After checking the actual returned predictions, run:

```powershell
python -m jobs.calibrate_verdict data/evaluation/verdict-reviewed-v1 <returned-predictions.jsonl> --contexts data/evaluation/verdict-reviewed-v1/verdict-calibration-inference-v2/case-contexts.json --output data/runtime/verdict-calibration-measured-v1
```

Selection uses only tuning cases, prioritizing fewer unsafe NO-GO-to-GO errors,
then agreement, then minimum change. The 27 declared candidates adjust thresholds
and course-project weight emphasis; required gates/order, confidence and floors
are unchanged. The chosen configuration is written before held-out evaluation.
If initial settings remain best, report that honestly. Do not manufacture an
improvement or select parameters using evaluation labels.

Only after real predictions exist should `eval/verdict_labels.json` receive
schema-valid M11 inputs. When publishing final metrics, distinguish tuning from
held-out evaluation, retain raw failures and report falseGO errors separately.
No empty label file or prepared script establishes completed calibration.

Validation so far: 19 focused tests passed (import integrity, source references,
answer isolation, output guards, scope references and tuning/evaluation separation),
Ruff passed, ZIP CRC/file hashes verified and the human workbook stayed unchanged.
