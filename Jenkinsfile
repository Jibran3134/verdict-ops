pipeline {
  agent { label 'verdictops-docker' }
  triggers { pollSCM('H/5 * * * *'); cron('TZ=Asia/Karachi\nH 2 * * *') }
  options {
    skipDefaultCheckout(); disableConcurrentBuilds(); timestamps()
    timeout(time: 45, unit: 'MINUTES')
    buildDiscarder(logRotator(numToKeepStr: '20', artifactNumToKeepStr: '10'))
  }
  parameters {
    booleanParam(name: 'DEPLOY', defaultValue: true, description: 'Deliver to the local development cluster after verification')
    booleanParam(name: 'RUN_NIGHTLY', defaultValue: false, description: 'Run ingestion and live-cluster evaluation instead of a release')
    string(name: 'MINIMUM_RECALL', defaultValue: '', description: 'Blank uses the stored floor; 1.0 demonstrates a failing gate without deploying')
  }
  environment {
    REGISTRY = 'localhost:5055'
    TEST_URL = 'http://k3d-verdictops-serverlb'
    DOCKER_CONFIG = "${WORKSPACE_TMP}/docker-auth"
    LOAD_SNAPSHOT = 'false'
  }
  stages {
    stage('Checkout') {
      steps {
        deleteDir()
        checkout scm
        script { env.TAG = sh(script: 'git rev-parse --short=12 HEAD', returnStdout: true).trim() }
      }
    }
    stage('Backend and retrieval gate') {
      steps {
        sh '''python -m pip install -r requirements-dev.txt
python -m ruff check app jobs scripts tests
python -m mypy
python -m pytest -q --junitxml=data/runtime/backend-tests.xml
python -m scripts.validate_manifests
if [ -n "$MINIMUM_RECALL" ]; then
  python -m jobs.evaluate --gate --minimum-recall "$MINIMUM_RECALL"
else
  python -m jobs.evaluate --gate
fi'''
      }
    }
    stage('Frontend') {
      steps { dir('ui') { sh 'npm ci --no-fund && npm run build && npm test -- --maxWorkers=1 && npm audit --audit-level=high' } }
    }
    stage('Build module images') {
      when { allOf { expression { params.DEPLOY && !params.RUN_NIGHTLY }; not { triggeredBy 'TimerTrigger' } } }
      steps { sh 'python -m scripts.manage build --tag "$TAG"' }
    }
    stage('Image vulnerability gate') {
      when { allOf { expression { params.DEPLOY && !params.RUN_NIGHTLY }; not { triggeredBy 'TimerTrigger' } } }
      steps { sh 'python -m scripts.security_scan --tag "$TAG"' }
    }
    stage('Push immutable images') {
      when { allOf { expression { params.DEPLOY && !params.RUN_NIGHTLY }; not { triggeredBy 'TimerTrigger' } } }
      steps {
        withCredentials([usernamePassword(credentialsId: 'verdictops-registry', usernameVariable: 'REGISTRY_USER', passwordVariable: 'REGISTRY_PASSWORD')]) {
          sh '''set +x
printf "%s" "$REGISTRY_PASSWORD" | docker login "$REGISTRY" -u "$REGISTRY_USER" --password-stdin
python -m scripts.registry --registry "$REGISTRY" --tag "$TAG"'''
        }
      }
    }
    stage('Deploy and smoke test') {
      when { allOf { expression { params.DEPLOY && !params.RUN_NIGHTLY }; not { triggeredBy 'TimerTrigger' } } }
      steps {
        withCredentials([file(credentialsId: 'verdictops-kubeconfig', variable: 'KUBECONFIG')]) {
          sh 'python -m scripts.release --registry "$REGISTRY" --tag "$TAG" --url "$TEST_URL"'
        }
      }
    }
    stage('Nightly ingestion and live evaluation') {
      when { anyOf { triggeredBy 'TimerTrigger'; expression { params.RUN_NIGHTLY } } }
      steps {
        withCredentials([file(credentialsId: 'verdictops-kubeconfig', variable: 'KUBECONFIG')]) {
          sh 'python -m scripts.nightly --build "$BUILD_NUMBER"'
        }
      }
    }
  }
  post {
    always {
      junit testResults: 'data/runtime/backend-tests.xml', allowEmptyResults: true
      archiveArtifacts artifacts: 'data/runtime/*.json,data/runtime/nightly-*.log', allowEmptyArchive: true
      sh 'rm -f "$DOCKER_CONFIG/config.json"'
    }
  }
}
