pipeline {
  agent any
  triggers { pollSCM('H/2 * * * *'); cron('H 2 * * *') }
  options { disableConcurrentBuilds(); timestamps() }
  parameters { string(name: 'TEST_URL', defaultValue: 'http://localhost:8088', description: 'Reachable test-cluster application URL') }
  environment { REGISTRY = credentials('verdictops-registry-host') }
  stages {
    stage('Checkout') { steps { checkout scm; script { env.TAG = sh(script: 'git rev-parse --short=12 HEAD', returnStdout: true).trim() } } }
    stage('Verify') { steps { sh 'python -m pytest -q && python -m jobs.evaluate --gate && python -m scripts.validate_manifests' } }
    stage('Build') { steps { sh 'python -m scripts.manage build --tag "$TAG"' } }
    stage('Push') {
      steps {
        withCredentials([usernamePassword(credentialsId: 'verdictops-registry', usernameVariable: 'REGISTRY_USER', passwordVariable: 'REGISTRY_PASSWORD')]) {
          sh 'printf "%s" "$REGISTRY_PASSWORD" | docker login "$REGISTRY" -u "$REGISTRY_USER" --password-stdin'
          sh 'python -m scripts.registry --registry "$REGISTRY" --tag "$TAG"'
        }
      }
    }
    stage('Deploy and smoke test') {
      steps { withCredentials([file(credentialsId: 'verdictops-kubeconfig', variable: 'KUBECONFIG')]) {
        sh 'python -m scripts.release --registry "$REGISTRY" --tag "$TAG" --url "$TEST_URL"'
      } }
    }
    stage('Nightly evaluation') {
      when { triggeredBy 'TimerTrigger' }
      steps { withCredentials([file(credentialsId: 'verdictops-kubeconfig', variable: 'KUBECONFIG')]) {
        sh 'kubectl create job --from=cronjob/source-ingestion nightly-ingest-$BUILD_NUMBER -n idea-validator && kubectl wait --for=condition=complete job/nightly-ingest-$BUILD_NUMBER -n idea-validator --timeout=900s'
        sh 'python -m jobs.evaluate --gate'
      } }
    }
  }
  post { always { archiveArtifacts artifacts: 'data/runtime/evaluation.json', allowEmptyArchive: true } }
}
