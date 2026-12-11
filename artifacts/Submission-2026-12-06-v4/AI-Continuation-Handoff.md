# Verified report-audit publication

{
  "observed_at_Asia_Karachi": "2026-12-06T19:51:24.156364+05:00",
  "repository": "https://github.com/Jibran3134/verdict-ops",
  "main_commit": "abb8c0a86050c188ddc90dffa603adc2cdcafc30",
  "main_required_checks": "SUCCESS",
  "main_required_checks_run": 47843763643,
  "required_checks": [
    "backend",
    "frontend",
    "containers"
  ],
  "jenkins_delivery": {
    "number": 42,
    "result": "SUCCESS",
    "revision": "abb8c0a86050c188ddc90dffa603adc2cdcafc30",
    "stages": [
      {
        "name": "Checkout",
        "status": "SUCCESS"
      },
      {
        "name": "Backend and retrieval gate",
        "status": "SUCCESS"
      },
      {
        "name": "Frontend",
        "status": "SUCCESS"
      },
      {
        "name": "Build module images",
        "status": "SUCCESS"
      },
      {
        "name": "Image vulnerability gate",
        "status": "SUCCESS"
      },
      {
        "name": "Push immutable images",
        "status": "SUCCESS"
      },
      {
        "name": "Deploy and smoke test",
        "status": "SUCCESS"
      },
      {
        "name": "Nightly ingestion and live evaluation",
        "status": "NOT_EXECUTED"
      },
      {
        "name": "Declarative: Post Actions",
        "status": "SUCCESS"
      }
    ]
  },
  "scope": "Verified CI/delivery checkpoint; model accuracy and browser acceptance remain separate",
  "revision_scope": "Report reference-agreement interpretation and screenshot completeness audit; no labels/predictions/weights changed",
  "report_pages": 10,
  "appendix_pages": 56,
  "covered_screenshot_categories": 22,
  "screenshot_audit": "validation/screenshot-appendix-audit.json",
  "current_delivery_evidence": "Measured-Evidence/report-audit-delivery",
  "remaining_manual": [
    "Actual student hours/signatures",
    "Private grader repository access"
  ]
}

The publication and v4 packaging below are completed. Earlier active instructions are historical. Frozen data and prediction outputs remain unchanged.

# Report/reference clarification and screenshot audit

User requested report update and appendix completeness check. Report now separates reviewed-reference agreement, coverage, valid abstention, technical output failures and score-reason consistency. Frozen labels, predictions and prior packages unchanged. Stale quota-blocked summary removed. Report10pages/appendix56pages; all22 screenshot categories mapped in docs/screenshot-coverage.md and verified in docs/validation/screenshot-appendix-audit.json. Fresh inventory18 Running/Ready pods and18 ready workloads; historical Jobs retained. Some screenshots are labelled API/command/saved-result records, not service web UI. Publish under Jibran M14, verify protected main CI/full Jenkins, create new v4 package without replacing v3. Manual hours/signatures/graderaccess still outstanding.

# Current completed Discover follow-up

Run run_1c9e9e35a195284d5448 passed all4 real browser scenarios and returned 3 ideas on main0a7ff42 (CI47823809809/Jenkins40 SUCCESS). See artifacts/discover-browser-followup-v2/acceptance-summary.json and full receipt. PR62/65 are Alishba-assigned AI-assisted M5/M8 repairs. This report/evidence publication is Jibran M1/M14. Publish via protected PR and verify resulting main CI/full delivery before assembling a NEW v3 ZIP. Older pending/quota-blocked instructions below are historical. Preserve all older packages. Only student hours/signatures and private grader access remain manual; no scorer improvement claimed.

# VerdictOps: complete continuation handoff

## Current remaining-work outcome: 7 December 2026

- Network defect repaired in PR57, main7dfebac, main CI47763634918 passed.
  Internal ideation->tools/ready returned200; direct ideation internet remained
  blocked. Both NetworkPolicy sides, generator and2 regression tests are fixed.
- Required real conflict completed through issue58, intermediate PR59, final
  protected-main PR60. Main3369f656ff0b22a250226373719c196de8fbcec4 passed
  CI47766495409 and Jenkins36 SUCCESS. Actual conflicting/resolved Git/PR
  observations, two-parent resolutionb1494b6 and screenshots are preserved.
  Both exercise branches are Jibran-authored with disclosed AI assistance.
- Both actual human findings are natively recorded after explicit authorization:
  Jibran PR51 review6216619263; Alishba PR57 review6217910646. The latter finding
  was relayed by Jibran and the post explicitly discloses that relay. Both are
  COMMENTED/post-merge, not pre-merge approvals; no independent timing/test
  execution, signatures or hours are invented. Full receipts in docs/validation/.
- User confirmed registered names/rolls Muhammad Jibran/i24-3134 and Alishba
  Nasir/i24-3176. User will add signatures later. Hours were not provided and
  remain blank. docs/contribution-source.json + build_contribution_sheet.py
  produce a one-page unsigned declaration with actual GitHub PR records through60.
- Current Discover browser acceptance remains UNVERIFIED, external quota blocked.
  Three real failed attempts retained in artifacts/discover-browser-followup-v1/:
  c17f4b3d46fabe217fde missing route0cost;7a3d5365068cbc477241 completed
  ideator/skeptic then daily quota at gap_analyst (.0019619USD,10851tokens);
  68ccd58bfac2f9684a5b daily quota at ideator (0model output billed).
  Last provider response: gpt-oss-20b daily limit200000, used197190, request5814,
  retry-after21m37s for ONE request. A whole new multi-stage run needs more
  headroom. Do not keep sending new runs at exhausted quota or claim success.
- CACHE CORRECTION: discovery fingerprint includes run_id. Approval resumption
  within that run reuses completed stages; NEW submissions do not reuse them.
  Earlier cross-run reuse assumption was wrong and is explicitly corrected in
  the failure summary/AI log. Do not tamper with DB statuses or seed fake outputs.
- New browser helper supports synthetic account creation and optional ignored
  owner storage; --resume requires original owner session and same active run.
  --retry-of documents an earlier diagnosed failure but creates a NEW run.
  It is not existing-run recovery. Await sufficient Groq capacity for the entire
  workflow before running. No browser process currently active at this entry.
- All raw failures remain in ignored runtime backups. Publication copies mask
  only provider organization identifiers in error messages; costs/IDs/responses/
  failure counts remain intact and hashes are recorded. No keys or weights.
- Refreshed report is10pages, selected appendix49pages, declaration1page. The
  report honestly distinguishes completed coding/collaboration from quota-blocked
  live Discover verification. No new training, labels, thresholds or accuracy gains.
  Current scorer verdict agreement remains5/12=41.7%, unchanged by calibration.
- Publish this completed follow-up documentation/utility under Jibran's M1/M14
  ownership; keep required checks and resulting main CI/delivery green. The live
  acceptance task must stay open until real results exist. Preserve both earlier
  submission versions and create artifacts/Submission-2026-12-06-v2/ plus a new
  versioned ZIP. Student actual hours/signatures and private grader access remain
  manual items; no automatic signature or invented access confirmation.

## Verified Jenkins checkout recovery and package assembly

Jenkins31 failed a full-history GitHub SSH fetch before tests/deployment. The
matching bootstrap/live SCM configuration now fetches only the main tip at
depth1, no tags, with a10-minute timeout and honored main-only refspec. No test,
scan, protection or credential was relaxed. Recovery build32 SUCCESS delivered
9b26f87, and its console confirmed --depth=1. Receipt:
`artifacts/jenkins-report-refresh-20261207/checkout-recovery.json`.

The new local package now EXISTS: root `artifacts/Submission-2026-12-06/` and
`artifacts/VerdictOps-Submission-2026-12-06.zip`, initially91 files, report10pages,
appendix45pages. CRC/byte hashes and old deadline hashes passed. Its initial
PUBLICATION.json still marks evidence follow-up pending; refresh it and its file
manifest/archive after this branch is merged and main checks are verified.
Follow-up branch `docs/required-screenshot-evidence` now includes both required
captures and the small M14 checkout reliability fix, separately committed.
CLI API calls worked with GODEBUG=http2client=0. Large Git evidence upload finally
succeeded with per-command HTTP1, postBuffer50MiB, pack.window0, compression0.
Private header-only trace stays in root .secrets and MUST NOT enter Git/package.

## Required screenshot evidence update: 7 December 2026

PR55 merged as9b26f87c02763eb791b2cb98a261051401961876; resulting main
CI47755325350 passed. Follow-up branch `docs/required-screenshot-evidence` adds
nine assignment-requested captures, making45 selected appendix pages; report
remains ten pages. Source screenshots/JSON/HTML/manifest are under
`docs/screenshots/required-evidence/20261207-102151/`.

GitHub branch protection, PR54 required checks, actual green Actions47752850594
and actual failed Actions47522716715 are authenticated API responses rendered
locally. They are NOT GitHub web-UI screenshots. Drift/dashboard, retrieval,
frozen model comparison and historical rollout/rollback receipts are likewise
rendered actual saved outputs, not new experiments. The merge-conflict PR
screenshot is still absent and must reflect genuine work, never fabricated.
The report/appendix retain all original scope labels. Verify this follow-up PR
and resulting main checks before final local packaging.

## Refreshed report and delivery checkpoint: 7 December 2026

- Jenkins28 SUCCESS delivered c4f1370. Jenkins29 failed the GitHub SSH fetch before
  stages (early EOF). Automatic successor30 SUCCESS delivered c516862, including
  all module image scans and smoke. No protection was bypassed. Raw receipts:
  `artifacts/jenkins-report-refresh-20261207/`. Its 4.20s smoke is not a new
  inference benchmark. Actual Jenkins28/29/30 UI screenshots are under
  `docs/screenshots/delivery/` with observed API results/manifests.
- `docs/report-source.json` and regenerated `docs/report.pdf` now contain ten
  sections on exactly ten pages, including an architecture figure, frozen scorer
  comparison, all tuning/held-out before/after matrices, false-GO counts,
  unchanged selected rules, browser failures/recovery and honest remaining gaps.
- `docs/screenshot-appendix.pdf` contains36 selected evidence pages. Raw captures
  are indexed in `docs/screenshots/README.md`; excluded practice annotation
  screenshots remain historical but are not selected for this appendix.
- Report builder now dates footers from source metadata and accepts an explicit
  screenshot whitelist. Required matrices/text, page count/bounds, actual result
  hashes and preservation of the old deadline PDF/ZIP were checked. Ruff passed.
