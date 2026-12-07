# VerdictOps

The refreshed [project report](docs/report.pdf) is ten pages; the [captioned screenshot appendix](docs/screenshot-appendix.pdf) is separate. [Editable report source](docs/report-source.json) and [evidence index](docs/screenshots/README.md) preserve measured results and scope limits. Main47c7a1f passed required CI and Jenkins41 full delivery. Current Discover/Validate browser checks passed; student hours/signatures and grader access remain manual.

## Latest verdict evaluation: 7 December 2026

The reviewed verdict calibration experiment is complete. On 12 held-out cases,
agreement stayed at 5/12 (41.7%) before and after tuning; the existing rules were
retained. Model output failures and frequent abstentions limit quality. See
[the reviewed-case results](data/evaluation/verdict-reviewed-v1/README.md) and
`artifacts/verdict-calibration-v1/` for actual outputs and confusion matrices.
Older progress descriptions below are historical; use the continuation brief
for outstanding integration and submission work.

Evidence-backed project discovery and validation for CS4032 Software Construction and Development.

## What works

- Account registration/login, HTTP-only sessions, editable student profiles.
- Persisted Discover and Validate runs, live SSE activity, clarification, budget approval/decline.
- Six dimension schemas; four parallel scorer roles; deterministic gates, scoring, confidence, sensitivity and what-if targets.
- Idea history, generated ideas, comparison, version 2, extractive claim challenges.
- A reproducible snapshot of **1,545 real public cards**: Hacker News 153, GitHub 692, Stack Exchange 700.
- Keyword/vector fusion, reranking, date/source/niche filters, stable chunk citations; optional local BGE semantic embeddings in the KB image.
- Traces, per-run cost/token/page/step reservations, checkpoint reuse, cache, data coverage and drift reporting.
- Separate module Dockerfiles, Compose, Kubernetes, network policies, CI, Jenkins delivery scripts.
- Private Annotation lab with a 12-case pilot, source excerpts, six-dimension labels, teammate review, audit history and training-format export. The 80-case draft bank is explicitly unlabeled; [start the review workflow](docs/annotation-guide.md).

## Important completion status

The [user-reviewed scorer snapshot](data/training/scorer-natural-v4-reviewed/README.txt) now passes the [PDF-based training preflight](docs/training-requirements.md): 672 train / 156 validation / 144 hand-checked test examples. Jibran and Alishba jointly checked the test set; a review date is not required. Earlier per-split coverage/percentage thresholds are retained as quality diagnostics, not additional project requirements. No GPU training has run; known distribution limitations remain documented. This current status supersedes the older draft-freeze notes below.

AI draft scores are now available for all 162 natural proposals in the [scored review workbook](artifacts/Natural-Proposals-v4-Scored-Review.xlsx): 972 dimension labels, 7.7% deliberate abstention, with explicit case assumptions and citations. This is ready for label verification; human approval and evidence/distribution gaps still prevent a final training freeze. Your edited original curation workbook is preserved.

Dataset freeze is pending: the balanced v3 bank has a measured title-pattern shortcut (115/144 test labels predictable without evidence). The new [natural-proposal curation workbook](artifacts/Natural-Proposals-v4-Curation.xlsx) and [source-pool card](data/curation/natural-proposals-v4/README.txt) contain 162 external proposal candidates and 972 **unlabeled** tasks. They preserve source wording and connected source groups; they do not establish a corrected label distribution or training readiness. Complete case design, evidence-backed labels and the final audit before training.

The default scorer is an explicitly labeled, **uncalibrated computed baseline**. It abstains on differentiation and risk instead of inventing judgments. Configure a hosted model, or train and activate the local scorer, for complete model-backed assessments. No fine-tuning, human review, model accuracy or grading compliance is claimed merely because scripts exist.

The first deployed version passed 61 backend tests, 2 component tests and 12 real browser workflows, including a three-source refresh with repeated budget approvals. Saved [verification receipts](docs/validation/README.md) and [interface screenshots](docs/screenshots/README.md) document the result. The application is running locally at http://localhost:8088.

Completed measurements include reviewed retrieval/scorer data, actual QLoRA, the frozen three-model comparison and verdict calibration. Both authorized post-merge reviews, the real conflict and current Discover/Validate browser acceptance are recorded. Functional completion does not establish score accuracy. Student hours/signatures and grader access remain; see [docs/status.md](docs/status.md).

The [eight-page report draft](docs/report.pdf) and [captioned screenshot appendix](docs/screenshot-appendix.pdf) are assembled from existing evidence, with missing experiments explicitly marked. Edit `docs/report-source.json` and regenerate with `python -m scripts.build_report` after installing `requirements-report.txt`.

## Quick local start

