ARG JAVA_IMAGE=jenkins/inbound-agent@sha256:38be636e3564556ded40bf0a1bcac52fd5c10e18e45997094cb4819e7bef6234
ARG NODE_IMAGE=node@sha256:873f586f3794f52281bd039bf02c048a0be08fde619338f9941bad1eb6b34530
ARG DOCKER_IMAGE=docker@sha256:4e60c31615e83523afbb59773b25d055c0da9edcd5f80a4c6a6eebad49de1a25
FROM ${JAVA_IMAGE} AS java
FROM ${NODE_IMAGE} AS node
FROM ${DOCKER_IMAGE} AS docker
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016
USER root
RUN apt-get update && apt-get install -y --no-install-recommends git openssh-client curl ca-certificates libstdc++6 && rm -rf /var/lib/apt/lists/*
COPY --from=java /opt/java/openjdk /opt/java/openjdk
COPY --from=java /usr/share/jenkins/agent.jar /usr/share/jenkins/agent.jar
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
COPY --from=docker /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker /usr/local/libexec/docker/cli-plugins/docker-buildx /usr/local/libexec/docker/cli-plugins/docker-buildx
RUN ln -s /usr/local/lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm && ln -s /usr/local/lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx
ARG KUBECTL_SHA256=90f75ea6ecc9ea5633262e1c0b83a40560003b30fc94a04cb099404fcef0c224
RUN curl --fail --location --retry 3 -o /usr/local/bin/kubectl https://dl.k8s.io/release/v1.35.5/bin/linux/amd64/kubectl && echo "$KUBECTL_SHA256  /usr/local/bin/kubectl" | sha256sum -c - && chmod +x /usr/local/bin/kubectl
RUN python -m venv /opt/venv && useradd --uid 1000 --create-home jenkins && mkdir -p /home/jenkins/agent && chown -R jenkins:jenkins /home/jenkins /opt/venv
COPY requirements.txt requirements-dev.txt /tmp/requirements/
USER jenkins
RUN /opt/venv/bin/pip install --no-cache-dir -r /tmp/requirements/requirements-dev.txt
ENV JAVA_HOME=/opt/java/openjdk PATH=/opt/venv/bin:/opt/java/openjdk/bin:$PATH
USER jenkins
WORKDIR /home/jenkins/agent
ENTRYPOINT ["java", "-Xmx256m", "-jar", "/usr/share/jenkins/agent.jar", "-url", "http://verdictops-jenkins:8080", "-webSocket", "-name", "verdictops-agent", "-secret", "@/run/agent-secret", "-workDir", "/home/jenkins/agent"]
