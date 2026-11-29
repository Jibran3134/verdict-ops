"""Bootstrap main, then put the implementation on a reviewable feature branch."""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def git(*args, capture=False):
    return subprocess.run(["git", *args], cwd=ROOT, check=True, text=True, capture_output=capture)


def main():
    existing = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"], cwd=ROOT, capture_output=True, text=True
    )
    if existing.returncode == 0:
        raise SystemExit("Repository already has commits; refusing to bootstrap over existing history.")
    readme = ROOT / "README.md"
    implementation_readme = readme.read_bytes()
    try:
        readme.write_text(
            "# VerdictOps\n\nCS4032 project discovery and validation.\n\n"
            "The initial implementation is developed on a feature branch for review.\n"
        )
        git("add", "--", ".gitignore", "README.md")
        git("commit", "-m", "chore: initialize VerdictOps repository")
    finally:
        readme.write_bytes(implementation_readme)
    git("switch", "-c", "feat/initial-implementation")
    git(
        "add",
        "--",
        ".dockerignore",
        ".env.example",
        ".github",
        "Dockerfile",
        "Jenkinsfile",
        "docker-compose.yml",
        "README.md",
        "app",
        "config",
        "data/snapshots",
        "docs",
        "eval",
        "jobs",
        "k8s",
        "pyproject.toml",
        "requirements.txt",
        "requirements-dev.txt",
        "requirements-ml.txt",
        "requirements-e2e.txt",
        "rubrics",
        "schemas",
        "scripts",
        "services",
        "tests",
        "ui",
    )
    files = git("diff", "--cached", "--name-only", "-z", capture=True).stdout.split("\0")
    forbidden = re.compile(
        rb"sk-(?:proj-)?[A-Za-z0-9_-]{24,}|gh[pousr]_[A-Za-z0-9]{25,}|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    )
    for filename in filter(None, files):
        if filename == ".env" or filename.startswith((".secrets/", "data/runtime/")):
            raise SystemExit("A runtime/secret path was accidentally staged")
        if forbidden.search((ROOT / filename).read_bytes()):
            raise SystemExit("Possible credential found in staged file: " + filename)
    git("diff", "--cached", "--check")
    git("commit", "-m", "feat: implement evidence-backed project discovery and validation")
    print("Implementation commit:", git("rev-parse", "--short=12", "HEAD", capture=True).stdout.strip())


if __name__ == "__main__":
    main()