- Publication branch: `docs/final-evidence-refresh`. Verify its PR/main checks.
  New hand-in destination is root `artifacts/Submission-2026-12-06/` with separate
  `artifacts/VerdictOps-Submission-2026-12-06.zip`. Check existence and final
  manifest after packaging; do not infer successful packaging from this plan.
- Preserve `artifacts/Submission-2026-12-06/` and `artifacts/i243134_i243176_C.zip`.
  Never overwrite, sign or invent student contribution entries. New package uses
  the previous contribution sheet unchanged, with a reminder to verify genuine
  entries/signatures and private instructor access.
- Remaining functional evidence: current model-mode Discover browser acceptance,
  beyond earlier API and baseline screenshots. Remaining academic items: genuine
  teammate reviews/conflict evidence, student signatures and instructor access.
  No extra scorer fitting or retuning on evaluated verdict labels is required.

Snapshot prepared **6 December 2026, approximately 23:50 Asia/Karachi**.
This is a continuation brief for another AI with access to the same laptop/repository.
Live CI, Jenkins and cluster states can change after this snapshot: recheck them.

## Browser Validate continuation completed: 7 December 2026

This supersedes the unfinished Validate browser step below. Draft PR52 contains
this work; verify its latest readiness, merge and CI state from GitHub.

- Actual successful receipt: `docs/validation/model-browser-20261207-095422.json`;
  concise result: `docs/validation/model-browser-summary-20261207.json`.
- Existing Validate `run_082fe11d794d2f74efdb` and what-if version two
  `run_26d94eb075a85a21dd93` both completed with INSUFFICIENT_EVIDENCE.
  The first has five null scores and differentiation0; version two has all six
  null scores. Local failures and hosted fallback remain visible in traces.
  Version two reports 51748 tokens and $0.00610621 model cost.
- Verified actual browser source-excerpt challenge, version-two preservation,
  history, six dimension objects and trace/metrics. These are functional checks,
  not satisfactory scorer quality or a new Discover browser acceptance.
- Initial polling encountered HTTP502 during Jenkins28's automatic rollout.
  Preserve failed receipt `model-browser-20261207-094336.json` and screenshots.
  Both persisted runs completed. The continuation reused those exact IDs and
  submitted no new model work. Reopen wait0s is not fresh inference latency.
- The harness now resumes an already-started what-if instead of creating another
  version when resuming a partial receipt. Actual continuation and Ruff passed.
- Screenshots: `docs/screenshots/model-acceptance/20261207-094336/` and
  `docs/screenshots/model-acceptance/20261207-095422/`.
- Calibration PR54 merged c4f1370437f316f4280325c3a0a94709cf390af6;
  main CI47751411947 passed. Jenkins27 passed for cab1ccf; Jenkins28 is delivering
  c4f1370 and was still in Deploy/smoke at this entry. Recheck its final result.
- Remaining: updated final report/evidence package (preserve deadline ZIP),
  fresh Discover browser evidence if needed beyond existing API/baseline captures,
  actual teammate reviews/conflict demonstration, signatures and grader access.
  Do not repeat scorer training or tune on the evaluated verdict cases.

## Completed verdict calibration: 7 December 2026

This supersedes all pending-Colab/calibration instructions below. The user returned
`verdict-calibration-inference-v2-results.zip`, archive SHA256
`4beb65cf5c1f3da19016d83d96c0b7e21ffcf6094fe1df28ba780780e9d4937b`.
Its process exited zero, took 1301.77 seconds on Tesla T4 and completed all 144
expected IDs. Frozen input/adapter/base settings matched; raw final responses
were revalidated. No weights, training data or human labels were changed.

- Results: `artifacts/verdict-calibration-v1/` contains raw outputs/settings,
  import receipt, all 24 actual model-derived M11 inputs, selection trials,
  selected config, before/after confusion matrices, summary and per-case results.
- All 27 candidates tied at 6/12 tuning agreement. The original config won the
  declared minimum-change tie-break; do not change production thresholds.
- Held-out agreement stayed 5/12 (41.7%). Predictions: 10 INSUFFICIENT_EVIDENCE,
  2 NO-GO, no GO/PIVOT. Zero unsafe NO-GO-to-GO errors among four reference NO-GO
  cases does not demonstrate good discrimination because no GO was predicted.
- Strict valid outputs: 87/144 (62 numeric, 25 valid abstentions). Failures: 57,
  including 53 malformed abstentions with citations, three JSON errors and one
  unknown citation. Risk failed 23/24. Invalid outputs remain raw and become
  explicit unavailable assessments, never repaired gold scores.
- `eval/verdict_labels.json` now includes ONLY the 12 held-out model-derived
  inputs. CI can reproduce this matrix; tuning rows stay out of that file.
- Calibration is a completed experiment with poor quality, not a claimed
  improvement or full live acceptance. These are verdict agreement metrics,
  not the frozen scorer's within-one test accuracy. Do not retune on these
  evaluation labels, silently strip citations to improve the frozen result,
  retrain, or repeat the Colab run without a justified new task.
- Preparation PR53 merged as `cab1ccffd830a2d1e68388ffff5c08229c5a43ac`;
  required main CI47738598339 passed. This results publication is on branch
  `eval/measured-verdict-calibration`; check its PR/CI for current status.
- NEXT: finish the real browser acceptance on draft PR52, preserving actual
  outcomes and addressing only demonstrated functional problems. Then update
  the final report and evidence package without overwriting the deadline ZIP.
  Real teammate reviews, deliberate conflict evidence, signatures and grader
  access remain human/academic items; never fabricate them. Refer to the older
  full handoff for exact environment and acceptance-resume commands.

## Latest verdict review continuation: 7 December 2026

This section supersedes any later statement that verdict review is still pending.

- The user completed `artifacts/Verdict-Calibration-Review.xlsx`. Its SHA256 is
  `1516f0c767df262dce317ec329ba03043f579ac8ffb4d445bd1b5a813761a7b5`.
  Preserve this workbook; never regenerate it. Import accepted 24 cases, excluded
  2, with 12 tuning and 12 evaluation cases separated by all 12 idea families.
  Labels: 6 INSUFFICIENT_EVIDENCE, 9 NO-GO, 5 GO, 4 PIVOT. Human reasons are
  reference judgments, never measured model predictions.
- Canonical bank: `data/evaluation/verdict-reviewed-v1/`. Thirty-five web excerpts
  and 29 historical snapshot excerpts are usable. Five unavailable/challenge/
  generic-redirect sources were omitted explicitly. Raw bodies remain ignored.
  The Docker browser tutorial already contains simulated terminals; preserve the
  reviewed GO label but do not claim that feature establishes uniqueness.
- Prepared branch `feat/reviewed-verdict-calibration` has separately attributed
  Alishba inference code and Jibran verdict workflow/data commits. Verify its PR
  and CI status from GitHub. No calibration measurements have been made yet.
- NEXT USER ACTION: open `artifacts/Verdict-Calibration-Inference-v2.ipynb` in
  Colab, select a T4 GPU, upload the local
  `data/runtime/verdict-calibration-inference-v2.zip`, run its three code cells,
  and return `verdict-calibration-inference-v2-results.zip`.
  Colab connection was unavailable; manual execution is intentional.
- This is inference only: 144 dimension prompts for 24 cases using the existing
  adapter. No retraining, no Groq key, no human verdicts/reasons uploaded.
  Input SHA256: `0210a7b49481b6c4e0ba6254de9587746053ceffc0b2b2ae2116d91f4cb92f35`.
  Adapter SHA256: `b2e7f985d64ae3a66d2243f6ddc62b76c1b3b3765a3dfa475651193bcb7cb4a5`.
  Pinned base revision: `989aa7980e4cf806f80c7fef2b1adb7bc71aa306`.
  Prompts are audited at 4096 inference tokens, without truncation; old training
  budget stays 2560. GPU FP16 differs from CPU FP32 deployment arithmetic.
- On returned results, verify process status, input/settings hashes, all 144 IDs,
  and raw failure records. Preserve partial outputs if interrupted. Then run:
  `python -m jobs.calibrate_verdict data/evaluation/verdict-reviewed-v1 <predictions.jsonl> --contexts data/evaluation/verdict-reviewed-v1/verdict-calibration-inference-v2/case-contexts.json --output data/runtime/verdict-calibration-measured-v1`.
  Selection uses tuning families only and keeps mandatory gate order fixed.
  Evaluation families are scored only after selection. Preserve disagreements,
  invalid outputs and reference-bias limitations; do not change labels/gates to
  force agreement. `eval/verdict_labels.json` remains empty until actual model
  inputs exist. No new accuracy or completed calibration can be claimed yet.
- Nineteen focused tests, Ruff, notebook cell compilation and ZIP/hash checks
  passed. Workbook, frozen scorer annotations and adapter hashes stayed intact.
  Existing frozen scorer test measurements, draft PR52 browser acceptance and
  deadline submission package are separate and remain as described below.

## Latest continuation: 7 December 2026 (supersedes the old immediate status)

- PR48 (Jibran) fixed the 90-second baseline-only delivery smoke: bounded model
  wait1200s, test allowance100k tokens/100steps, actual completion/six scores/trace
  still required. Ten smoke/delivery tests passed. Merged main146b1bf.
- PR49 (Alishba) supplied36 explicitly hypothetical worked rubric examples.
  Anchors/v1 meanings, runtime prompt and frozen datasets stayed unchanged.
  Merged c59b8d0; resulting main CI47689491349 passed.
- Jenkins23 succeeded with model-inclusive rollout. Its fresh validation took
  188.94s, returned INSUFFICIENT_EVIDENCE with five null scores and one hosted
  competition1.0. That competition reason incorrectly treated Q&A as competition:
  functional delivery is not scoring-quality acceptance.
- Jenkins24 succeeded but reused the cached verdict (6.23s). Do not call it fresh
  model inference. Actual receipts: `artifacts/jenkins-trained-model-delivery/`.
- Real trace diagnosis found CPU prompt2318tokens produced only22tokens at91.436s
  and1token at91.377s. Both hit max_time90 and returned incomplete JSON.
  `artifacts/scorer-cpu-generation-diagnosis-v1.json` preserves this without new
  inference. Groq daily allowance was also nearly exhausted (~198k/200k), causing
  HTTP429 fallback failures. Do not confuse those with intrinsic model accuracy.
- PR50 (Alishba) increased generation180s / local HTTP200s / model RPC240s /
  group1500s / validators1560s. Existing23serving/hosted tests passed. Merged
  ecda22499b103dd489ae96773b4a7dc93f688747; main CI47690968070 passed.
- PR51 (Alishba) fixed strict score schema accidentally applied to hosted M8
  ideation/debate. A scorer schema now requires explicit dimension or a trusted
  leading system instruction; quoted source text cannot select it. New regression
  tests failed before and all26serving/discovery tests passed after. Merged
  **160f0f261e3b947a4dc1641c146d762b5f02b4cf**; main CI47691265808 passed.
