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
- Start manual dataset review from `artifacts/YC-Pilot-Audited-Review.xlsx` and `data/training/yc-pilot-audited-v2`; preserve the original v1 pilot. The audited pilot fits 2,048 tokens but remains too small and lacks numeric anchors. AI audits/source matching never count as human checks. Expand diverse cases before training and reserve final-test families separately from the trainer's validation set.
