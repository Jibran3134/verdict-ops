# Fresh model browser acceptance: pending completion

The first browser attempt registered a real automated account, confirmed local
mode and semantic retrieval, saved a profile and submitted
`run_082fe11d794d2f74efdb`. Live system status reported1,866cards. Initial screenshots
and the stopped attempt are retained in `model-browser-20261207-003414.json` and
the matching model-acceptance screenshot folder.

The application correctly paused for budget approval. The initial test guard
allowed fewer pages than the proposed cap and stopped safely. A resumed attempt
approved the first bounded proposal and preserved the same backend run; it was
interrupted while the browser harness's resume bookkeeping was corrected.
No duplicate validation was submitted. Neither attempt establishes full browser
acceptance, final what-if/history success or fresh Discover success.

The script now supports resuming the original account/run. Its approval envelope
is finite: cost<=0.20, tokens<=120000, steps<=160 and pages<=80. This is an automated
test allowance, not a human review record. It does not approve larger proposals.
It retains the ordinary six-score/verdict/trace and UI assertions. Model quality
and quota availability remain separate limitations.

Two subsequent host-access launch requests timed out in automatic permission
review; no safety finding was returned. A less-privileged launch could not read
the Playwright dependency files. Those launch attempts did not start new runs.

To continue manually in PowerShell from the main workspace:

```powershell
$env:PYTHONPATH='C:\Users\Jibran\Desktop\SCD Project\data\runtime\browser-deps'
Set-Location -LiteralPath 'C:\Users\Jibran\Desktop\SCD Project\data\runtime\trained-acceptance'
& 'C:\Users\Jibran\Desktop\SCD Project\.venv\Scripts\python.exe' -u -m scripts.browser_model_check --resume docs/validation/model-browser-20261207-003414.json
```

Keep existing receipts and ignored session cookies. Do not copy `.secrets` to Git
or the submission ZIP. If the backend run has already finished, the script opens
the saved result rather than resubmitting validation. Future what-if submission
is tracked independently. Inspect any new failure before retrying.

The separate human verdict workbook is `artifacts/Verdict-Calibration-Review.xlsx`
in the MAIN workspace, with draft JSON `eval/verdict-review-draft-v1.json`. The
user has been asked to complete it. It is not reviewed yet and must not be
overwritten. It changes no fine-tuning data and requires no retraining.