- **Jenkins25 is verified SUCCESS on160f0f2**, including both serving fixes, all
  image gates, pushes, model rollout and smoke. Queue was empty afterwards.
- To avoid pre-fix cache reuse, current ConfigMap MODEL_VERSION was updated to
  **scorer-natural-v4-reviewed-serving-v3** and only orchestrator/ideation were
  restarted successfully. Weights/data unchanged. Receipt:
  `artifacts/model-inference-activation-v3.json`. The corresponding helper default
  change is now pushed on Jibran's acceptance branch (draft PR52).
- Fresh browser acceptance was STARTED (see stopped status below): run_id
  **run_082fe11d794d2f74efdb**. Script
  `data/runtime/trained-acceptance/scripts/browser_model_check.py`; execute from
  that worktree with root venv and `PYTHONPATH` pointing at root browser-deps.
  It tests profile, Validate, exact-source challenge, what-if2, history and traces;
  saves screenshots/receipts in that worktree and session cookies ONLY in its
  ignored `.secrets`. The initial pages<=30 guard stopped at a40page proposal.
  The corrected finite envelope is cost<=0.20/tokens<=120k/steps<=160/pages<=80.
  It does NOT yet test fresh Discover; no full browser success is claimed.
  Preserve its run ID and receipts; do not blindly resubmit.
- New Jibran worktree `data/runtime/trained-acceptance`, branch
  `test/trained-browser-evidence`, starts from160f0f2. Helper change, browser
  script and verified screenshots/receipts are pushed as Jibran commits
  76fbe55/4edd9c7/c07d478 in draft PR52:
  https://github.com/Jibran3134/verdict-ops/pull/52 . Finish actual browser
  acceptance before marking it ready and enabling normal check-gated auto-merge.
  Other worktrees
  now include `data/runtime/cpu-serving-fix` (PR50) and the retrieval worktree is
  on `fix/ideation-response-contract` (PR51), not its old retrieval branch.
- New actual screenshots: `docs/screenshots/platform/20261207-001001/` has6
  explicitly labeled command-output captures and raw JSON/HTML; public GitHub
  HTTPS request failed from verdict pod and succeeded200 from tools. New actual
  Jenkins/entry set `docs/screenshots/submission/20261207-001935/` has7captures,
  now including failed22/rollback and green23; representative images inspected.
  Reproducer `scripts/capture_submission_screenshots.py` locally adds22/23.
- **Required human verdict review is now prepared and pending**, unlike the old
  section19: `artifacts/Verdict-Calibration-Review.xlsx` and
  `eval/verdict-review-draft-v1.json`. Twelve AI draft cases / six families,
  six tuning +six evaluation; all human verdicts BLANK. Source excerpts are real
  candidate context; profiles/effort are explicit hypotheses. IDs/families are new,
  nearest scorer titles are shown for human semantic-overlap checks. No claim of
  human review or calibration is made. The user was asked through an asynchronous
  question to fill Human verdict, Your reason and Case decision and confirm when
  saved. **Do not overwrite/regenerate this workbook: the user may be editing it.**
  This is separate from reviewed fine-tuning data and requires NO retraining or
  review dates. Import only after actual confirmation; rejected/overlapping cases
  need repair, not invented acceptance. No importer/calibration run exists yet.
- No GPU fitting, frozen final-test rerun or training-data changes occurred.

**Current browser stop/recovery status:** first receipt
`data/runtime/trained-acceptance/docs/validation/model-browser-20261207-003414.json`
is a preserved harness-cap failure at the application's real approval pause.
Resumed receipt003843 approved the first bounded proposal, then was interrupted
to correct resume bookkeeping. Its status was annotated interrupted; original
bytes are backed up in ignored runtime. Backend run ID is unchanged. The script
now tracks new submissions separately from resumed runs and can reload a finished
run through the UI. Two later escalated browser launch requests timed out in
automatic permission review, not a returned safety finding. The restricted
fallback could not read Playwright. A later restricted status read was blocked by
the sandbox proxy; do not disable proxy/ACL protection as a workaround.
There is currently **no browser process running**. The backend run may be waiting
or completed: query/resume rather than resubmit.

The user was asked asynchronously whether to run the command manually or authorize
another automatic launch. Await that answer for dependent browser work. Manual
resume in PowerShell:

```powershell
$env:PYTHONPATH='C:\Users\Jibran\Desktop\SCD Project\data\runtime\browser-deps'
Set-Location -LiteralPath 'C:\Users\Jibran\Desktop\SCD Project\data\runtime\trained-acceptance'
& 'C:\Users\Jibran\Desktop\SCD Project\.venv\Scripts\python.exe' -u -m scripts.browser_model_check --resume docs/validation/model-browser-20261207-003414.json
```

Build25's smoke was also a cached4.15s result; it proves release success, not fresh
decoding. The new inference version was applied AFTER25, so fresh browser
application verification remains pending.

Continue by collecting the current browser run result, diagnosing genuine errors,
and saving/publishing Jibran's evidence in purposeful commits/PR after checks.
Use real human verdict labels only once the pending review is returned. The
remaining original checklist still applies; the deadline ZIP stays untouched.

## 1. Start here: objective and immediate next action

The user wants the CS4032 Software Construction and Development project completed
according to **Project (1).pdf** and **Project_Guide.pdf**, with no unnecessary
development or repeated training. Continue implementation, verification, small
properly attributed commits, feature-branch pushes, PRs and automatic merges after
required checks. Keep screenshots and measured evidence for submission.

There was a temporary deadline pause. A submission ZIP was prepared, and the user
then explicitly said to resume remaining work. Publishing is authorized again.
The latest request is to create this detailed handoff. No new full application
browser acceptance was started while preparing this document.

**Immediate next action:** inspect the Jenkins build queued after security-fix
PR47, confirm it uses `cbf6153baf01327840b7a689a5154b002a398d1b` or a later
verified main commit, and get delivery green without bypassing any check. Then
verify the activated trained scorer through a complete fresh application/UI run.

Do **not** retrain, rebuild the dataset, repeat the frozen final-test experiment,
reimport already verified weights, or restart Colab as the first step.

## 2. Workspace, tools and services

- Workspace: `C:\Users\Jibran\Desktop\SCD Project`.
- OS/shell: Windows / PowerShell. User timezone: Asia/Karachi.
- Repository: <https://github.com/Jibran3134/verdict-ops> (private).
- Python virtual environment: `.venv\Scripts\python.exe`.
- Base Python: `C:\Python314\python.exe`.
- Docker Desktop, kubectl, k3d, Git and GitHub CLI are installed.
- The venv does **not** have pip. Base Python has pip; avoid recreating the venv.
- Base Python already imports ReportLab 5.1.0 and PyMuPDF (`fitz`).
- pypdf is in ignored `data/runtime/pdf-reader`; add that directory to
  `PYTHONPATH` when needed.
- Playwright 1.62.0 is installed in ignored `data/runtime/browser-deps`.
- Chrome: `C:\Program Files\Google\Chrome\Application\chrome.exe`.
- Application: <http://localhost:8088>.
- Jenkins: <http://localhost:8090/job/verdictops/>.
- Authenticated local image registry: `localhost:5055`.
- Kubernetes cluster: `verdictops`; namespace: `idea-validator`.

Docker containers observed running:

```text
verdictops-jenkins-agent
verdictops-jenkins
verdictops-registry
k3d-verdictops-serverlb
k3d-verdictops-server-0
```

The machine's **default kubectl context is stale** and points to an unavailable
port. Use `scripts.manage.kubectl`, which supplies the project's ignored
`.secrets/kubeconfig.yaml`, or explicitly supply that kubeconfig. Do not reset the
machine-wide context to repair this unnecessarily.

Example:

```powershell
.venv/Scripts/python.exe -c "from scripts.manage import kubectl; kubectl('-n','idea-validator','get','deployments')"
```

In the Codex environment, Docker/network/.git operations generally need normal
host access (`sandbox_permissions: require_escalated`). A sandbox-only Docker
permission error does not mean Docker is stopped. The actual project kubeconfig
works. Request escalation through the tool rather than asking the user again for
actions already authorized. Never print credentials.

## 3. User instructions that must persist

1. Follow the actual PDFs; do not invent extra assignment requirements.
2. Commit completed work in small conventional commits and push task branches.
3. Merge through PRs with automatic merging after `backend`, `frontend` and
   `containers` checks pass. **Do not ask for merge approval.**
4. Keep required checks, strict freshness, conversation resolution and protection
   against direct/force pushes. Fix failures; never bypass checks.
5. Verify checks on the resulting main commit as well as on the PR.
6. GitHub approval reviews were explicitly removed as a merge requirement at the
   user's request. Real teammate reviews remain an academic requirement; do not
   simulate them.
7. Use the assigned student's GitHub account and Git author for their development.
8. Keep actual screenshots as work proceeds and save them with captions/context.
9. Preserve workbooks, datasets, weights, failures and human evidence. Never invent
   human labels/reviews/signatures or experiment results.
10. Both students confirmed final scorer labels and final-test checks. Do not ask
    again for dates, individual review allocations or metadata the PDFs do not
    demand.
11. The user does not want repeated training on successive new datasets. No further
    fitting has been authorized as a necessary default next action.
12. User prefers manual Colab opening/running steps when these save tokens. No
    Colab work is currently necessary.
13. Another Codex session was explicitly confirmed to be editing the same root.
    Preserve it; work in isolated Git worktrees. Another AI continuation is not
    authorization to spawn additional agents automatically.

Read `AGENTS.md` and `docs/contributions.md`. Some historical paragraphs say no
GPU run/review occurred; these are superseded by later actual results and user
instructions. **Do not reset progress based on those stale paragraphs.**

## 4. Ownership and identity: exact workflow

| Work | Assigned identity |
| --- | --- |
| M1 UI/gateway; M2 profiles/persistence; M3 orchestration; M11 verdict; M13 AgenticOps; M14 platform/CI/CD | Jibran3134 |
| M4 scouts; M5 tools; M6/M6i KB/ingestion; M7 trends; M8 ideation; M9 validators; M10/M10t scoring/training; M12 critic | AlishbaNasir-eng |

Jibran's Git identity:

```text
Muhammad Jibran <muhammad.jibran.sqb@gmail.com>
```

Alishba's verified Git identity:

```text
AlishbaNasir-eng <353711503+AlishbaNasir-eng@users.noreply.github.com>
```

