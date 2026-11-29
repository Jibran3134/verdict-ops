ARG JENKINS_IMAGE=jenkins/jenkins@sha256:161ec15b027ea80911256552191034bf2aaede1aa39dd06ca1fef60d9b585be5
FROM ${JENKINS_IMAGE}
COPY infra/jenkins/plugins.lock /usr/share/jenkins/ref/plugins.txt
RUN jenkins-plugin-cli --plugin-file /usr/share/jenkins/ref/plugins.txt
COPY infra/jenkins/bootstrap.groovy /usr/share/jenkins/ref/init.groovy.d/verdictops.groovy
ENV JAVA_OPTS="-Djenkins.install.runSetupWizard=false -Xms256m -Xmx768m"
