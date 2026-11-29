"""Roll out immutable images, smoke test, and undo changed deployments on failure."""

import argparse
import subprocess
import sys
from pathlib import Path

from scripts.manage import ROLES


def kubectl(*args, **kwargs):
    return subprocess.run(["kubectl", "-n", "idea-validator", *args], check=True, **kwargs)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--registry", required=True)
    p.add_argument("--tag", required=True)
    p.add_argument("--url", required=True)
    args = p.parse_args()
    # Bootstrap Secrets/namespace independently; never generate production secrets in CI logs.
    changed = []
    try:
        for role in ROLES:
            image = f"{args.registry.rstrip('/')}/verdictops-{role}:{args.tag}"
            kubectl("set", "image", f"deployment/{role}", f"{role}={image}")
            changed.append(role)
        for role in changed:
            kubectl("rollout", "status", f"deployment/{role}", "--timeout=240s")
        subprocess.run([sys.executable, "-m", "scripts.smoke", "--url", args.url], check=True)
        job = Path("k8s/jobs.yaml").read_text(encoding="utf-8")
        for role in ("scouts", "ingestion"):
            job = job.replace(
                f"verdictops-{role}:dev", f"{args.registry.rstrip('/')}/verdictops-{role}:{args.tag}"
            )
        # Job templates are immutable; update only CronJobs, create evaluation Jobs by unique run name.
        import yaml

        cronjobs = [obj for obj in yaml.safe_load_all(job) if obj and obj["kind"] == "CronJob"]
        kubectl("apply", "-f", "-", input=yaml.safe_dump_all(cronjobs), text=True)
    except (subprocess.CalledProcessError, OSError):
        for role in changed:
            subprocess.run(
                ["kubectl", "-n", "idea-validator", "rollout", "undo", f"deployment/{role}"], check=False
            )
        raise


if __name__ == "__main__":
    main()
