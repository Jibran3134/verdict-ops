"""Bootstrap and operate the private, local VerdictOps delivery service."""

import argparse
import base64
import json
import re
import secrets
import subprocess
import sys
from pathlib import Path

import httpx
import yaml

ROOT = Path(__file__).resolve().parent.parent
SECRETS = ROOT / ".secrets" / "jenkins"
URL = "http://localhost:8090"
KUBE = ROOT / ".secrets" / "kubeconfig.yaml"
IMAGES = {
    "JENKINS_IMAGE": "jenkins/jenkins:lts-jdk21",
    "JAVA_IMAGE": "jenkins/inbound-agent:jdk21",
    "NODE_IMAGE": "node:24-bookworm-slim",
    "DOCKER_IMAGE": "docker:29-cli",
    "REGISTRY_IMAGE": "registry:3",
}


def run(*args, **kwargs):
    return subprocess.run(list(args), cwd=ROOT, check=True, **kwargs)


def captured(*args):
    return run(*args, capture_output=True, text=True).stdout.strip()


def kube(*args, **kwargs):
    return run("kubectl", "--kubeconfig", str(KUBE), "-n", "idea-validator", *args, **kwargs)


def exists(name):
    return subprocess.run(["docker", "inspect", name], capture_output=True).returncode == 0


