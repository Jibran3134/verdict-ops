# Development and delivery

- Follow the user's standing instruction to commit completed development work in small, purposeful conventional commits and push feature branches.
- Use pull requests to merge into `main`. Enable automatic merging after the required `backend`, `frontend`, and `containers` checks pass. Do not ask the user for review or merge approval.
- Keep required checks, strict branch freshness, conversation resolution, and protection against direct/force pushes. Never bypass a failed check to merge.
- Diagnose and fix failed checks before merging. Verify checks on the resulting `main` commit as well.
- GitHub review approval is not a merge requirement at the user's request. Real teammate reviews and contributions remain separate academic requirements; never fabricate them or use the teammate's credentials to simulate review.
- Keep secrets, local runtime state, and model weights out of Git. Preserve existing work and record evidence accurately; scripts and AI drafts do not establish completed experiments or human review.
- After the initial merge, configure Jenkins delivery to track `main` when the local Jenkins and Kubernetes services are available. Report unavailable services honestly.
