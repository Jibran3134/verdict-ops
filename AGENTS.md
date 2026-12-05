# Development and delivery

- Follow the user's standing instruction to commit completed development work in small, purposeful conventional commits and push feature branches.
- Use pull requests to merge into `main`. Enable automatic merging after the required `backend`, `frontend`, and `containers` checks pass. Do not ask the user for review or merge approval.
- Keep required checks, strict branch freshness, conversation resolution, and protection against direct/force pushes. Never bypass a failed check to merge.
- Diagnose and fix failed checks before merging. Verify checks on the resulting `main` commit as well.
- GitHub review approval is not a merge requirement at the user's request. Real teammate reviews and contributions remain separate academic requirements; never fabricate them or use the teammate's credentials to simulate review.
- Keep secrets, local runtime state, and model weights out of Git. Preserve existing work and record evidence accurately; scripts and AI drafts do not establish completed experiments or human review.
- After the initial merge, configure Jenkins delivery to track `main` when the local Jenkins and Kubernetes services are available. Report unavailable services honestly.

# Shared laptop and GitHub identities

- Both students use this laptop and assistant. Attribute Jibran's assigned work to `Jibran3134` and Alishba's assigned work to `AlishbaNasir-eng`, following the ownership in `docs/contributions.md` and any explicit instruction about who is working.
- Before committing or pushing, verify the intended account with `gh auth switch --hostname github.com --user <login>` followed by `gh api user --jq .login`. A GitHub login and a Git commit author are separate settings: set both correctly.
- Use per-command Git author/committer configuration rather than changing the machine-wide identity. Jibran's existing identity is `Muhammad Jibran <muhammad.jibran.sqb@gmail.com>`. Alishba's verified account ID is `353711503`; use `AlishbaNasir-eng <353711503+AlishbaNasir-eng@users.noreply.github.com>` unless she supplies another verified identity.
- Ensure HTTPS pushes use the selected GitHub CLI credential, not a stale Windows Credential Manager account. Use per-command Git credential helper overrides (empty helper first, then `!gh auth git-credential`) when pushing. Also override both `credential.username` and `credential.https://github.com.username` with the selected login: this laptop has a saved URL-specific username of `Jibran3134` that otherwise prevents Alishba's push. Never print tokens.
- Keep different students' work in separate commits and preferably separate task branches/PRs. Shared tasks require a clear attribution decision; ask who is working if the task ownership is ambiguous. Do not rewrite existing history to manufacture contribution counts.
- Account availability does not authorize simulated human reviews, annotations or signatures. The instruction to use the relevant student's account applies to development attribution, not invented academic evidence.
- On 5 December 2026 both saved GitHub credentials authenticated successfully. Alishba accepted write-access invitation `348907525`; authenticated repository access now confirms `push: true`. Continue verifying the selected account before each person's push.

# Dataset source selection

- The user selected YC, GitHub and Stack Exchange for new dataset work. Do not add Hacker News to the new pilot. Preserve the old scorer-v2 dataset and historical snapshots separately.
- YC collection uses the explicitly unofficial yc-oss public JSON mirror. Preserve original YC URLs, transport provenance, usage limitations and conservative entity identity. The initial ten-case pilot is an AI draft with no human checks.
- Current manual-review handoff: `artifacts/Scorer-Balanced-v3-Review.xlsx` and `data/training/scorer-balanced-v3`, with 864 train / 144 validation / 144 test rows. Preserve older pilots/banks. Source excerpts are real but scopes, profiles and labels are AI-authored counterfactuals; explicitly bounded inventory exercises are not global market claims. Use the 60-row final-test review plan for actual independent student review, never fabricated flags. Use `validate_three_way` and a 3,072-token training budget; final test must not enter fitting or validation loss. Coverage/counts do not establish accuracy; no human review or GPU training is yet complete.

# Final dataset freeze audit

- On 6 December 2026 a train-derived last-two-title-words lookup reproduced 115/144 (79.86%) of v3 final-test labels and 100% competition/differentiation. All 144 abstentions share its thin-proposal pattern. Do not treat v3 balance or updated review flags as evidence of generalization or final training readiness.
- The user reports manually reviewing v3. Preserve that distinction from absent stored reviewer metadata; never fabricate identities/dates. That review does not cover new proposals.
- `data/curation/natural-proposals-v4` and `artifacts/Natural-Proposals-v4-Curation.xlsx` are an UNLABELED expansion pool (162 natural candidates, 972 tasks), not a replacement labeled training bank. Blank labels are not abstentions. Keep original source wording separate from student adaptations and profile/effort/safeguard assumptions. Related repositories/YC/Q&A are candidate context, not proven competitors or needs.
- Before final GPU training, finish case design and evidence-backed labels; recompute global source/entity grouping if mixing pools; measure selective abstention and title/style shortcut baselines; token-audit the FINAL reviewed corpus; freeze hashes only then. Never assign scores or arbitrary assumptions simply to fill bins. Existing v3/pilot artifacts remain preserved.

# Natural proposal score draft

- The user explicitly authorized AI draft scoring on 6 December 2026 and will verify it. Current score-review handoff: `artifacts/Natural-Proposals-v4-Scored-Review.xlsx`, backed by `data/training/scorer-natural-v4-draft` (972 labeled rows, 672/156/144; 75 abstentions). Scopes, profiles, effort, resource availability and deployment conditions are explicit AI hypotheses. Do not claim measured effort, real student attributes or human approval.
- Preserve the user's locally modified `artifacts/Natural-Proposals-v4-Curation.xlsx`; do not stage, overwrite, regenerate or restore it. Use the separate scored workbook. Preserve all older source pools and banks.
- All labels have reasons and real task-specific citations, but remain drafts. Missing score anchors and dominant classes in audit.json still block the strict training gate. Do not synthesize competitor absence, widespread demand or growth to fill bins, relax the gate, train, or mark reviews complete to hide these issues. No GPU run or empirical model improvement is established.
- Source requests are explicitly represented as complaint/problem evidence for runtime metadata, with original_kind retained. Grouping was recomputed across all sources used by this score draft; do not concatenate older banks without regrouping. A 2,560-token budget covers the measured 2,294-token maximum before further review edits.

# User correction: actual PDF requirements govern review readiness

- The user confirms all labels reviewed and both Jibran and Alishba checked final-test cases; explicitly says not to request dates or other items absent from the project. Respect this newer instruction over earlier stricter tooling notes above. Do not ask again for review dates, individual row allocation or separate-reviewer metadata.
- `Project_Guide.pdf` page 4 ?6.1 requires 300 examples, six dimensions/all levels, 60 hand-checked evaluation examples and idea separation; M10 in `Project (1).pdf` page 4 requires 300 training examples. No date/two-reviewer rule or per-dimension-by-split score quota/percentage ceiling is specified. The implemented reading checks all six dimensions and score levels across training; per-dimension gaps remain documented as limitations.
- Default export/training uses `validate_project_three_way`. Keep schema, real citation, forbidden verdict-set, 300-train/60-checked-test and split-isolation safeguards. The old stricter `validate_three_way` is an optional diagnostic. Do not represent tool-added thresholds as course requirements or fabricate labels to fill them.
- Current reviewed snapshot: `data/training/scorer-natural-v4-reviewed` with 672/156/144 rows. User attestation is the review provenance; original AI labeler remains Codex. Dates stay null; test checked_by records both actual students, without inventing independent review timing or row authorship. Both locally edited workbooks and all old drafts stay untouched. No GPU run or accuracy improvement is claimed.