Both accounts authenticate; Alishba accepted collaborator invitation 348907525 and
has write/push access. Verify before each student's commit/push anyway. A login
and a Git commit author are separate settings. Do not change machine-wide Git
identity or rewrite history to manufacture contributions.

To avoid racing the other session's GitHub account switching, this work used an
ignored isolated CLI configuration: `.secrets/deployment-gh`. It already exists.
For each operation, select the intended account and bind its token to that command
process, without displaying it. Example for Alishba:

```powershell
$env:GH_CONFIG_DIR='C:\Users\Jibran\Desktop\SCD Project\.secrets\deployment-gh'
gh auth switch --hostname github.com --user AlishbaNasir-eng
$env:GH_TOKEN=gh auth token --hostname github.com --user AlishbaNasir-eng
gh api user --jq .login

git -C <task-worktree> -c user.name=AlishbaNasir-eng -c user.email=353711503+AlishbaNasir-eng@users.noreply.github.com commit -m 'feat(area): purposeful change'

git -C <task-worktree> -c credential.helper= -c 'credential.helper=!gh auth git-credential' -c credential.username=AlishbaNasir-eng -c credential.https://github.com.username=AlishbaNasir-eng push -u origin <task-branch>
```

Use Jibran's login/name/email for Jibran's work. The empty helper override and
**both** username overrides are necessary: Windows has a saved URL-specific
Jibran username which otherwise breaks Alishba pushes. Never echo `GH_TOKEN` or
use commands that dump environment variables. Keep different students' work in
separate commits/branches. If genuinely ambiguous shared development attribution
arises, clarify ownership rather than fabricating it.

Use `gh pr create --body-file <text-file>` for multiline descriptions, then
`gh pr merge <number> --auto --squash`. If freshness blocks merging, use
`gh pr update-branch <number>` and wait for required checks again. No force merge,
admin bypass, disabled checks or fake teammate approval.

## 5. Concurrent work, current branches and uncommitted files

At snapshot, root is **not main**:

```text
root                              fa3b847  fix/groq-structured-output
data/runtime/deployment-publish    7bf6450  feat/student-reviewed-retrieval
data/runtime/model-import-fix     b0dbb7d  fix/ui-runtime-security
data/runtime/natural-score-checkout db0e94d detached
data/runtime/scorer-serving-check   ad2c0f7 detached
```

The first two feature changes listed below have already merged; their worktrees
do not automatically move to main after merge. Fetch before selecting a new base.
Do not checkout/reset the shared root to synchronize it. A fresh worktree under
`data/runtime/` from `origin/main` is a safe default. Check `git worktree list`
first to avoid branch/path collisions.

The other session's earlier edits were:
`app/scoring.py`, `app/tools.py`, `jobs/finetune/predict_hosted.py`,
`tests/test_hosted_prediction.py`, `tests/test_model_serving.py` and new
`app/structured_output.py`. They were committed as `fa3b847` and merged by PR44.
Do not overwrite/revert them. The root may still be in use by that session.

Root status just before writing this document:

```text
 M artifacts/Natural-Proposals-v4-Curation.xlsx
 M artifacts/Natural-Proposals-v4-Scored-Review.xlsx
 M eval/retrieval_baseline.json
 M eval/retrieval_queries.json
?? artifacts/Retrieval-Queries-Review.xlsx
?? artifacts/Submission-2026-12-06/
?? artifacts/build_deadline_submission.py
?? artifacts/i243134_i243176_C.zip
?? artifacts/retrieval-review-acceptance.json
?? artifacts/retrieval-reviewed-evaluation.json
?? artifacts/retrieval-reviewed-live-evaluation.json
?? artifacts/scorer-kubernetes-smoke.json
?? docs/screenshots/submission/
?? eval/retrieval_baseline.ai-draft-v1.json
?? eval/retrieval_queries.ai-draft-v1.json
?? jobs/import_retrieval_review.py
?? scripts/capture_submission_screenshots.py
```

This handoff will also be new. Several retrieval files show as modified/untracked
only because the shared root predates their already-merged PR45. Compare to
`origin/main` before treating them as new work or committing duplicates.

**Never overwrite, regenerate, restore, stage or discard the two locally edited
Natural-Proposals workbooks.** Never run `git add .` in the shared root. The
deadline ZIP and submission folder are user deliverables: preserve them as-is.

## 6. Actual assignment requirements and acceptance criteria

Read the original PDFs locally. `Project (1).pdf` has 6 pages and
`Project_Guide.pdf` has 8. The following is a working checklist, not permission to
invent stricter course requirements.

### Application and modules

- Discover and Validate with U1-U10 UI flows: profile, approvals/clarification,
  progress, evidence, six scores, confidence, stability, challenge, what-if,
  history/comparison and insufficient-evidence state.
- M1-M14 separated into independently containerized service roles.
- M5 is the controlled public/API gateway, including robots/pacing/sanitization.
- KB at least 1,500 real cards across at least 3 sources; hybrid retrieval,
  reranking, filters and at least 20 handwritten retrieval evaluation queries.
- M8 bounded proposal/skeptic/critic/resolution workflow; no model may decide M11's
  final verdict.

### Scorer and evaluation

- Fine-tune a 1B-3B model using LoRA/QLoRA on a free GPU.
- At least 300 training examples and 60 hand-checked evaluation examples, with
  idea separation and six dimensions/score levels.
- Keep final test out of training and validation loss; separate verdict-label
  ideas from scorer training.
- Own offline model container with health/readiness and `/score`; merged weights
  outside Git, with registry/release handling and measured resource choices.
- Schema guards, bounded retry and logged hosted fallback.
- Compare base, fine-tuned and hosted model on the same checked cases: MAE,
  within-one share, JSON/schema/evidence validity, latency, cost, failure example.
- **No minimum 80%/90% scorer accuracy is specified.** Do not relabel or keep
  evaluating the final test to chase an invented target.

### Verdict requirements

- Six dimension rubric files, anchors 0-5, worked examples at each level.
- Deterministic evidence/feasibility/risk/duplicate gates, weighted thresholds,
  confidence, sensitivity, challenge adjustment and versioned what-if.
- Separate human verdict cases covering clear GO, NO-GO, borderline and thin
  evidence. Run the system, tune rules and report before/after confusion matrices
  and false-GO errors separately. Avoid overfitting.
- Human verdict labels/matrices are **still missing**. Do not fabricate them.

### AgenticOps and platform

- Traces, budgets, cache, replay/evaluation, coverage/drift and dashboard.
- Protected main, PR checks, real teammate review evidence and deliberate
  merge-conflict resolution evidence.
- At least 6 distinct multi-stage pinned/non-root container images with scans.
- Jenkins post-merge and nightly delivery/evaluation.
- Kubernetes persistent storage, probes, requests/limits, HPA, Secrets,
  ConfigMaps, policies, rollout and rollback evidence.
- The guide's teammate approval gate differs from the user's explicit no-review
  merge-gate preference. Preserve the user's protection configuration and disclose
  the academic deviation; real reviews must still actually occur.

### Submission (Project page 6)

1. GitHub link with grader access, source, Dockerfiles/workflows/Jenkinsfile/k8s,
   training data/scripts, rubrics/evaluation/README.
2. Report PDF <=10 pages excluding screenshots: summary/architecture **figure**,
   verdict rules/tuning matrices/worked example, KB/retrieval, fine-tuning/results/
   failure, AgenticOps, platform/resource measurement, limitations/next steps.
3. Captioned screenshots: protected main/PR checks/conflict; green+failed Actions
   and Jenkins; pods/rollout/rollback/NetworkPolicy; UI/profile/Discover/verdict/
   challenge/what-if2/INSUFFICIENT_EVIDENCE; trace/dashboard/drift; retrieval/model
   comparison.
4. AI-usage log and >=3 short ADRs.
5. Real signed two-member contribution table matching actual history.

Neither PDF specifies a ZIP filename convention. GCR instructions take precedence.
User renamed the prepared ZIP to `artifacts/i243134_i243176_C.zip`; do not infer the
two students' roll-number mapping from that filename without confirmation.

## 7. Architecture and implementation already present

| Role | Responsibility / major code |
| --- | --- |
| M1 | React UI/public API, `ui/`, `app/main.py` |
| M2 | Auth, profiles, PostgreSQL/SQLite persistence, Redis caching, `app/db.py` |
| M3 | Resumable workflow/checkpoints, `app/orchestrator.py` |
| M4 | Public source collection/scouts |
| M5 | Controlled HTTP/model access, `app/tools.py` |
| M6/M6i | Retrieval, embeddings, ingestion, `app/retrieval.py`, `app/embeddings.py`, jobs |
| M7 | Niche/coverage/trends |
| M8 | Bounded ideation/debate, `app/discovery.py` |
| M9/M10 | Four parallel scorer groups / atomic dimension scoring, `app/agents.py`, `app/scoring.py` |
| M10t | Data/export/train/predict/compare/merge, `jobs/finetune/` |
| M11 | Deterministic engine, `app/verdict.py`, `config/verdict.json` |
| M12 | Extractive citation/claim critic |
| M13 | Traces, budgets, cache/drift/replay, `app/agentops.py` and jobs |
| M14 | Docker/Compose/GitHub/Jenkins/Kubernetes, `scripts/`, `services/`, `k8s/` |

PostgreSQL persists production state; Redis supports caching. Portable local mode
uses SQLite and lexical hashed vectors. Deployed KB supports local BGE ONNX
semantic embeddings. M5 controls Internet egress; model runtime itself is offline.

Discover retrieves questions separately from products, can perform one bounded
topic-specific Stack Exchange search, proposes at most 3 ideas and runs one
skeptic/critic/resolution round. Drops require supported evidence. An identical
copy in a keep decision is accepted; a changed keep remains constrained.

Past integration fixes already implemented: busy model fast failure, nested
timeouts, actual token settlement, refunds on known rejected local503/hosted429,
bounded quota waits, exact citation IDs, separate hosted M8 routing and strict
Groq scorer structured output.

Do not recreate these fixes without reproducing a new failure.

## 8. Dataset: finalized, reviewed and already trained

Authoritative dataset:
`data/training/scorer-natural-v4-reviewed`.

| Property | Actual value |
| --- | --- |
| Ideas / dimension tasks | 162 / 972 |
| Train | 672 |
| Validation | 156 |
| Final test | 144 |
| Sources | YC, GitHub, Stack Exchange |
| Human review provenance | Explicit user confirmation; both students checked final-test cases |
| Original label author | Codex AI draft, subsequently reviewed |
| Dates | Null where not supplied; never invented |

Source wording is real; student profiles, scope, effort, resource availability and
safeguards include explicitly declared hypothetical case-design assumptions.
YC collection uses the unofficial yc-oss JSON mirror, preserving original URLs.
Related repositories/questions are context, not proven competitors or demand.