Requires Python 3.12+ and Node 24. Container builds use a digest-pinned Python 3.12 image.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-dev.txt
cd ui
npm ci
npm run build
cd ..
.\.venv\Scripts\python -m scripts.manage init
.\.venv\Scripts\python -m scripts.local
```

Open http://localhost:8000 and create an account. The snapshot imports on the first start. No paid model or public API key is needed for baseline mode. SQLite is for single-process local development; distributed deployment uses PostgreSQL.

The ignored `.env` receives random local secrets. Never commit it. `.env.example` contains names only. An existing `.env` is preserved. Settings are loaded by `scripts.local`; plain `uvicorn` requires settings to already be exported.

For a realistic first run, use title `Python debugging assistant`, description `A focused traceback explanation tool for students learning Python`, niche `python debugging`, estimated effort `20` hours. Baseline mode may abstain even with many records because quantity does not establish differentiation or safety.

## Docker Compose

```powershell
python -m scripts.manage init
python -m scripts.manage build
docker compose up -d
```

Open http://localhost:8080. Compose runs the actual service graph, PostgreSQL, and Redis. It does not enforce Kubernetes NetworkPolicy. Optional collection:

```powershell
docker compose --profile jobs run --rm collector
```

## Kubernetes

The reviewed scorer has a separate offline deployment. After the existing local registry/cluster are ready,
run `python -m scripts.model_runtime install --tag <12-to-40-character-source-commit-SHA>` with verified merged
weights in the ignored `data/models/scorer-natural-v4-merged` directory. The command publishes an authenticated
registry weight image outside Git, verifies/imports it into a PVC, and starts the offline model service.
Run `python -m scripts.model_runtime activate` only after checking scoring through M5; this selects the local
scorer and configured hosted fallback. It passes selected local fallback credentials to Kubernetes Secrets
without printing them. Jenkins builds/pushes the serving image and includes the model in release/rollback
once its deployment exists. Initial model provisioning is optional; baseline installs remain in feature mode.

Requires Docker, kubectl and k3d. The commands create an isolated cluster and leave the existing default kubeconfig untouched.

```powershell
k3d cluster create verdictops --servers 1 --agents 0 --api-port 6552 -p "8088:80@loadbalancer" --wait --kubeconfig-update-default=false
python -m scripts.manage build
python -m scripts.manage deploy
python -m scripts.manage status
python -m scripts.manage network-test
```

Open http://localhost:8088. `manage deploy` writes an ignored `.secrets/kubeconfig.yaml`, imports module images, applies generated local Secrets through stdin, deploys services, and schedules ingestion/evaluation. It never prints credentials or passes secrets in process arguments.

The first semantic index is built before the KB becomes ready and may take several minutes. The measured indexing footprint was about 480 MiB with batch size 16; the KB requests 512 MiB and permits two CPU cores with a 1 GiB memory limit. The startup allowance covers cold indexing. Other service defaults still need workload-specific load measurements.

For repeatable releases use a commit SHA with `--tag <sha>` on both build and deploy. `dev` is a local development tag. Keep production model/API secrets in your delivery system, rather than copying local `.env` to a shared cluster. Resource defaults are starting values; record measurements before claiming tuned requests and limits.

Rules live in `config/verdict.json` and mount into M11 from `verdict-config`. After changing the ConfigMap, restart M11 because Kubernetes subPath mounts do not refresh in place.

## Model configuration

Set `MODEL_MODE=hosted`, `HOSTED_API_KEY`, and `HOSTED_MODEL` in `.env` for local mode. `HOSTED_BASE_URL` defaults to an OpenAI-compatible chat endpoint. API calls occur only through M5. Set the provider's actual input/output prices using `TOKEN_PRICE_INPUT_PER_MILLION` and `TOKEN_PRICE_OUTPUT_PER_MILLION`; the example values are accounting assumptions, not a current price quotation.

Kubernetes defaults remain baseline mode until its ConfigMap and Secret are updated and affected Deployments restarted. A local `.env` change alone does not change a running cluster. No provider calls are needed in automated tests.

Configured hosted/local modes also enable M8's single-round Discover debate: proposals, citation-checked objections and a final keep/revise/drop decision. A drop requires a critic-supported objection; survivors enter ordinary validation. Model stages retry once with fixed server-owned validation feedback; completed stages are reused within the same run after approval. M5 permits at most three provider attempts and60s cumulative short-quota waiting. Real browser acceptance passed on the deployed model, including history, generated-idea prefill and trace; see artifacts/discover-browser-followup-v2/acceptance-summary.json. This establishes functional execution, not scorer accuracy.

For local model serving, see [jobs/finetune/README.md](jobs/finetune/README.md). Local mode requires a separately deployed model runtime and the corresponding internal network permission. Model weights belong in a release/registry or model volume, never ordinary Git.

The [GPU dataset bundle](artifacts/gpu-training-bundle.zip) packages 624 AI-labeled drafts (528 train / 96 held-out), real source excerpts, a review sheet and a Colab notebook. Human-check count remains zero; complete the documented reviews before training. The token audit and coverage limitations are in `data/training/scorer-v2/manifest.json`.

## Tests and evaluation

Start dataset review with the **[balanced v3 workbook](artifacts/Scorer-Balanced-v3-Review.xlsx)**: **1,152 AI draft rows**, split **864 train / 144 validation / 144 final test**, from 192 hypothetical scenarios across 24 public research families. Every dimension in each split covers 0–5; abstentions are 12.5%, with no class over 35%. The **[GPU handoff](artifacts/scorer-balanced-v3-gpu.zip)** includes data, guarded training code and a Colab notebook. Use a 3,072-token budget. Public excerpts are real; scopes/profiles/scores are counterfactual AI judgments, and high competition-room labels are explicitly bounded inventory exercises rather than global market claims. **Human checks remain zero**; the trainer refuses unreviewed drafts. Start with the workbook's **Start here**, **Coverage**, **Labels/Evidence**, and **Final test queue**. See [the dataset card and review commands](data/training/scorer-balanced-v3/README.txt). The [audited pilot](artifacts/YC-Pilot-Audited-Review.xlsx), original pilot and older HN bank remain historical artifacts and are not mixed into this bank.

```powershell
python -m pytest -q
python -m ruff check app jobs scripts tests
python -m mypy
python -m jobs.evaluate --gate
python -m scripts.validate_manifests
cd ui
npm test -- --maxWorkers=1
npm run build
npm audit --audit-level=high
```

Reproducible backend verification:

```powershell
docker build --target test -t verdictops-tests:dev .
docker run --rm verdictops-tests:dev
```

Run `python -m scripts.smoke --url http://localhost:8088` against a deployed system. It creates its own test account. Replay the rules from a stored validation with `python -m jobs.replay <run_id>` against the same database.

