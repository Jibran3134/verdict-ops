# Local CI/CD

GitHub Actions verifies each implementation PR: backend tests, lint, typing, retrieval gate, manifests, frontend build/tests/audit, representative container builds and a fixable-critical image scan. Protected `main` requires the `backend`, `frontend`, and `containers` jobs, strict branch freshness and resolved conversations. On 5 December 2026 the user explicitly requested removal of review approval as a merge condition. Repository auto-merge is enabled; use `gh pr merge <number> --auto --merge` after pushing a feature PR. Do not bypass failing checks. Genuine peer review remains required by the project guide for academic submission.

Jenkins is available at **http://localhost:8090**. Username: `admin`. Its generated password is in the ignored `.secrets/jenkins/admin-password` file. The controller has zero executors; builds run on a separate agent. Jenkins and the authenticated registry bind only to loopback on ports 8090 and 5055. The existing application remains at http://localhost:8088. Local triggers run while this machine and Docker Desktop are running.

The `verdictops` job checks out the private repository with a read-only deploy key, runs backend/retrieval/frontend checks, builds all module images, scans the shared runtime image for fixable critical vulnerabilities, pushes commit-SHA tags, rolls out the existing namespace, and smoke-tests the real service graph. Failed checks stop before deployment. Failed releases restore their exact previous image references and save a rollback receipt.

This is a trusted local development service. The agent has Docker daemon access; only trusted project code belongs in this job. The registry uses authenticated HTTP on the project Docker network and loopback, intended for this local setup. An Internet-accessible installation needs TLS and a dedicated build host. Namespace-scoped delivery credentials cannot read Kubernetes secrets or cluster nodes; deployment permissions still allow running application code in that namespace.

## Branch and triggers

Bootstrap now defaults to protected `main`. The live job was verified to use `*/main`, and verification build #10 passed backend/retrieval and frontend checks with deployment disabled. The pipeline delivers to the local development cluster when DEPLOY is enabled. It does not merge PRs or bypass main protection. The earlier bootstrap branch and deployment receipts are historical.

SCM is polled every five minutes. The nightly trigger runs around 02:00 Asia/Karachi and skips image building/deployment. It instead collects a bounded sample of ten records per public source, indexes the KB, and evaluates the actual running retrieval service. Reports retain the pending human-label status; no model training or human verdict results are invented.

After the initial merge, run `prepare --branch main`, then restart the idle controller to select protected `main` as the delivery source. Do not restart Jenkins during a build. At the 5 December audit Docker Desktop's Linux engine was unavailable; historical Jenkins receipts do not establish current delivery health.

## Reproduce on this machine

Requires the existing isolated `verdictops` k3d cluster, Docker, kubectl, GitHub CLI authentication with permission to add a read-only deploy key, Python 3.12+, and OpenSSH `ssh-keygen`. The original namespace and application Secrets are bootstrapped independently with `scripts.manage`.

```powershell
python -m pip install -r requirements-ci-bootstrap.txt
python -m scripts.jenkins prepare
python -m scripts.jenkins start --component registry
python -m scripts.jenkins build --component controller
python -m scripts.jenkins start --component controller
# Wait for Jenkins startup and .secrets/jenkins/agent-secret to be created.
python -m scripts.jenkins build --component agent
python -m scripts.jenkins start --component agent
python -m scripts.jenkins trigger --deploy
python -m scripts.jenkins status
```

Base images and kubectl checksum are pinned in `config/jenkins-images.json`; all 71 installed Jenkins plugins are locked in `infra/jenkins/plugins.lock`. GitHub SSH host keys come from GitHub's authenticated metadata API. Admin password, deploy key, registry credentials, agent secret and delivery kubeconfig remain ignored.

The delivery token requests a seven-day lifetime. To renew, run `prepare` and restart the controller when idle so Jenkins reloads the file credential. Keep the ignored secrets and named volumes if restarting the machine; recreating the controller home loses its build history and identity. `start` preserves existing containers and volumes.

## Verification commands

```powershell
# Genuine quality-gate failure; no deployment. The measured lexical recall is 0.90.
python -m scripts.jenkins trigger --minimum-recall 1.0
# Normal delivery using the stored 0.75 floor.
python -m scripts.jenkins trigger --deploy
# Exercise the nightly path immediately without waiting until 02:00.
python -m scripts.jenkins trigger --nightly
```

The isolated PR #2 raised the floor to 1.0 and demonstrated a failing GitHub Actions gate while frontend/container checks passed. It was closed without merging; the application branch retains 0.75. The [receipt](validation/github-quality-gate.json) links to the actual run. This is explicit fault-injection evidence, not teammate contribution or review.

Pipeline artifacts include test XML, retrieval results, release/rollback receipts and actual nightly source/evaluation logs. See Jenkins build pages for authoritative execution results. A script or a configured schedule alone is not evidence that a run succeeded.

Official references: [Jenkins Docker installation](https://www.jenkins.io/doc/book/installing/docker/), [Pipeline syntax and triggers](https://www.jenkins.io/doc/book/pipeline/syntax/), [agent secrets read from files](https://github.com/jenkinsci/remoting/blob/master/docs/inbound-agent.md).