Hashes:

```text
annotations:
b81c9da34c272a669135849ee1ddd1c4ce902f17b34d76ffad2adb4e8c1c948b
validation export:
59513c929846009af7603d4cbebf9afb755602aceb40cb02ca88f045787f6f4d
test export:
a9019b7f3921b803ef0335cce6dc9773f2b411c907c02c54ff387e1a0e7a35c3
```

The project gate is `validate_project_three_way`; the older `validate_three_way`
adds optional stricter diagnostic thresholds. Preserve real citation, schema,
forbidden verdict-set and split-isolation checks, >=300 train / >=60 checked test.
Do not present optional score-per-split quotas as course requirements.

Historical pools/banks remain for provenance. V3 had a title/style shortcut:
115/144 test labels (79.86%) could be reproduced by a last-two-title-words lookup,
including all competition/differentiation labels; thin patterns predicted nulls.
Do not switch back to it or concatenate datasets without global regrouping.

Known v4 limitations remain: per-dimension coverage gaps, dominant classes,
hypothetical conditions and modest natural proposal coverage. They do not justify
fabricated score balance. The user considers the final dataset reviewed/finalized.

## 9. Executed GPU training: exact facts

Model: `Qwen/Qwen2.5-1.5B-Instruct`, actual Colab Tesla T4 QLoRA.

| Setting / measurement | Actual value |
| --- | --- |
| Quantization | NF4, double quantization, FP16 compute |
| LoRA | rank16, alpha32, dropout0.05, q/k/v/o projections |
| Training | 2 epochs, 168 optimizer steps |
| LR / batch / accumulation | 0.0002 / 1 / 8 |
| Context / seed | 2560 tokens / 42 |
| Validation | batch1, loss-only, dynamic padding |
| Mean train loss | 0.393163 |
| Validation epoch1 / best epoch2 | 0.2576 / 0.1223173663 |
| Selection | lowest validation loss, checkpoint168 |
| Trainer/save time | 1741.62 seconds |
| Wrapper time | 1768.33 seconds |
| Peak GPU allocated | 6,767,127,552 bytes (PyTorch allocation, not whole-device use) |
| Environment | Torch2.14.1+cu130, Transformers5.24.1, PEFT0.22, bitsandbytes0.50.2 |

The first actual GPU attempt reached one epoch then OOMed in validation at batch8;
no weights were saved. The successful attempt used validation batch1. Failures
are preserved and not claimed as successful runs.

Weights: `data/models/scorer-natural-v4-trained/adapter` (ignored).
Run evidence: `data/models/scorer-natural-v4-trained/run-evidence` and
`artifacts/scorer-natural-v4-evaluation/training/`.

Adapter SHA-256:
`b2e7f985d64ae3a66d2243f6ddc62b76c1b3b3765a3dfa475651193bcb7cb4a5`.

The training-base revision was not captured at training time. Restored validation
and merge base was later pinned to
`989aa7980e4cf806f80c7fef2b1adb7bc71aa306`. Disclose this reproducibility gap.

Read `docs/scorer-training-run.md`; some later status sentences in it are
historical and precede deployment. No more fitting happened after the run.

## 10. Frozen final-test comparison: do not misstate accuracy

Authoritative artifacts:
`artifacts/scorer-natural-v4-evaluation/`.
Selection: `eval/scorer-comparison-v4.json` (fixed before predictions).

Same **60** checked final-test tasks for each model: 10/dimension, with **50 numeric
references and 10 abstentions**. This is a subset of the 144 test tasks, not all144.
Reference assistant answers were removed. No output repair or test-directed
checkpoint selection was performed.

| Metric | Base Qwen | Fine-tuned Qwen | Groq GPT-OSS-20B |
| --- | ---: | ---: | ---: |
| Attempts | 60 | 60 | 60 |
| Parseable JSON | 0/60 | 59/60 | 59/60 |
| Strict schema/task-valid | 0/60 | 59/60 | 0/60 |
| Valid numeric coverage | 0/50 | 23/50 (46%) | 0/50 |
| Within one, all numeric references | 0/50 | 17/50 (34%) | 0/50 |
| MAE on covered numeric cases | unavailable | 0.8261 on23 | unavailable |
| Correct required abstention | 0/10 | 9/10 | 0/10 |
| Supplied-evidence membership | unavailable | 100% emitted IDs | unavailable |
| Mean latency | 7.8858s | 7.8453s | 1.0242s on59 calls |
| Mean hosted API price equivalent | $0 | $0 | $0.00025053 |

Important interpretation:

- Fine-tuning learned format, but the original numeric scorer was unreliable.
- Its 35 null outputs included 26 unexpected abstentions on numeric references.
- One additional response failed schema. One numeric output should have abstained.
- Competition/risk initially had zero numeric coverage.
- Within-one denominator includes invalids and unexpected nulls as misses.
- MAE is conditional on 23 covered cases; it is not all-case error/accuracy.
- Citation membership is not entailment or evidence sufficiency.
- Base often used Markdown, wrong dimensions and list-valued `features`; Groq
  parsed but used list-valued features/wrong dimensions. Unavailable MAE is not0.
- Groq retained one HTTP400 rather than rerunning it for a better outcome. Later
  remaining cases resumed without replacing successful/failed attempted cases.
- Hosted latency excludes rate-limit wait; original400 latency was not retained.
- Total nominal token-price equivalent was $0.01503175, not an invoice/free-credit
  measurement. GPU/API-zero does not mean GPU compute is economically free.
- A train-only modal-score baseline reached31/50 within-one (62%); it does not
  produce valid reasons/citations and is not a deployed model alternative.

Concrete failure: `request-2414379f46690889:competition`, reference2. The adapter
abstained despite category alternatives; base included2 in an invalid contract.
Read `failure-cases.json` and `comparison-by-dimension.json`.

Settings: GPU greedy NF4, max512 new tokens. Groq temperature0, low reasoning,
JSON-object mode, max1500 completion tokens including reasoning. These execution
differences remain limitations.

To reproduce *metrics* without new inference:

```powershell
.venv/Scripts/python.exe -m jobs.finetune.compare data/training/scorer-natural-v4-reviewed/export/test-labels.jsonl artifacts/scorer-natural-v4-evaluation/base.jsonl artifacts/scorer-natural-v4-evaluation/fine-tuned.jsonl artifacts/scorer-natural-v4-evaluation/groq.jsonl --selection eval/scorer-comparison-v4.json --output data/runtime/reproduced-scorer-comparison.json
```

## 11. Validation-only diagnosis: completed, no retraining

Use `docs/scorer-validation-diagnosis.md` and
`artifacts/scorer-neutral-generation-v1/`.

36 selected validation tasks =33numeric +3null. Same data/weights. A clarified
prompt harmed numeric coverage (17/33 to1/33) and was rejected for the adapter.
Do not reapply that prompt as the accepted fix.

An inherited Qwen `repetition_penalty=1.1` biased output toward null. Neutral
`1.0` with the original prompt produced:

| Metric | Penalty1.1 | Penalty1.0 |
| --- | ---: | ---: |
| Numeric coverage | 17/33 | 30/33 |
| Within-one / all numeric refs | 13/33 (39.4%) | 20/33 (60.6%) |
| Unexpected abstentions | 16 | 3 |
| Correct required abstentions | 3/3 | 1/3 |
| Schema valid | 36/36 | 36/36 |
| Numeric MAE / covered subset | 1.1176 on17 | 1.4333 on30 |

This trades fewer unnecessary nulls for two false numeric responses on required
abstentions. Different coverage prevents a naive MAE comparison; common17 cases
do not show reduced MAE. Modal baseline also reaches20/33. **60.6% is validation
within-one agreement, not exact accuracy and not a new final-test result.**

Earlier score-decision probe v1 failed; v2 and neutral generation results were
returned by the user and preserved. Do not rerun old failed probes blindly.
No weight fitting or label changes took place during these diagnostics.

## 12. Merged model, direct serving and exact images

User archive:
`C:\Users\Jibran\Downloads\scorer-natural-v4-serving-v2.zip`.
Bytes3,098,923,957; SHA-256:
`561a9560c2fff7ffc362ef64cf9b822a84332474752ce9b3153eaa3a043f7c19`.

All8 manifest hashes were verified. Extracted weights are in ignored
`data/models/scorer-natural-v4-merged`. CPU merge took65.385s, no fitting.
Greedy config explicitly sets repetition penalty1.0 and clears incompatible
sampling flags. Preserve trained adapter and merged files.

Direct serving facts:

- FP16 was slow on this AVX2 CPU without AVX512_FP16; FP32 used about6.1GiB.
- CPU envelope8GiB/4CPU. Standalone health/readiness/direct score and
  M10->M5->runtime smoke succeeded at about41.5-41.7s.
- Do not restart the old standalone model while the Kubernetes copy is loaded;
  that wastes another6GiB and can cause OOM.
- API code: `jobs/finetune/serve.py`, **not** `services/model-runtime/main.py`.
- `/health`, `/ready`, `/v1/chat/completions`, `/score` implemented.
- `/score` requires model/messages/dimension/evidence_ids; validates dimension,
  rubricv1, evidence membership and strict null contract.
- Nonblocking single-generator admission returns503 when busy; max_time90,
  greedy, repetition penalty1.0. Application owns retries/fallback.

Existing verified registry images:

```text
localhost:5055/verdictops-scorer-weights:57d730be5875
localhost:5055/verdictops-model-runtime:53c3f0803059
```

The first large Docker registry push timed out at the client while the registry
actually committed the blob after5m12s. Both existing-image push retries succeeded.
Do not rebuild/remerge the3GB package just because this old timeout appears in logs.

## 13. Kubernetes model installation and activation: now done

Implementation:

- `jobs/finetune/import_model.py`: streamed size/SHA verification, staged copy,
  second verification, atomic rename, preserve/refuse partial or different models.
- `services/model-runtime/weights.Dockerfile`: private verified payload/importer,
  nonroot10001, weights outside Git.
- `k8s/model-runtime.yaml`:4Gi model PVC, import Job, offline model Deployment,
  Service8080, probes, readonly weight mount, M5-only ingress, no public egress.
- Model request1CPU/6Gi; limit4CPU/8Gi.
- `scripts/model_runtime.py`: install/import/activate helper; current main adds
  import-spec revision in Job name because Job pod templates are immutable.
- Delivery builds/pushes model runtime and includes existing model deployment in
  exact-image rollout/rollback. It does not require weights in Git.

Observed import history:

