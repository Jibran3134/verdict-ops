"""Cross-platform local build/deployment helper. Secrets never appear in command arguments."""

import argparse
import json
import secrets
import subprocess
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
ROLES = [
    "gateway",
    "profile",
    "orchestrator",
    "scouts",
    "tools",
    "kb",
    "analyst",
    "ideation",
    "validators",
    "scorer",
    "verdict",
    "critic",
    "agentops",
    "ingestion",
    "ui",
]
IMAGE_ROLES = [*ROLES, "model-runtime"]


def run(args, **kwargs):
    return subprocess.run(args, cwd=ROOT, check=True, **kwargs)


def env_file():
    path = ROOT / ".env"
    if not path.exists():
        text = (ROOT / ".env.example").read_text(encoding="utf-8")
        text = text.replace("INTERNAL_TOKEN=\n", "INTERNAL_TOKEN=" + secrets.token_urlsafe(40) + "\n")
        text += "POSTGRES_PASSWORD=" + secrets.token_urlsafe(24) + "\n"
        path.write_text(text, encoding="utf-8")
        print("Created ignored .env with randomly generated local secrets.")
    values = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip() and not line.lstrip().startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key] = value.strip()
    return values


def kubeconfig():
    folder = ROOT / ".secrets"
    folder.mkdir(exist_ok=True)
    path = folder / "kubeconfig.yaml"
    if not path.exists():
        content = run(["k3d", "kubeconfig", "get", "verdictops"], capture_output=True, text=True).stdout
        path.write_text(content, encoding="utf-8")
    return str(path)


def kubectl(*args, **kwargs):
    return run(["kubectl", "--kubeconfig", kubeconfig(), *args], **kwargs)


def build(tag="dev", semantic=True):
    run(["docker", "build", "--target", "runtime", "-t", f"verdictops-base:{tag}", "."])
    for role in IMAGE_ROLES:
        if role == "kb" and not semantic:
            # Keep the normal image name but explicitly use the feature-only baseline recipe.
            run(
                [
                    "docker",
                    "build",
                    "--build-arg",
                    f"BASE_IMAGE=verdictops-base:{tag}",
                    "-f",
                    "services/analyst/Dockerfile",
                    "-t",
                    f"verdictops-kb:{tag}",
                    ".",
                ]
            )
        else:
            run(
                [
                    "docker",
                    "build",
                    "--build-arg",
                    f"BASE_IMAGE=verdictops-base:{tag}",
                    "-f",
                    f"services/{role}/Dockerfile",
                    "-t",
                    f"verdictops-{role}:{tag}",
                    ".",
                ]
            )


def deploy(tag="dev"):
    values = env_file()
    kubectl(
        "apply",
        "-f",
        "-",
        input=yaml.safe_dump(
            {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": "idea-validator"}}
        ),
        text=True,
    )
    password = values["POSTGRES_PASSWORD"]
    payload = {
        "apiVersion": "v1",
        "kind": "Secret",
        "metadata": {"name": "app-secrets", "namespace": "idea-validator"},
        "type": "Opaque",
        "stringData": {
            "POSTGRES_PASSWORD": password,
            "INTERNAL_TOKEN": values["INTERNAL_TOKEN"],
            "DATABASE_URL": f"postgresql+psycopg://verdictops:{password}@postgres:5432/verdictops",
            "HOSTED_API_KEY": values.get("HOSTED_API_KEY", ""),
            "HOSTED_MODEL": values.get("HOSTED_MODEL", ""),
        },
    }
    kubectl("apply", "-f", "-", input=yaml.safe_dump(payload), text=True)
    run(["k3d", "image", "import", "-c", "verdictops", *[f"verdictops-{r}:{tag}" for r in ROLES]])
    for file in ("workloads.yaml", "network-policies.yaml"):
        content = (ROOT / "k8s" / file).read_text(encoding="utf-8")
        if tag != "dev":
            content = content.replace(":dev", ":" + tag)
        kubectl("apply", "-f", "-", input=content, text=True)
    for role in ("postgres", "redis"):
        kubectl("rollout", "status", f"statefulset/{role}", "-n", "idea-validator", "--timeout=180s")
    for role in ROLES:
        kubectl(
            "rollout",
            "status",
            f"deployment/{role}",
            "-n",
            "idea-validator",
            "--timeout=600s" if role == "kb" else "--timeout=240s",
        )
    job_objects = list(yaml.safe_load_all((ROOT / "k8s/jobs.yaml").read_text(encoding="utf-8")))
    for obj in job_objects:
        if obj["kind"] == "Job":
            obj["metadata"]["name"] = "evaluation-" + secrets.token_hex(3)
        content = yaml.safe_dump(obj).replace(":dev", ":" + tag)
        kubectl("apply", "-f", "-", input=content, text=True)
    print("Local Kubernetes application: http://localhost:8088")


def network_test():
    command = (
        "import urllib.request; urllib.request.urlopen('https://example.com', timeout=6); print('EGRESS_OK')"
    )
    outcomes = {}
    for role in ("verdict", "tools"):
        p = subprocess.run(
            [
                "kubectl",
                "--kubeconfig",
                kubeconfig(),
                "exec",
                "-n",
                "idea-validator",
                f"deployment/{role}",
                "--",
                "python",
                "-c",
                command,
            ],
            cwd=ROOT,
            capture_output=True,
            text=True,
        )
        outcomes[role] = "allowed" if p.returncode == 0 else "blocked"
    print(json.dumps(outcomes, indent=2))
    if outcomes != {"verdict": "blocked", "tools": "allowed"}:
        raise SystemExit("NetworkPolicy verification failed")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=["init", "build", "deploy", "status", "network-test"])
    p.add_argument("--tag", default="dev")
    p.add_argument("--without-semantic", action="store_true")
    args = p.parse_args()
    if args.action == "init":
        env_file()
    elif args.action == "build":
        build(args.tag, not args.without_semantic)
    elif args.action == "deploy":
        deploy(args.tag)
    elif args.action == "status":
        kubectl("get", "pods", "-n", "idea-validator", "-o", "wide")
    else:
        network_test()


if __name__ == "__main__":
    main()
