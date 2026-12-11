"""Generate reproducible module Dockerfiles, Compose, Kubernetes, and rubric files."""

import json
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
]


def write(path, value):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(value, encoding="utf-8")


def main():
    pinned_path = ROOT / "config/base-images.json"
    pinned = json.loads(pinned_path.read_text()) if pinned_path.exists() else {}
    for role in ROLES:
        write(
            f"services/{role}/Dockerfile",
            f"ARG BASE_IMAGE=verdictops-base:dev\nFROM ${{BASE_IMAGE}}\n"
            f"ENV SERVICE_ROLE={role}\nLABEL org.verdictops.module={role}\n",
        )
    write(
        "services/kb/Dockerfile",
        "ARG BASE_IMAGE=verdictops-base:dev\n"
        f"FROM {pinned.get('python', 'python:3.12-slim')} AS semantic\n"
        "WORKDIR /deps\nCOPY requirements.txt .\n"
        "RUN pip install --no-cache-dir --prefix=/semantic -r requirements.txt fastembed==0.9.1\n"
        "ENV PYTHONPATH=/semantic/lib/python3.12/site-packages\n"
        "RUN mkdir -p /models && python -c \"from fastembed import TextEmbedding; TextEmbedding('BAAI/bge-small-en-v1.5', cache_dir='/models')\"\n"
        "FROM ${BASE_IMAGE}\nUSER root\n"
        "COPY --from=semantic /semantic /usr/local\n"
        "COPY --from=semantic --chown=app:app /models /models\n"
        "USER app\nENV SERVICE_ROLE=kb SEMANTIC_MODEL=BAAI/bge-small-en-v1.5\n",
    )
    rubric_anchors = {
        "demand_pain": [
            "No supported problem",
            "One weak mention",
            "Occasional problem",
            "Recurring problem in several independent records",
            "Strong recurring pain across platforms",
            "Widespread recurring pain with historical growth evidence",
        ],
        "competition": [
            "Dominant direct clones",
            "Many strong direct competitors",
            "Crowded market",
            "Several competitors but a reachable segment",
            "Few direct competitors",
            "No strong direct competitor in adequately covered evidence",
        ],
        "differentiation": [
            "Exact same-user clone",
            "Cosmetic changes",
            "Minor workflow improvement",
            "Clear unmet feature or narrower customer gap",
            "Strong distinct workflow",
            "Multiple independently supported unmet needs served distinctly",
        ],
        "feasibility": [
            "Cannot fit hours or compute",
            "Major skill/time shortfall",
            "Several substantial constraints",
            "Fits with limited margin",
            "Fits with reasonable margin",
            "Fits hours, skills and compute with substantial margin",
        ],
        "risk": [
            "Legal or safety blocker",
            "Major privacy/safety/platform dependency",
            "Several material risks",
            "Manageable risks with mitigation",
            "Low residual risk",
            "No material concern after an explicit evidence-backed assessment",
        ],
        "learning": [
            "No alignment or demonstrable outcome",
            "Minimal new learning",
            "Some relevant skills",
            "Relevant skills and a demonstrable artifact",
            "Strong skill development and portfolio story",
            "Excellent goal alignment and distinctive demonstrable work",
        ],
    }
    for dimension, anchors in rubric_anchors.items():
        rubric = {
            "dimension": dimension,
            "version": "v1",
            "scale": [0, 5],
            "higher_is_better": True,
            "anchors": {str(i): a for i, a in enumerate(anchors)},
            "evidence_rule": "Every non-null score must cite real supplied evidence IDs. Unsupported judgments abstain.",
            "examples": [
                {
                    "score": i,
                    "illustration": anchor,
                    "note": "Rubric anchor illustration; not a human-labeled training example.",
                }
                for i, anchor in enumerate(anchors)
            ],
        }
        write(f"rubrics/{dimension}.json", json.dumps(rubric, indent=2))
    from app import schemas

    for name in (
        "Profile",
        "IdeaInput",
        "Evidence",
        "DimensionScore",
        "VerdictInput",
        "VerdictOutput",
        "CardInput",
    ):
        write(f"schemas/{name}.json", json.dumps(getattr(schemas, name).model_json_schema(), indent=2))

    common_env = {
        "DATABASE_URL": "postgresql+psycopg://verdictops:${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD}@postgres:5432/verdictops",
        "SERVICE_MODE": "distributed",
        "INTERNAL_TOKEN": "${INTERNAL_TOKEN:?Set INTERNAL_TOKEN}",
        "MODEL_MODE": "${MODEL_MODE:-features}",
        "REDIS_URL": "redis://redis:6379/0",
        "HOSTED_API_KEY": "${HOSTED_API_KEY:-}",
        "HOSTED_MODEL": "${HOSTED_MODEL:-}",
        "COOKIE_SECURE": "${COOKIE_SECURE:-false}",
        "PUBLIC_ORIGIN": "http://localhost:8080",
    }
    services = {
        "postgres": {
            "image": "pgvector/pgvector:0.8.0-pg17",
            "environment": {
                "POSTGRES_USER": "verdictops",
                "POSTGRES_DB": "verdictops",
                "POSTGRES_PASSWORD": "${POSTGRES_PASSWORD:?Set POSTGRES_PASSWORD}",
            },
            "volumes": ["postgres-data:/var/lib/postgresql/data"],
            "healthcheck": {
                "test": ["CMD-SHELL", "pg_isready -U verdictops"],
                "interval": "5s",
                "timeout": "5s",
                "retries": 20,
            },
        },
        "redis": {
            "image": "redis:7.4.2-alpine",
            "command": ["redis-server", "--maxmemory", "64mb", "--maxmemory-policy", "allkeys-lru"],
            "healthcheck": {
                "test": ["CMD", "redis-cli", "ping"],
                "interval": "5s",
                "timeout": "3s",
                "retries": 10,
            },
        },
    }
    for role in ROLES:
        services[role] = {
            "build": {"context": ".", "dockerfile": f"services/{role}/Dockerfile"},
            "image": f"verdictops-{role}:${{TAG:-dev}}",
            "environment": {**common_env, "SERVICE_ROLE": role},
            "depends_on": {"postgres": {"condition": "service_healthy"}},
            "healthcheck": {
                "test": [
                    "CMD",
                    "python",
                    "-c",
                    "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/ready')",
                ],
                "interval": "15s",
                "timeout": "5s",
                "retries": 10,
            },
            "restart": "unless-stopped",
            "security_opt": ["no-new-privileges:true"],
            "cap_drop": ["ALL"],
        }
    services["ui"] = {
        "build": {"context": ".", "dockerfile": "services/ui/Dockerfile"},
        "image": "verdictops-ui:${TAG:-dev}",
        "ports": ["127.0.0.1:8080:8080"],
        "environment": {"GATEWAY_URL": "http://gateway:8000"},
        "depends_on": ["gateway"],
    }
    services["collector"] = {
        "build": {"context": ".", "dockerfile": "services/scouts/Dockerfile"},
        "image": "verdictops-scouts:${TAG:-dev}",
        "environment": common_env,
        "profiles": ["jobs"],
        "command": ["python", "-m", "jobs.ingest", "--source", "all", "--limit", "700"],
        "depends_on": {"postgres": {"condition": "service_healthy"}},
    }
    write(
        "docker-compose.yml",
        yaml.safe_dump(
            {"name": "verdictops", "services": services, "volumes": {"postgres-data": {}}}, sort_keys=False
        ),
    )

    objects = [
        {"apiVersion": "v1", "kind": "Namespace", "metadata": {"name": "idea-validator"}},
        {
            "apiVersion": "v1",
            "kind": "ConfigMap",
            "metadata": {"name": "app-config", "namespace": "idea-validator"},
            "data": {
                "SERVICE_MODE": "distributed",
                "MODEL_MODE": "features",
                "COOKIE_SECURE": "false",
                "REDIS_URL": "redis://redis:6379/0",
            },
        },
        {
            "apiVersion": "v1",
            "kind": "ConfigMap",
            "metadata": {"name": "verdict-config", "namespace": "idea-validator"},
            "data": {"verdict.json": (ROOT / "config/verdict.json").read_text(encoding="utf-8")},
        },
    ]
    for role in ROLES + ["ui"]:
        port = 8080 if role == "ui" else 8000
        container = {
            "name": role,
            "image": f"verdictops-{role}:dev",
            "imagePullPolicy": "IfNotPresent",
            "ports": [{"containerPort": port}],
            "envFrom": [{"configMapRef": {"name": "app-config"}}, {"secretRef": {"name": "app-secrets"}}],
            "env": [{"name": "SERVICE_ROLE", "value": role}],
            "resources": {
                "requests": {"cpu": "50m", "memory": "96Mi"},
                "limits": {"cpu": "500m", "memory": "384Mi"},
            },
            "readinessProbe": {
                "httpGet": {"path": "/ready", "port": port},
                "initialDelaySeconds": 8,
                "periodSeconds": 5,
            },
            "livenessProbe": {
                "httpGet": {"path": "/health", "port": port},
                "initialDelaySeconds": 20,
                "periodSeconds": 15,
            },
            "securityContext": {
                "runAsNonRoot": True,
                "runAsUser": 10001 if role != "ui" else 101,
                "allowPrivilegeEscalation": False,
                "capabilities": {"drop": ["ALL"]},
            },
        }
        if role == "ui":
            container["env"] = [{"name": "GATEWAY_URL", "value": "http://gateway:8000"}]
            container.pop("envFrom", None)
        if role == "kb":
            container["resources"] = {
                "requests": {"cpu": "500m", "memory": "512Mi"},
                "limits": {"cpu": "2000m", "memory": "1Gi"},
            }
            container["startupProbe"] = {
                "httpGet": {"path": "/ready", "port": 8000},
                "periodSeconds": 5,
                "failureThreshold": 180,
            }
        container.setdefault(
            "startupProbe",
            {"httpGet": {"path": "/ready", "port": port}, "periodSeconds": 3, "failureThreshold": 40},
        )
        spec = {"containers": [container], "securityContext": {"seccompProfile": {"type": "RuntimeDefault"}}}
        if role == "verdict":
            spec["volumes"] = [{"name": "rules", "configMap": {"name": "verdict-config"}}]
            container["volumeMounts"] = [
                {
                    "name": "rules",
                    "mountPath": "/app/config/verdict.json",
                    "subPath": "verdict.json",
                    "readOnly": True,
                }
            ]
        if role == "agentops":
            spec["volumes"] = [{"name": "traces", "persistentVolumeClaim": {"claimName": "trace-data"}}]
            spec["securityContext"]["fsGroup"] = 10001
            container["env"].append({"name": "TRACE_DIR", "value": "/traces"})
            container["volumeMounts"] = [{"name": "traces", "mountPath": "/traces"}]
        objects += [
            {
                "apiVersion": "apps/v1",
                "kind": "Deployment",
                "metadata": {"name": role, "namespace": "idea-validator"},
                "spec": {
                    "replicas": 1,
                    "strategy": {
                        "type": "RollingUpdate",
                        "rollingUpdate": {"maxUnavailable": 0, "maxSurge": 1},
                    },
                    "selector": {"matchLabels": {"app": role}},
                    "template": {"metadata": {"labels": {"app": role}}, "spec": spec},
                },
            },
            {
                "apiVersion": "v1",
                "kind": "Service",
                "metadata": {"name": role, "namespace": "idea-validator"},
                "spec": {"selector": {"app": role}, "ports": [{"port": port, "targetPort": port}]},
            },
        ]
    for name, image, port, volume_path in [
        ("postgres", "pgvector/pgvector:0.8.0-pg17", 5432, "/var/lib/postgresql/data"),
        ("redis", "redis:7.4.2-alpine", 6379, None),
    ]:
        c = {
            "name": name,
            "image": image,
            "ports": [{"containerPort": port}],
            "resources": {
                "requests": {"cpu": "100m", "memory": "128Mi"},
                "limits": {"cpu": "500m", "memory": "512Mi"},
            },
        }
        if name == "postgres":
            c.update(
                env=[
                    {"name": "POSTGRES_USER", "value": "verdictops"},
                    {"name": "POSTGRES_DB", "value": "verdictops"},
                    {
                        "name": "POSTGRES_PASSWORD",
                        "valueFrom": {"secretKeyRef": {"name": "app-secrets", "key": "POSTGRES_PASSWORD"}},
                    },
                ],
                volumeMounts=[{"name": "storage", "mountPath": volume_path}],
                readinessProbe={
                    "exec": {"command": ["pg_isready", "-U", "verdictops"]},
                    "initialDelaySeconds": 5,
                    "periodSeconds": 5,
                },
                livenessProbe={
                    "exec": {"command": ["pg_isready", "-U", "verdictops"]},
                    "initialDelaySeconds": 20,
                    "periodSeconds": 15,
                },
            )
        else:
            c.update(
                readinessProbe={"exec": {"command": ["redis-cli", "ping"]}, "initialDelaySeconds": 5},
                livenessProbe={"exec": {"command": ["redis-cli", "ping"]}, "initialDelaySeconds": 15},
            )
        spec = {
            "serviceName": name,
            "replicas": 1,
            "selector": {"matchLabels": {"app": name}},
            "template": {"metadata": {"labels": {"app": name}}, "spec": {"containers": [c]}},
        }
        if volume_path:
            spec["volumeClaimTemplates"] = [
                {
                    "metadata": {"name": "storage"},
                    "spec": {"accessModes": ["ReadWriteOnce"], "resources": {"requests": {"storage": "2Gi"}}},
                }
            ]
        objects += [
            {
                "apiVersion": "apps/v1",
                "kind": "StatefulSet",
                "metadata": {"name": name, "namespace": "idea-validator"},
                "spec": spec,
            },
            {
                "apiVersion": "v1",
                "kind": "Service",
                "metadata": {"name": name, "namespace": "idea-validator"},
                "spec": {"selector": {"app": name}, "ports": [{"port": port, "targetPort": port}]},
            },
        ]
    objects += [
        {
            "apiVersion": "networking.k8s.io/v1",
            "kind": "Ingress",
            "metadata": {"name": "verdictops", "namespace": "idea-validator"},
            "spec": {
                "rules": [
                    {
                        "http": {
                            "paths": [
                                {
                                    "path": "/",
                                    "pathType": "Prefix",
                                    "backend": {"service": {"name": "ui", "port": {"number": 8080}}},
                                }
                            ]
                        }
                    }
                ]
            },
        },
        {
            "apiVersion": "autoscaling/v2",
            "kind": "HorizontalPodAutoscaler",
            "metadata": {"name": "gateway", "namespace": "idea-validator"},
            "spec": {
                "scaleTargetRef": {"apiVersion": "apps/v1", "kind": "Deployment", "name": "gateway"},
                "minReplicas": 1,
                "maxReplicas": 3,
                "metrics": [
                    {
                        "type": "Resource",
                        "resource": {
                            "name": "cpu",
                            "target": {"type": "Utilization", "averageUtilization": 70},
                        },
                    }
                ],
            },
        },
    ]
    objects.append(
        {
            "apiVersion": "v1",
            "kind": "PersistentVolumeClaim",
            "metadata": {"name": "trace-data", "namespace": "idea-validator"},
            "spec": {"accessModes": ["ReadWriteOnce"], "resources": {"requests": {"storage": "1Gi"}}},
        }
    )
    write("k8s/workloads.yaml", yaml.safe_dump_all(objects, sort_keys=False))
    policies = [
        {
            "apiVersion": "networking.k8s.io/v1",
            "kind": "NetworkPolicy",
            "metadata": {"name": "default-deny", "namespace": "idea-validator"},
            "spec": {"podSelector": {}, "policyTypes": ["Ingress", "Egress"]},
        },
        {
            "apiVersion": "networking.k8s.io/v1",
            "kind": "NetworkPolicy",
            "metadata": {"name": "dns", "namespace": "idea-validator"},
            "spec": {
                "podSelector": {},
                "policyTypes": ["Egress"],
                "egress": [
                    {
                        "to": [
                            {
                                "namespaceSelector": {
                                    "matchLabels": {"kubernetes.io/metadata.name": "kube-system"}
                                },
                                "podSelector": {"matchLabels": {"k8s-app": "kube-dns"}},
                            }
                        ],
                        "ports": [{"protocol": "UDP", "port": 53}, {"protocol": "TCP", "port": 53}],
                    }
                ],
            },
        },
    ]
    # Explicit service pairs; the UI can only reach the gateway.
    links = {
        "ui": ["gateway"],
        "gateway": ["profile", "postgres", "kb", "analyst", "critic", "agentops"],
        "profile": ["postgres"],
        "orchestrator": ["postgres", "redis", "kb", "analyst", "ideation", "validators", "verdict", "scouts"],
        "validators": ["postgres", "redis", "scorer"],
        "scorer": ["postgres", "tools", "critic"],
        "tools": ["postgres"],
        "kb": ["postgres", "redis"],
        "analyst": ["postgres"],
        "ideation": ["postgres", "critic", "tools"],
        "verdict": [],
        "critic": ["postgres"],
        "agentops": ["postgres"],
        "scouts": ["tools", "postgres", "ingestion", "kb"],
        "ingestion": ["postgres"],
        "evaluation": ["postgres", "kb", "gateway"],
    }
    for source, targets in links.items():
        if targets:
            policies.append(
                {
                    "apiVersion": "networking.k8s.io/v1",
                    "kind": "NetworkPolicy",
                    "metadata": {"name": f"{source}-egress", "namespace": "idea-validator"},
                    "spec": {
                        "podSelector": {"matchLabels": {"app": source}},
                        "policyTypes": ["Egress"],
                        "egress": [
                            {"to": [{"podSelector": {"matchLabels": {"app": target}}} for target in targets]}
                        ],
                    },
                }
            )
        for target in targets:
            port = 5432 if target == "postgres" else 6379 if target == "redis" else 8000
            policies.append(
                {
                    "apiVersion": "networking.k8s.io/v1",
                    "kind": "NetworkPolicy",
                    "metadata": {"name": f"{source}-to-{target}", "namespace": "idea-validator"},
                    "spec": {
                        "podSelector": {"matchLabels": {"app": target}},
                        "policyTypes": ["Ingress"],
                        "ingress": [
                            {
                                "from": [{"podSelector": {"matchLabels": {"app": source}}}],
                                "ports": [{"protocol": "TCP", "port": port}],
                            }
                        ],
                    },
                }
            )
    policies += [
        {
            "apiVersion": "networking.k8s.io/v1",
            "kind": "NetworkPolicy",
            "metadata": {"name": "ui-entry", "namespace": "idea-validator"},
            "spec": {
                "podSelector": {"matchLabels": {"app": "ui"}},
                "policyTypes": ["Ingress"],
                "ingress": [{"ports": [{"protocol": "TCP", "port": 8080}]}],
            },
        },
        {
            "apiVersion": "networking.k8s.io/v1",
            "kind": "NetworkPolicy",
            "metadata": {"name": "tools-public-egress", "namespace": "idea-validator"},
            "spec": {
                "podSelector": {"matchLabels": {"app": "tools"}},
                "policyTypes": ["Egress"],
                "egress": [
                    {
                        "to": [
                            {
                                "ipBlock": {
                                    "cidr": "0.0.0.0/0",
                                    "except": [
                                        "10.0.0.0/8",
                                        "172.16.0.0/12",
                                        "192.168.0.0/16",
                                        "127.0.0.0/8",
                                        "169.254.0.0/16",
                                    ],
                                }
                            }
                        ],
                        "ports": [{"protocol": "TCP", "port": 443}],
                    }
                ],
            },
        },
    ]
    write("k8s/network-policies.yaml", yaml.safe_dump_all(policies, sort_keys=False))
    jobcontainer = {
        "name": "ingest",
        "image": "verdictops-scouts:dev",
        "envFrom": [{"configMapRef": {"name": "app-config"}}, {"secretRef": {"name": "app-secrets"}}],
        "command": ["python", "-m", "jobs.ingest", "--source", "all", "--limit", "100"],
        "resources": {
            "requests": {"cpu": "50m", "memory": "96Mi"},
            "limits": {"cpu": "500m", "memory": "384Mi"},
        },
        "securityContext": {
            "runAsNonRoot": True,
            "runAsUser": 10001,
            "allowPrivilegeEscalation": False,
            "capabilities": {"drop": ["ALL"]},
        },
    }
    cron = {
        "apiVersion": "batch/v1",
        "kind": "CronJob",
        "metadata": {"name": "source-ingestion", "namespace": "idea-validator"},
        "spec": {
            "schedule": "0 */6 * * *",
            "concurrencyPolicy": "Forbid",
            "jobTemplate": {
                "spec": {
                    "backoffLimit": 2,
                    "template": {
                        "metadata": {"labels": {"app": "scouts"}},
                        "spec": {"restartPolicy": "OnFailure", "containers": [jobcontainer]},
                    },
                }
            },
        },
    }
    evaluation = {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": {"name": "evaluation", "namespace": "idea-validator"},
        "spec": {
            "backoffLimit": 0,
            "template": {
                "metadata": {"labels": {"app": "evaluation"}},
                "spec": {
                    "restartPolicy": "Never",
                    "containers": [
                        {
                            **jobcontainer,
                            "name": "evaluation",
                            "image": "verdictops-ingestion:dev",
                            "command": ["python", "-m", "jobs.evaluate", "--gate"],
                        }
                    ],
                },
            },
        },
    }
    write("k8s/jobs.yaml", yaml.safe_dump_all([cron, evaluation], sort_keys=False))
    replacements = {
        "pgvector/pgvector:0.8.0-pg17": pinned.get("postgres", "pgvector/pgvector:0.8.0-pg17"),
        "redis:7.4.2-alpine": pinned.get("redis", "redis:7.4.2-alpine"),
    }
    for filename in ("docker-compose.yml", "k8s/workloads.yaml"):
        path = ROOT / filename
        value = path.read_text()
        for old, new in replacements.items():
            value = value.replace(old, new)
        path.write_text(value)
    import re

    for filename in ("Dockerfile", "services/model-runtime/Dockerfile", "services/ui/Dockerfile"):
        path = ROOT / filename
        value = path.read_text()
        for name, pattern in (
            ("python", r"(?m)^FROM python:[^\s]+"),
            ("node", r"(?m)^FROM node:[^\s]+"),
            ("nginx", r"(?m)^FROM nginxinc/nginx-unprivileged:[^\s]+"),
        ):
            if name in pinned:
                value = re.sub(pattern, "FROM " + pinned[name], value)
        path.write_text(value)
    print("Generated module Dockerfiles, schemas, rubrics, Compose, and Kubernetes manifests.")


if __name__ == "__main__":
    main()