1. `scorer-model-import-57d730be5875` was OOMKilled exit137 with128Mi limit.
2. Preserved failed Job and partial copy; moved partial to
   `/models/scorer-importing-oom-v1` on the owned model PVC.
3. Retry `scorer-model-import-57d730be5875-memory-v2`, request256Mi/limit1Gi,
   completed in33s with `Verified model PVC ready`.
4. SHA/size verified before and after copy. Partial data are not used as the model.
5. Actual model Deployment became1/1 ready, zero restarts when checked.
6. This proves1Gi worked, not peak usage or minimal viable import memory.

Do not rerun install: PVC and verified model already exist.

Saved ignored installer receipt: `data/runtime/scorer-kubernetes-install.json`.
It says activation not performed because it was written **before activation**;
that status is now historical.

Latest actual Kubernetes smoke:
`artifacts/scorer-kubernetes-smoke.json` (currently local/uncommitted).
From the **M5 tools pod** over permitted internal network:

- `/health`200 and `/ready`200.
- `/score` on validation example
  `request-2ce3667816260e9a:demand_pain`, reference answer not sent.
- Valid null output, confidence0, no citations, about59.393s including readiness.
- This is a network/runtime smoke, not a new accuracy experiment or proof of all
  application routing/fallback behavior.

Activation **was then executed successfully** with
`.venv/Scripts/python.exe -m scripts.model_runtime activate`.
Previous app ConfigMap saved ignored in
`data/runtime/pre-model-activation-config.json`.
Selected hosted settings were patched into Kubernetes Secret without printing
them, ConfigMap changed and all affected application deployments rolled out.

Live verified configuration:

```text
MODEL_MODE=local
MODEL_VERSION=scorer-natural-v4-reviewed
LOCAL_MODEL_URL=http://model-runtime:8080/v1
LOCAL_MODEL_NAME=scorer-natural-v4
IDEATION_MODEL_MODE=hosted
```

At final snapshot **16 deployments are1/1 ready**, including model-runtime and15
application roles. Model weights are mounted from PVC and no new fitting occurred.

**Still pending:** fresh full trained-mode application/UI acceptance and delivery
of latest application images. Most application images were still built from
53c3f0803059 because recent Jenkins security gates prevented newer delivery.
In particular PR44's strict Groq schema fix must be included in the verified
release before assessing the final fallback flow.

## 14. Hosted model setup and integration constraints

User selected **Groq** and configured the key locally in `.env` as
`HOSTED_API_KEY`. Do not ask them to paste it in chat or upload it to Colab.

Nonsecret settings:

```text
HOSTED_BASE_URL=https://api.groq.com/openai/v1
HOSTED_MODEL=openai/gpt-oss-20b
TOKEN_PRICE_INPUT_PER_MILLION=0.17
TOKEN_PRICE_OUTPUT_PER_MILLION=0.36
```

Keep these as recorded run settings; verify current vendor prices only if making
new pricing claims. Token-cost figures are not bills. Hosted completion cap1500
and low reasoning were configured. M8 normally uses hosted general generation
even when M10 uses local; `IDEATION_MODEL_MODE` is the separate selector.

PR44 adds strict Groq scorer JSON-schema handling in `app/structured_output.py`
and wires it into `app/tools.py` and the hosted prediction runner. This does not
retroactively alter the frozen hosted comparison. Preserve this distinction.

Known runtime budgets/timeouts already addressed:

- Local generator busy503 avoids unlimited queues.
- Generation max_time90, local HTTP timeout110s.
- Model RPC150s, scorer1000s, validators1060s, ideation900s.
- Bounded Groq Retry-After wait up to about59.5s plus margin.
- Known rejected calls refund reservations; actual tokens settle after success.
- Do not silently convert model failure into a successful feature-baseline score.

## 15. Historical full-app integration (not the pending fresh cluster run)

`artifacts/app-integration-followup-v1/acceptance.json` records actual isolated
local application integration from before final Kubernetes activation.

- Registration/profile/submission exercised.
- Validate completed367.98s, **INSUFFICIENT_EVIDENCE**, **all six scores null**.
- Reported hosted nominal spend$0.00684392,45,608tokens, no ReadTimeout.
- History, version retrieval, metrics/drift and an exact real-source challenge
  were exercised. The cited claim was defended.
- What-if effort20->15 created evaluated version2.
- Original Discover attempt failed due quota/contract issues. After exact evidence
  IDs and identical-keep handling were fixed, the same checkpoint was resumed
  through the CLI engine and completed with3 provisional ideas.
- No supplied effort in that resumed Discover meant insufficient-evidence cards.
- **Do not call this a fresh browser-based full trained-mode acceptance.**

Failed/partial attempts remain in ignored runtime directories. Preserve them;
don't hide failures by replacing original evidence with successful retries.

## 16. KB and completed handwritten retrieval work

Packaged runtime snapshot:1,545 real cards:

```text
Hacker News 153
GitHub 692
Stack Exchange 700
```

Runtime KB sources differ from later scorer sources YC/GitHub/StackExchange.
Do not claim YC replaced HN in the historical runtime corpus. Nightly ingestion
can change live counts; inspect actual counts before reporting a new total.

User completed `artifacts/Retrieval-Queries-Review.xlsx` and explicitly replied
**Workbook completed**.20distinct actual query entries + relevance decisions were
read and imported. No query/reviewer identities or dates were invented.

Current files (merged in PR45):

- `jobs/import_retrieval_review.py` guarded importer.
- `eval/retrieval_queries.json` student-written benchmark.
- `eval/retrieval_baseline.json` local lexical floor0.85, raised from0.75.
- `.ai-draft-v1.json` query/baseline backups preserve older benchmark.
- `artifacts/retrieval-review-acceptance.json` workbook/export hashes.
- `artifacts/retrieval-reviewed-evaluation.json` local lexical measurement.
- `artifacts/retrieval-reviewed-live-evaluation.json` actual live-KB measurement.
- `docs/retrieval-reviewed-results.md` authoritative new retrieval summary.

| Backend on new reviewed20queries | Recall@5 | MRR |
| --- | ---: | ---: |
| Local lexical packaged snapshot |0.85 (17/20)|0.550833 |
| Live hybrid KB with semantic model configured |0.85 (17/20)|0.791667 |

The live evaluation was executed directly in the deployed KB container against
its actual database/model config, without paid APIs. It was not a new semantic
model training run. Historical lexical0.90/MRR0.7375 and semantic0.95/MRR0.90 used
**different AI-draft queries**; do not compare them as an improvement/regression
on one fixed benchmark.

Validation: importer Ruff passed;10retrieval/security tests passed; lexical
`jobs.evaluate --gate` passed; live evaluation completed. Sandbox tmpdir errors
on the first pytest attempt were environmental; normal Windows filesystem access
and explicit basetemp passed unchanged tests.

Workbook SHA:
`b8726170e7feed05ef4348f3b4eb5bef7cdc5064fe9ac962ef1476bee4153bba`.
Export SHA:
`6ff74bc73220a6b4b491e4cb9c60a57943528d541c5c397cd02423fe18793ba7`.

Do not ask the user to redo the20query workbook or remeasure unchanged data.

## 17. Exact GitHub state and relevant PRs

PR URLs use <https://github.com/Jibran3134/verdict-ops/pull/NUMBER>.

| PR(s) | Work / attribution | State at snapshot |
| --- | --- | --- |
|26|Scorer runtime / Alishba|Merged|
|27|Compose integration / Jibran|Merged|
|28|Recorded integration failure / Jibran|Merged|
|29-36|Busy admission, budgets/deadlines, token settlement, hosted contracts, separate M8 routing, exact citations, provider quota diagnostics|Merged; consult actual PR authors/files rather than guessing all identities|
|37|Jenkins restart/bootstrap / Jibran|Merged|
|38|Safe identical keep decisions / Alishba|Merged|
|39-40|Integration/delivery evidence|Merged|
|41|Verified offline importer + serving image / Alishba|Merged19ea0ec...|
|42|K8s model PVC/import/service/policies + delivery/rollback / Jibran|Merged53c3f080305995813e13f85d544b2eba8b97a568|
|43|Scan all module images including model runtime / Jibran|Merged; root history40c7c8d shows change|
|44|Strict Groq structured scorer contract / other active session|Merged8960ef784769cfa9ae2592a3c411da3bfdbf7975|
|45|Student-reviewed retrieval / Alishba|Merged444fb795b10d5e68fe52fd8af3fa62cd6bd8d7c3|
|46|Model import memory + revisioned Job names / Jibran|Merged2d39ef4b8d41b887d45916d49166648134549915|
|47|Fix critical UI Nginx/Brotli runtime vulnerabilities / Jibran|Mergedcbf6153baf01327840b7a689a5154b002a398d1b|

PR45 source7bf6450 and PR47 sourceb0dbb7d remain in isolated worktrees.
PR46 sourcebffad3f was refreshed via `gh pr update-branch` after PR45 merged,
reran checks, then auto-merged. Strict freshness was not disabled.

Verified CI checkpoints:

- PR42/main53c3f08: run47677908882 successful.
- PR44/main8960ef7: run47681869466 successful.
- PR45/main444fb795: run47685811147 successful.
- PR46/main2d39ef4b: run47686837614 successful.
- PR47 required checks backend/frontend/containers: all successful,
  PR run47687360056.
- **Latest main cbf6153b run47687489436 was still in progress at snapshot.**
  Verify completion before claiming latest main green.

Current required workflow: `.github/workflows/pr-checks.yml`.

- backend: Python3.12, dev deps, Ruff, mypy, pytest, retrieval gate, manifests.
- frontend: Node24, npmci/build/tests/audit.
- containers: Docker build and configured Trivy critical-fixable gate.
- Jenkins scans **all module images**, a broader delivery gate than the current
  representative GitHub container scan. Passing Actions does not prove Jenkins.

## 18. Jenkins: exact history, current blocker and next steps

Jenkins is running, agent online, normal scheduling enabled, SCM branch `*/main`.
It uses authenticated registry credentials and separate agent/container tooling.

Past restoration fixes:

- Trusted bootstrap failed removing credentials with an iterator over a
  CopyOnWriteArrayList. Fixed by
  `credentials.findAll { it.id == credential.id }.each { credentials.remove(it) }`.
- Refresh current bootstrap in existing controller home rather than destroying
  services. Selected repo credential refreshed in place via authenticated
  scriptText, without interrupting a live build.
- Temporary quietDown/job disable states were later canceled/enabled. Do not
  leave scheduling disabled after maintenance.

