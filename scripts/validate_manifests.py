from pathlib import Path

import yaml


def main():
    count = 0
    for path in Path("k8s").glob("*.yaml"):
        for obj in yaml.safe_load_all(path.read_text()):
            if obj:
                assert obj.get("apiVersion") and obj.get("kind") and obj.get("metadata", {}).get("name"), path
                if obj["kind"] == "Deployment":
                    container = obj["spec"]["template"]["spec"]["containers"][0]
                    assert all(
                        k in container
                        for k in ("readinessProbe", "livenessProbe", "resources", "securityContext")
                    )
                    assert ":latest" not in container["image"]
                    exposed = {p["containerPort"] for p in container["ports"]}
                    for kind in ("readinessProbe", "livenessProbe", "startupProbe"):
                        probe = container.get(kind, {})
                        if "httpGet" in probe:
                            assert probe["httpGet"]["port"] in exposed, (path, obj["metadata"]["name"], kind)
                count += 1
    print(f"Validated basic structure and workload requirements for {count} Kubernetes objects.")


if __name__ == "__main__":
    main()
