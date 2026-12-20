pipeline {
    agent any

    options {
        disableConcurrentBuilds()
        skipDefaultCheckout()
    }

    triggers {
        pollSCM('H/2 * * * *')
    }

    environment {
        IMAGE_NAME = 'smart-equipment-monitoring'
        IMAGE_TAG = "${BUILD_NUMBER}"
    }

    stages {

        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Validate Syntax') {
            steps {
                sh '''
                    docker run --rm \
                      -v "$WORKSPACE:/app:ro" \
                      -w /app \
                      -e PYTHONPYCACHEPREFIX=/tmp/pycache \
                      python:3.12-slim \
                      python -m compileall -q .
                '''
            }
        }

        stage('Test') {
            steps {
                sh '''
                    docker run --rm \
                      -v "$WORKSPACE:/app:ro" \
                      -w /app \
                      -e PYTHONPYCACHEPREFIX=/tmp/pycache \
                      python:3.12-slim \
                      sh -c '
                        pip install --no-cache-dir -q -r requirements.txt &&
                        python -m pytest -v -p no:cacheprovider
                      '
                '''
            }
        }

        stage('Build') {
            steps {
                sh 'docker build -t $IMAGE_NAME:$IMAGE_TAG .'
            }
        }

        stage('Deploy') {
            steps {
                withCredentials([file(credentialsId: 'equipment-monitoring-env', variable: 'ENV_FILE')]) {
                    sh 'docker compose --env-file "$ENV_FILE" up -d --no-build'
                }
            }
        }

        stage('Verify') {
            steps {
                sh '''
                    curl --fail \
                      --retry 10 \
                      --retry-delay 2 \
                      --retry-all-errors \
                      --connect-timeout 5 \
                      --max-time 10 \
                      http://127.0.0.1:5055/health
                '''
            }
        }
    }

    post {
        success {
            echo 'Application deployed successfully.'
        }

        failure {
            echo 'Pipeline failed. Check console output.'
            sh 'docker ps -a --filter name=$IMAGE_NAME || true'
        }
    }
}