| Build | Actual result / scope |
| --- | --- |
|9|ABORTED; stale feature-branch run, not a controlled failure demonstration|
|10|SUCCESS, verification only (DEPLOY=false)|
|11/12|FAILURE, old Kubernetes credential/preflight before deployment|
|13|SUCCESS, real baseline tests/build/scans/push/rollout/smoke|
|14|SUCCESS baseline delivery|
|15|SUCCESS real bounded nightly ingestion + live evaluation|
|16/17/18|SUCCESS in inspected history; inspect artifacts for exact per-build scope|
|19/20/21|FAILURE in enforced image vulnerability gate; no later image publication/deploy|

**Last verified Jenkins state:** build21 failed; queue item43 waiting, expected
post-PR47 delivery. Check its source SHA and outcome, not just the queue number.

Critical findings observed in build20's actual UI scan:

```text
brotli-libs1.2.0-r1 -> fix1.2.1-r0 : CVE-2026-111497
nginx1.30.6-r1 -> fix1.30.7-r0 :
  CVE-2026-113425
  CVE-2026-121810
  CVE-2026-123007
  CVE-2026-123633
```

PR47 fixes this, without suppression:

- Upstream pinned stable-alpine digest was already latest, so merely pulling the
  tag did not repair it.
- Verified Alpine repository offered nginx1.30.8-r2 and brotli1.2.1-r0.
- Removed unused geoip/image-filter/njs/xslt dynamic modules pinning old Nginx.
  Application config does not load them.
- Pinned updated packages in `services/ui/Dockerfile`.
- Retained upstream base digest and existing unprivileged config/proxy template.
- Final runtime user101:101.
- Actual local Docker build passed, `nginx -t` passed, HTTP `/` and `/health`200,
  existing critical-fixable Trivy gate passed.
- Receipt `docs/validation/ui-security-fix.json` is on main.
- **The local successful image scan is not yet a successful full Jenkins delivery.**

Read current status safely:

```powershell
.venv/Scripts/python.exe -m scripts.jenkins status
```

Use `scripts.jenkins.client()` for structured authenticated API reads; never print
its password/auth. Its ignored admin password is
`.secrets/jenkins/admin-password`. Registry password is also ignored there.
Avoid dumping full logs/environment; extract relevant errors, and preserve actual
failure reports.

If no newer release is queued/running after the post-merge poll:

```powershell
.venv/Scripts/python.exe -m scripts.jenkins trigger --deploy
```

Do not queue duplicates while an automatic release is active. Poll with short
tool calls and give progress updates. A full release builds/scans/pushes all16role
images including the model runtime. Existing model deployment will be included
in rollout and exact prior-image rollback. Watch scheduling/memory during a model
rolling update (6Gi old +6Gi new can temporarily be needed).

If the model image scan now reveals a new fixable critical, fix the actual
dependency/base and rerun the same gate. Do not skip its scan because the first
manual provisioning once passed.

## 19. Verdict engine: implemented rules versus missing calibration

Current `config/verdict.json`: versionengine-v1, T_go70, T_no50, floor1.5,
minimum confidence0.5.

| Goal | Demand | Competition | Differentiation | Feasibility | Risk | Learning |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
|startup|25|20|20|15|15|5|
|portfolio|15|15|15|25|10|20|
|course_project|10|10|15|35|10|20|

Higher risk score means safer/better-managed risk, not more risk. Higher
competition score means a more favorable competitive situation, not more rivals.
Weighted total=sum(w*s)/5.

Evidence gate: >=3independent sources and >=2platforms; otherwise insufficient.
Effort must fit available team hours (hours/week is whole-team allocation).
Risk and duplicate must actually be assessed. Known blocker or equivalent clone
fails unless differentiation>=3. Unknowns are not fabricated clear passes.

Overall confidence=.7mean+.3min(1,sources/5); low confidence abstains.
Challenge: accepted supported objection -.5score, max1total, -.1confidence.
Sensitivity: each weight+/-20% shared proportionally, least-confident score+/-1;
flip marks BORDERLINE stability. BORDERLINE is not necessarily a separate
`human_verdict` class: schema verdict classes are GO/PIVOT/NO-GO/
INSUFFICIENT_EVIDENCE with stability separately recorded.

PDF example scores[3.5,2,3,4,3.5,4.5] portfolio ->70.5; feasibility weight25->20
gives~69.9 and flip. Competition2->3 gives73.5 stable under the shown perturbation.
This is a rule illustration, not actual model prediction evidence.

**`eval/verdict_labels.json` is still `[]`.** No real verdict calibration or
before/after confusion matrices exist. `jobs/evaluate.py:verdict_evaluation`
already computes the four-class confusion matrix, agreement and unsafe GO count
from `case['input']` (a real `VerdictInput`) and `case['human_verdict']`.

Next calibration work must:

1. Design a separate, understandable idea/profile evaluation handoff with real
   evidence and explicit assumptions; keep its idea families out of scorer data.
2. Obtain genuine student human verdict labels. AI suggestions may be drafts but
   must not become human labels by a fabricated flag/date/signature.
3. Cover clear GO/NO, borderline and thin evidence as the guide asks. No exact
   case count or independent-review/date quota is specified; do not invent one.
4. Reserve tuning versus held-out evaluation ideas and preserve inputs/results.
5. Run actual system/rules on them; distinguish end-to-end model quality from
   deterministic rule calibration. Do not present unit-test synthetic gates as
   observed real evidence or human verdict data.
6. Tune only on tuning cases; compare baseline/final configs on held-out cases.
7. Report unsafe NO-GO->GO separately, even when improvement is zero/negative.
8. Commit justified configuration and evidence to the proper Jibran branch,
   propagate ConfigMap through delivery, update report truthfully.

No calibration workbook has yet been created or sent to the user. Do not tell the
next user their labels are already pending in a nonexistent workbook.

## 20. Screenshots: actual files and missing captures

User explicitly wants captures saved during work. Use actual browser/terminal
results; never generate mock GitHub/Jenkins screenshots or fake outcomes.

Existing historical baseline22PNGs:
`docs/screenshots/01-account.png` through `22-annotation-mobile.png`.
Index: `docs/screenshots/README.md`.

They include profile, insufficient-evidence verdict, exact-source challenge,
what-if2, history/comparison, Discover, evidence explorer, activity trace, mobile,
budget approval, source refresh, cooking discovery, Jenkins green/fail/nightly
and annotation practice. Annotation captures are excluded practice data, not the
final reviewed scorer corpus.

Most recent successful actual capture set:
`docs/screenshots/submission/20261206-224507/`.

```text
jenkins-history.png
jenkins-build-11.png     actual old preflight failure
jenkins-build-13.png     actual successful baseline delivery
jenkins-build-15.png     actual successful nightly
application-entry.png   actual deployed sign-in entrance
manifest.json           actual Asia/Karachi capture time, URLs, method, scope
README.txt              one-line captions
```

These5captures were made with real headless Chrome and the Jenkins password read
from the ignored file; login/password fields were not captured. Build13 screenshot
was visually checked. Partial older attempt folders may exist; use the manifest
to distinguish a successful capture set from an incomplete attempt.

Untracked `scripts/capture_submission_screenshots.py` reproduces those five
historical Jenkins/entry captures into a new timestamped folder. Invocation:

```powershell
$env:PYTHONPATH='C:\Users\Jibran\Desktop\SCD Project\data\runtime\browser-deps'
.venv/Scripts/python.exe -m scripts.capture_submission_screenshots
```

The script uses Chrome executable above, only localhost/127.0.0.1 browser requests,
and `click(no_wait_after=True)` for Jenkins login to avoid its old navigation wait
issue. Keep its current working version; do not restore the failed login variant.
It does **not** capture the newer model activation or repaired Jenkins delivery.

Remaining important captures: protected main and PR checks; real conflict PR;
current Actions green/failure; latest model-inclusive Jenkins success; all pods
including model; model rollout/rollback; actual policy test; fresh trained-mode
UI/trace/dashboard/drift; reviewed retrieval and actual model comparison.
Capture source/results with exact labels, and keep screenshots distinct from
machine-readable receipts. Rendering recorded JSON into a report is acceptable
only if labeled as recorded results, not a live console/UI capture.

## 21. Deadline submission package: preserved, not the future final state

User had half an hour and requested only hand-in artifacts. Development/publishing
paused, then resumed explicitly afterwards. Generated:

`artifacts/Submission-2026-12-06/`

- `Project-Report.pdf`:9pages, measured current-at-deadline results.
- `Screenshot-Appendix.pdf`:27pages,22historical +5new actual captures.
- `Contribution-Sheet-TO-SIGN.pdf`:1page, unsigned template.
- `AI-Usage-Log.md`.
- `Decision-Records/`:4ADRs.
- `Measured-Evidence/`:selected model/retrieval/platform JSON/text receipts.
- `Retrieval-Queries-Review.xlsx` actual completed workbook.
- `screenshots/` raw27PNGs and captions/latest manifest.
- `README.txt`, `report-source.json`, `FILE-MANIFEST.json`.

Originally named `VerdictOps-Submission-2026-12-06.zip`, it was renamed by the user
to **`artifacts/i243134_i243176_C.zip`**. Original name was absent in latest status.
The ZIP was~6.06MiB/53files at generation. PDF pages and ZIP CRC were checked;
report comparison and contribution-sheet pages were visually inspected. A
credential-pattern scan found no credential-pattern files; no `.env`, private
keys or model weight formats were included.

Generator: `artifacts/build_deadline_submission.py` (local/uncommitted).
It uses base Python ReportLab. Running it again overwrites the same submission
folder and recreates the original ZIP name: **do not rerun blindly**, because the
user may have added signed or corrected files. Make a new timestamped final
package when later work is complete.

The deadline report honestly disclosed unfinished calibration, model activation,
semantic remeasurement and collaboration evidence. Some have now progressed:
live reviewed retrieval and Kubernetes model activation are completed after the
deadline. Update only a future report; do not rewrite what was actually submitted.

The deadline report architecture page currently describes arrows/modules in prose;
the assignment explicitly asks for an architecture figure. Include a real diagram
in the revised final report. Do not assume the prose satisfies that figure item.

**Old `docs/report.pdf`, `docs/report-source.json`, `docs/status.md`, parts of
README/contributions and training notes remain stale.** Some say no training,
no reviewed labels, approval gate enabled or retrieval review pending. They are
not authoritative latest status. Update them from evidence in a later doc PR.
Do not submit the stale8page `docs/report.pdf` as the new trained-model report.

Signatures, registered names, roll numbers, actual hours/contributions and grader
access remain the students' real responsibilities. The user said naming was done;
there is no verified confirmation of signed sheets or grader access. Do not claim
those are complete merely because a ZIP exists.

## 22. Existing evidence/decision files worth reading