def prepare(branch):
    sys.path.insert(0, str(ROOT / "data/runtime/bootstrapdeps"))
    import bcrypt

    SECRETS.mkdir(parents=True, exist_ok=True)
    for filename in ("admin-password", "registry-password"):
        path = SECRETS / filename
        if not path.exists():
            path.write_text(secrets.token_urlsafe(32), encoding="utf-8")
    key = SECRETS / "github-key"
    if not key.exists():
        run("ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", str(key), "-C", "verdictops-jenkins-readonly")
    existing = json.loads(captured("gh", "api", "repos/Jibran3134/verdict-ops/keys"))
    public = key.with_suffix(".pub").read_text().strip()
    if not any(entry["key"].split()[:2] == public.split()[:2] for entry in existing):
        payload = {"title": "VerdictOps local Jenkins read-only", "key": public, "read_only": True}
        run("gh", "api", "repos/Jibran3134/verdict-ops/keys", "--method", "POST", "--input", "-",
            input=json.dumps(payload), text=True, capture_output=True)
    metadata = json.loads(captured("gh", "api", "meta"))
    (SECRETS / "github-known-hosts").write_text(
        "\n".join("github.com,[ssh.github.com]:443 " + key for key in metadata["ssh_keys"]) + "\n", encoding="utf-8"
    )
    (SECRETS / "settings.json").write_text(json.dumps({
        "repository": "ssh://git@ssh.github.com:443/Jibran3134/verdict-ops.git", "branch": branch,
    }), encoding="utf-8")
    kube("apply", "-f", "infra/jenkins/rbac.yaml")
    token = kube("create", "token", "verdictops-delivery", "--duration=168h", capture_output=True, text=True).stdout.strip()
    owner = yaml.safe_load(KUBE.read_text())
    ca = owner["clusters"][0]["cluster"]["certificate-authority-data"]
    config = {
        "apiVersion": "v1", "kind": "Config",
        "clusters": [{"name": "local", "cluster": {"server": "https://k3d-verdictops-server-0:6443", "tls-server-name": "localhost", "certificate-authority-data": ca}}],
        "users": [{"name": "delivery", "user": {"token": token}}],
        "contexts": [{"name": "delivery", "context": {"cluster": "local", "user": "delivery", "namespace": "idea-validator"}}],
        "current-context": "delivery",
    }
    (SECRETS / "kubeconfig.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
    password = (SECRETS / "registry-password").read_text().strip()
    (SECRETS / "registry.htpasswd").write_bytes(b"verdictops:" + bcrypt.hashpw(password.encode(), bcrypt.gensalt()) + b"\n")
    auth = base64.b64encode(("verdictops:" + password).encode()).decode()
    secret = {
        "apiVersion": "v1", "kind": "Secret", "metadata": {"name": "verdictops-registry"},
        "type": "kubernetes.io/dockerconfigjson",
        "stringData": {".dockerconfigjson": json.dumps({"auths": {"localhost:5055": {"auth": auth}}})},
    }
    kube("apply", "-f", "-", input=yaml.safe_dump(secret), text=True, capture_output=True)
    roles = __import__("scripts.manage", fromlist=["ROLES"]).ROLES
    for role in roles:
        kube("patch", "deployment/" + role, "--type=strategic", "-p",
             json.dumps({"spec": {"template": {"spec": {"imagePullSecrets": [{"name": "verdictops-registry"}]}}}}),
             capture_output=True, text=True)
    registry_hosts = SECRETS / "registry-hosts.toml"
    registry_hosts.write_text('server = "http://verdictops-registry:5000"\n[host."http://verdictops-registry:5000"]\n  capabilities = ["pull", "resolve"]\n', encoding="utf-8")
    destination = "/var/lib/rancher/k3s/agent/etc/containerd/certs.d/localhost:5055"
    run("docker", "exec", "k3d-verdictops-server-0", "mkdir", "-p", destination)
    run("docker", "cp", str(registry_hosts), "k3d-verdictops-server-0:" + destination + "/hosts.toml")
    pins_path = Path("config/jenkins-images.json")
    if pins_path.exists():
        pins = json.loads(pins_path.read_text())
    else:
        pins = {}
        for name, image in IMAGES.items():
            pins[name] = json.loads(captured("docker", "image", "inspect", image))[0]["RepoDigests"][0]
        response = httpx.get("https://dl.k8s.io/release/v1.35.5/bin/linux/amd64/kubectl.sha256", follow_redirects=True)
        response.raise_for_status()
        pins["KUBECTL_SHA256"] = response.text.strip()
    if not re.fullmatch(r"[a-f0-9]{64}", pins["KUBECTL_SHA256"]):
        raise ValueError("Invalid official kubectl checksum")
    pins_path.write_text(json.dumps(pins, indent=2) + "\n", encoding="utf-8")
    print("Prepared ignored credentials, read-only deploy key, namespace RBAC, registry trust, and image pins.")


def build(component):
    pins = json.loads(Path("config/jenkins-images.json").read_text())
    keys = ["JENKINS_IMAGE"] if component == "controller" else ["JAVA_IMAGE", "NODE_IMAGE", "DOCKER_IMAGE", "KUBECTL_SHA256"]
    args = ["docker", "build", "-f", f"infra/jenkins/{component}.Dockerfile", "-t", f"verdictops-jenkins-{component}:local"]
    for key in keys:
        args.extend(["--build-arg", key + "=" + pins[key]])
    run(*args, ".")


def start(component):
    name = "verdictops-registry" if component == "registry" else "verdictops-jenkins" + ("-agent" if component == "agent" else "")
    if exists(name):
        if component == "controller":
            # Jenkins preserves init scripts in its home volume; rebuilding the
            # image alone does not replace a stale script in an existing home.
            run("docker", "cp", str(ROOT / "infra/jenkins/bootstrap.groovy"),
                name + ":/var/jenkins_home/init.groovy.d/verdictops.groovy")
        run("docker", "start", name)
        return
    args = ["docker", "run", "-d", "--name", name, "--restart", "unless-stopped", "--network", "k3d-verdictops"]
    if component == "registry":
        pins = json.loads(Path("config/jenkins-images.json").read_text())
        args += ["-p", "127.0.0.1:5055:5000", "-v", "verdictops-registry:/var/lib/registry",
                 "--mount", f"type=bind,source={SECRETS / 'registry.htpasswd'},target=/auth/htpasswd,readonly",
                 "-e", "REGISTRY_AUTH=htpasswd", "-e", "REGISTRY_AUTH_HTPASSWD_REALM=VerdictOps",
                 "-e", "REGISTRY_AUTH_HTPASSWD_PATH=/auth/htpasswd", pins["REGISTRY_IMAGE"]]
    elif component == "controller":
        args += ["-p", "127.0.0.1:8090:8080", "--memory", "1536m", "-v", "verdictops-jenkins-home:/var/jenkins_home",
                 "--mount", f"type=bind,source={SECRETS},target=/run/bootstrap", "verdictops-jenkins-controller:local"]
    else:
        args += ["--init", "--memory", "2g", "--group-add", "0", "-v", "verdictops-jenkins-workspace:/home/jenkins/agent",
                 "--mount", "type=bind,source=/var/run/docker.sock,target=/var/run/docker.sock",
                 "--mount", f"type=bind,source={SECRETS / 'agent-secret'},target=/run/agent-secret,readonly",
                 "verdictops-jenkins-agent:local"]
    run(*args)


def client():
    return httpx.Client(base_url=URL, auth=("admin", (SECRETS / "admin-password").read_text().strip()), timeout=60, trust_env=False)


def trigger(deploy, nightly, minimum):
    with client() as api:
        crumb = api.get("/crumbIssuer/api/json")
        crumb.raise_for_status()
        api.headers[crumb.json()["crumbRequestField"]] = crumb.json()["crumb"]
        response = api.post("/job/verdictops/buildWithParameters", data={
            "DEPLOY": str(deploy).lower(), "RUN_NIGHTLY": str(nightly).lower(), "MINIMUM_RECALL": minimum,
        })
        response.raise_for_status()
        print(response.headers.get("location", "Build queued"))


def status():
    with client() as api:
        response = api.get('/job/verdictops/api/json?tree=builds[number,result,building,url],queueItem[id]')
        response.raise_for_status()
        print(json.dumps(response.json(), indent=2))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=["prepare", "build", "start", "status", "trigger"])
    parser.add_argument("--branch", default="main")
    parser.add_argument("--component", choices=["controller", "agent", "registry"], default="controller")
    parser.add_argument("--deploy", action="store_true")
    parser.add_argument("--nightly", action="store_true")
    parser.add_argument("--minimum-recall", default="")
    args = parser.parse_args()
    if args.command == "prepare":
        prepare(args.branch)
    elif args.command == "build":
        build(args.component)
    elif args.command == "start":
        start(args.component)
    elif args.command == "trigger":
        trigger(args.deploy, args.nightly, args.minimum_recall)
    else:
        status()


if __name__ == "__main__":
    main()