The 20-query initial lexical baseline achieved **Recall@5 0.90 / MRR 0.7375**. Queries and relevance labels are AI-authored and await human review. Semantic and lexical results must be reported separately; `jobs.evaluate` runs the backend selected by the current environment. The initial CI quality target is 0.75, not a fabricated measurement.

## Repository structure

```text
app/                    Shared schemas, repositories, services and role-specific APIs
services/<module>/      One Dockerfile per deployable module
ui/                     React/TypeScript application
jobs/                   Collection, snapshots, evaluation, replay and fine-tuning
schemas/                Generated JSON Schema contracts
rubrics/ config/        Versioned rubrics, weights, thresholds, base-image digests
data/snapshots/         Compressed, attributable public-data snapshot
eval/                   Retrieval labels, baseline and separate verdict label set
k8s/                    Deployments, Services, storage, jobs, ingress and policies
scripts/                Generation, local startup, build, deployment and verification
docs/                   Decisions, AI log, implementation status and submission checklist
```

M1 UI/gateway; M2 profile/database/cache; M3 orchestrator; M4 scouts; M5 tools; M6 KB; M6i ingestion; M7 analyst; M8 ideation; M9 validators; M10 scorer; M10t training; M11 verdict; M12 critic; M13 operations; M14 platform. Services reuse implementation libraries while exposing separate role endpoints and container identities.

## Delivery and collaboration

GitHub Actions checks the backend, interface, retrieval baseline, image build/scan and manifest structure. The private local Jenkins service at http://localhost:8090 uses a separate agent, read-only repository access, an authenticated registry, and namespace-scoped deployment credentials. It builds commit-SHA images, scans, pushes, rolls out, smoke-tests, and restores previous images on failure. The nightly path ingests a bounded public-source sample and evaluates the actual cluster KB. See [setup, access and operating instructions](docs/ci-cd.md).

`main` is protected with required backend, frontend and container checks. At the user's request, review approval is not a merge condition; feature PRs auto-merge after green checks. Genuine teammate reviews remain separately recorded academic evidence. Jenkins tracks main with normal release and nightly gates; full delivery40 passed on main0a7ff42. Schema-changing releases need an explicit migration/rollback strategy. See [status](docs/status.md) for scoped evidence and manual submission items.

## Sources and limitations

Collection uses official APIs, a clear User-Agent, per-host pacing, caching, retry/backoff, robots checks and HTML/text sanitisation. The source adapter records only selected public content and URLs, not account profiles or credentials. Stack Exchange returns a JSON `no_method`/404 error inside HTTP 400 for its absent robots route; this exact case is treated as a missing file, while other verification errors stop collection.

An explicit evidence refresh uses a cache scoped to its run. It retrieves current source responses once, then reuses successful requests when resuming after a budget approval. Ordinary scheduled fetching can use the shared TTL cache. Signed-in API quotas are scoped to the account so users behind the same gateway do not consume one shared quota; authentication has its own limit.

Stack Exchange is the third accessible public source in this implementation rather than Reddit/Product Hunt, which require access arrangements. This is an architecture/source choice to disclose in the report. Q&A questions are candidate problem evidence, not automatically proof of market demand. The corpus is biased toward Python and developer tools. Independent-source identity is conservative but not a complete syndicated-content/entity resolution system.

The critic currently verifies exact excerpts and citation validity. It does not establish the truth of arbitrary paraphrases. Discover baseline proposals are evidence-derived templates; configured model mode uses a bounded debate whose actual quality still needs evaluation. Plain replay reproduces the deterministic verdict from recorded scorer/tool outputs, rather than rerunning every workflow transition. See the status checklist before submission.

Report interpretation: score percentages measure agreement with frozen reviewed references, not independently established correctness. The [screenshot coverage index](docs/screenshot-coverage.md) maps all22 requested categories to the56-page appendix, including evidence provenance and historical scopes.