```text
Project (1).pdf
Project_Guide.pdf
AGENTS.md
docs/contributions.md
docs/ai-usage-log.md
docs/scorer-training-run.md
docs/scorer-validation-diagnosis.md
docs/training-requirements.md
docs/retrieval-reviewed-results.md          on current main / isolated retrieval worktree
docs/validation/model-import-resources.json on current main
docs/validation/ui-security-fix.json        on current main
docs/validation/verification.json
docs/validation/browser.json
docs/validation/replay.json
docs/validation/rollback.json
docs/validation/resources.txt
docs/validation/autoscaler.json
docs/validation/semantic-evaluation.json    old AI-query semantic benchmark
artifacts/jenkins-main-restoration/
artifacts/scorer-natural-v4-evaluation/
artifacts/scorer-neutral-generation-v1/
artifacts/scorer-serving-v2/
artifacts/app-integration-followup-v1/
artifacts/retrieval-review-acceptance.json
artifacts/retrieval-reviewed-evaluation.json
artifacts/retrieval-reviewed-live-evaluation.json
artifacts/scorer-kubernetes-smoke.json       currently local only
```

Four existing ADRs:

```text
docs/decisions/001-verdict-engine.md
docs/decisions/002-shared-code-separate-services.md
docs/decisions/003-evidence-and-model-fallback.md
docs/decisions/004-robots-matching.md
```

Historical cluster receipts include19ready pods/17workload types, actual egress
denial from M11/allowance from M5, controlled bad-image rollout/rollback, replay
and gateway HPA3replicas. Do not present the historical counts as today's count.

Historical resource samples: KB407Mi; orchestrator68Mi; PostgreSQL106Mi; gateway
replicas64-75Mi. They are workload samples, not comprehensive load-test capacity.

## 23. Ordered remaining plan with concrete stop conditions

### Step A: finish latest delivery (Jibran)

1. Recheck GitHub main run47687489436 for cbf6153b; all required checks must pass.
2. Inspect queued Jenkins delivery after PR47. Do not duplicate a running build.
3. Confirm checkout main/latest SHA and normal scheduling/agent availability.
4. Require backend, frontend, lexical retrieval0.85 gate, all-image scans, pushes,
   model-inclusive rollout and smoke success.
5. On failure preserve exact gate/error and fix it; do not weaken scan/recall gate.
6. Watch model rollout memory; maintain availability and exact rollback evidence.
7. Save build JSON, selected logs/release receipt, actual screenshots and source
   SHA. Record results, not just that the pipeline was triggered.

**Done when:** verified successful release on the intended main SHA with model
Deployment included; main checks verified separately.

### Step B: fresh trained-mode application acceptance (Jibran integration; Alishba model fixes)

1. Reuse healthy Kubernetes model/PVC; do not run another install/merge/training.
2. Confirm `/api/system` after login reports local mode and actual KB status.
3. Make an isolated automated test account (not a student identity), save cookies
   only under ignored runtime paths. Test UI registration/profile and create one
   clear proposal, e.g. the existing Python traceback assistant20h test case.
4. Run actual Validate in the UI, wait for the real terminal status and save run ID
   immediately so interruption can resume polling rather than resubmit.
5. CPU inference can take40-90s per response; full Validate previously~368s.
   Existing `scripts/browser_check.py` assumes120s for baseline and is too short
   unchanged. Adapt timeouts/polling for model mode instead of calling slow work a
   model failure prematurely.
6. Default UI run budgets16ktokens/40steps may pause because full scoring previously
   used45,608tokens. Exercise the real approval flow with a bounded automated test
   cap and disclose automation; do not silently approve unbounded spending.
   If proposed limits exceed the test cap, stop/preserve and ask only if needed.
7. Inspect six scores, null validity, model IDs, citations, latency, spend, retries,
   local/hosted fallback and exact errors. A valid all-null insufficient verdict is
   functional success but remains a numeric-quality limitation.
8. Challenge a real source excerpt; verify defended/supported result. Change effort
   via what-if, confirm new evaluated version2 and preserved version1/history.
9. Run a **fresh** Discover with supplied effort and real configured hosted M8,
   bounded debate and <=3candidate results. Preserve actual failure if it occurs;
   resuming a checkpoint is not the same as a fresh successful browser workflow.
10. Capture profile, progress/approval, verdict, challenge, version2, history,
    Discover, traces, dashboard/drift and metrics. Save actual API/trace receipts.
11. Fix only observed contract/timeout/persistence/UX failures, in ownership-correct
    branches. Use meaningful existing tests and rerun affected acceptance.

Useful actual APIs:

```text
POST /api/auth/register {email,password}
GET/PUT /api/profile
GET /api/system (authenticated)
POST /api/validate (IdeaInput)
POST /api/discover {niche,estimated_hours,budget_usd}
GET /api/runs/{id}
GET /api/runs/{id}/trace
POST /api/runs/{id}/answer
POST /api/runs/{id}/approve {approved:true/false}
GET /api/ideas
POST /api/ideas/{id}/whatif
GET /api/metrics
GET /api/drift
```

`app/main.py:run_view` exposes status, stage, result, error, cost/tokens/steps/pages,
limits/question/approval_request. Terminal statuses include completed/failed;
waiting_approval and clarification need explicit handling.

**Done when:** fresh full model-mode workflows and UI evidence are saved, with
limitations reported and no silent baseline substitution.

### Step C: genuine verdict calibration (Jibran lead, both students label)

Follow section19. Create a concrete review handoff first, then request only the
necessary human labels. No extra dates or invented reviewer quotas. Continue
independent platform/document work while human labels are pending. Human answers
are required before claiming human tuning results; elapsed time is not approval.

**Done when:** genuine separate labels, tuned configuration, tuning/held-out
before/after matrices, unsafe-GO count and justified ConfigMap are committed and
the final test was not used for tuning.

### Step D: rubric examples and remaining evidence (assigned owner)

1. Audit all6rubric files for anchors0-5 and concrete worked examples per level.
2. Where missing, supply transparent examples consistent with anchors and
   citations/assumptions; do not imply real human observations or modify frozen
   scorer labels to fill holes. Preserve rubric/model version compatibility.
3. Capture remaining protected-main/Actions/platform/policy/rollout/rollback and
   model comparison/retrieval evidence from actual results.
4. Real students must review each other's actual work. Never log in as the
   teammate just to submit an AI-authored academic approval.
5. A deliberate conflict demonstration requires real student contributions and an
   actual resolved conflict PR. Do not manufacture participation on both accounts
   or rewrite history to inflate counts. Prepare instructions and obtain real
   human participation for that academic task.

**Done when:** rubric requirement and screenshot checklist are actually satisfied,
and genuine collaboration evidence is present or explicitly left pending.

### Step E: update documentation and final submission (both ownership areas)

1. Reconcile stale README/status/contribution/training-report text against current
   actual results. Avoid contradictory 'no training' paragraphs remaining in the
   main completion status.
2. Create revised <=10page report with an actual architecture figure and real
   verdict matrices if available; keep final-test and validation results separate.
3. Include measured current KB/retrieval, successful final delivery/model-serving
   evidence, limitations, costs and failure example.
4. Refresh AI log/ADRs where decisions actually changed. >=3ADRs already exist;
   do not create redundant ones merely to increase a count.
5. Build a **new** package, preserving the deadline ZIP/user edits. Exclude secrets,
   account sessions, runtime state and weights. Verify PDFs/pages/ZIP integrity and
   inspect representative pages/screenshots.
6. Students verify registered names/roll numbers/hours/contributions and sign.
   Confirm instructor can access private GitHub repo.
7. Verify final merged main checks and Jenkins release again only if later changes
   actually affect them. Do not claim completion solely because docs were drafted.

## 24. Testing and command pitfalls to avoid

- Use `rg` with targeted text globs; do not recursively grep PDFs or huge runtime
  blobs. One earlier broad search printed binary PDF data and many ACL errors.
- PowerShell does not treat backslash as quote escaping. For complex Python,
  write a small ignored `.py` file and invoke it rather than nesting `\"`.
- Keep UTF-8 output when reading PDFs/logs with ligatures/emoji:
  `$env:PYTHONIOENCODING='utf-8'`. cp1252 previously caused harmless output errors.
- For pypdf use its ignored target path; `fitz` imports in base Python with a
  deprecation warning, but works. Prefer `pymupdf` if available.
- Pytest Windows sandbox tmpdir ACL errors are environmental. An explicit new
  basetemp under ignored runtime with normal filesystem access worked. Do not
  change production code to fix a temporary-directory access error.
- Existing relevant tests: `tests/test_retrieval_security.py`10passed;
  `tests/test_model_import.py`3passed; model-serving/hosted contract/image gate/
  delivery tests exist. `python -m scripts.validate_manifests` checked105objects
  after model addition. Do not keep citing old61/87test counts as the current suite.
- Ruff scans app/jobs/scripts/tests in CI. Mypy configuration checks selected files;
  run the configured command rather than claiming whole-repo type completeness.
- Do not mutate the shared root's branch or clean its untracked files.
- Do not recursively delete/move computed Windows paths. Verify absolute workspace
  containment and use `-LiteralPath` for any necessary maintenance.
- Avoid credentials in CLI arguments, logs, browser captures and archived files.
- Use saved run IDs/checkpoints on interrupted long jobs; never retry expensive
  GPU training or hosted inference blindly.
- Tool approval to access Docker/network is different from user merge approval:
  standing merge authorization remains valid, but sandbox tools may still need
  an escalation request.

## 25. Minimal first ten actions for a fresh AI

1. Read this file, AGENTS.md, both PDFs and current `git status`/`git worktree list`.
2. Preserve shared root/manual workbooks/deadline submission; select isolated main
   checkout and correct student ownership.
3. Check maincbf6153b Actions run47687489436 completion and current open PRs.
4. Inspect Jenkins queue43/newest build; verify intended source/main and all gates.
5. Fix any actual delivery failure in a small attributed PR; maintain check gates.
6. Confirm16healthy deployments, model health/readiness and local ConfigMap mode.
7. Run fresh bounded trained-mode UI acceptance, saving run IDs/traces/screenshots.
8. Prepare real verdict-label handoff and obtain necessary genuine human labels;
   calibrate honestly after they arrive.
9. Finish rubric/collaboration/screenshot gaps without fabricated human evidence.
10. Reconcile stale docs and generate a new truthful final package while preserving
    the user's deadline ZIP; verify final main CI and Jenkins delivery.

At this snapshot, **no new GPU run, dataset change, human verdict annotation,
calibration workbook or fresh trained-mode browser acceptance is in progress**.
Only Jenkins has an asynchronous queued delivery to inspect. Resume from there.
