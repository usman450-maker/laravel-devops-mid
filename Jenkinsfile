pipeline {
    agent any

    environment {
        COMPOSE_PROJECT_NAME = 'laravel-app'
        K8S_NAMESPACE = 'devops'
        DOCKER_IMAGE = 'laravel-devops-app:latest'
        KUBECONFIG = '/var/lib/jenkins/.kube/config'
    }

    stages {
        stage('Checkout Code') {
            steps {
                checkout scm
                echo 'GitHub code downloaded successfully.'
            }
        }

        stage('SonarQube Code Analysis') {
            steps {
                script {
                    def scannerHome = tool 'SonarScanner'

                    withSonarQubeEnv('SonarQube') {
                        sh "${scannerHome}/bin/sonar-scanner"
                    }
                }
            }
        }


        stage('SonarQube Quality Gate') {
            steps {
                script {
                    timeout(time: 5, unit: 'MINUTES') {
                        def qg = waitForQualityGate()

                        if (qg.status != 'OK') {
                            error "Pipeline aborted: Quality Gate status is ${qg.status}"
                        }

                        echo "SonarQube Quality Gate: PASSED"
                    }
                }
            }
        }

        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build -t ${DOCKER_IMAGE} .
                    echo "Docker image built successfully."
                '''
            }
        }

        stage('Run Laravel Automated Tests') {
            steps {
                sh '''
                    set -e

                    TEST_KEY=$(docker run --rm \
                        --entrypoint php \
                        ${DOCKER_IMAGE} \
                        -r 'echo "base64:".base64_encode(random_bytes(32));')

                    docker run --rm \
                        -e APP_KEY="$TEST_KEY" \
                        -v "$WORKSPACE/tests:/var/www/tests:ro" \
                        -v "$WORKSPACE/phpunit.xml:/var/www/phpunit.xml:ro" \
                        -v /dev/null:/var/www/.env:ro \
                        --entrypoint php \
                        ${DOCKER_IMAGE} artisan test

                    echo "All Laravel automated tests passed."
                '''
            }
        }
        stage('Trivy Security Scan') {
            steps {
                sh '''
                    set -e

                    echo "===== TRIVY DOCKER IMAGE SECURITY SCAN ====="

                    trivy image \
                        --scanners vuln \
                        --severity CRITICAL,HIGH \
                        --format json \
                        --output trivy-report.json \
                        laravel-devops-app:latest

                    echo "===== VULNERABILITY SUMMARY ====="

                    python3 - <<'PY'
import json
from collections import Counter

with open("trivy-report.json") as f:
    report = json.load(f)

counts = Counter()

for result in report.get("Results", []):
    for v in result.get("Vulnerabilities", []) or []:
        counts[v.get("Severity", "UNKNOWN")] += 1

print("CRITICAL:", counts["CRITICAL"])
print("HIGH:", counts["HIGH"])
print("TOTAL:", sum(counts.values()))
PY

                    echo "Trivy scan completed. Report-only mode."
                '''

                archiveArtifacts artifacts: 'trivy-report.json',
                    fingerprint: true
            }
        }

        stage('Load Image into Minikube') {
            steps {
                sh '''
                    docker save ${DOCKER_IMAGE} -o /tmp/laravel-devops-app.tar

                    docker exec -i minikube ctr -n k8s.io images import - < /tmp/laravel-devops-app.tar

                    rm -f /tmp/laravel-devops-app.tar

                    echo "Image imported into Minikube."
                '''
            }
        }


        stage('Run Selenium E2E Tests') {
            steps {
                sh '''
                    set -e

                    TEST_NETWORK="laravel-selenium-network"
                    DB_CONTAINER="laravel-selenium-test-db"
                    APP_CONTAINER="laravel-selenium-test"
                    APP_PORT="18000"

                    cleanup() {
                        echo "Cleaning temporary Selenium environment..."
                        docker rm -f "$APP_CONTAINER" "$DB_CONTAINER" >/dev/null 2>&1 || true
                        docker network disconnect "$TEST_NETWORK" selenium-chrome >/dev/null 2>&1 || true
                        docker network rm "$TEST_NETWORK" >/dev/null 2>&1 || true
                    }

                    trap cleanup EXIT

                    cleanup

                    echo "Creating isolated test network..."
                    docker network create "$TEST_NETWORK"
                    docker network connect "$TEST_NETWORK" selenium-chrome

                    echo "Starting temporary MySQL database..."
                    docker run -d \
                        --name "$DB_CONTAINER" \
                        --network "$TEST_NETWORK" \
                        -e MYSQL_ROOT_PASSWORD=TestRootPass123 \
                        -e MYSQL_DATABASE=laravel_test \
                        -e MYSQL_USER=laravel_test \
                        -e MYSQL_PASSWORD=TestPass123 \
                        mysql:8.4

                    echo "Waiting for MySQL..."
                    DB_READY=0

                    for attempt in $(seq 1 60); do
                        if docker exec "$DB_CONTAINER" \
                            mysqladmin ping -h 127.0.0.1 \
                            -uroot -pTestRootPass123 --silent; then
                            DB_READY=1
                            break
                        fi
                        sleep 2
                    done

                    if [ "$DB_READY" -ne 1 ]; then
                        echo "Temporary MySQL did not become ready."
                        exit 1
                    fi

                    echo "Generating Laravel application key..."
                    TEST_KEY=$(docker run --rm \
                        --entrypoint php \
                        laravel-devops-app:latest \
                        -r 'echo "base64:".base64_encode(random_bytes(32));')

                    echo "Starting Laravel container from newly built image..."
                    docker run -d \
                        --name "$APP_CONTAINER" \
                        --network "$TEST_NETWORK" \
                        -p 18000:8000 \
                        -e APP_ENV=testing \
                        -e APP_DEBUG=true \
                        -e APP_KEY="$TEST_KEY" \
                        -e DB_CONNECTION=mysql \
                        -e DB_HOST="$DB_CONTAINER" \
                        -e DB_PORT=3306 \
                        -e DB_DATABASE=laravel_test \
                        -e DB_USERNAME=laravel_test \
                        -e DB_PASSWORD=TestPass123 \
                        -e SESSION_DRIVER=file \
                        -e CACHE_STORE=file \
                        -e QUEUE_CONNECTION=sync \
                        laravel-devops-app:latest

                    echo "Running database migrations..."
                    docker exec "$APP_CONTAINER" php artisan migrate --force

                    echo "Waiting for Laravel application..."
                    APP_READY=0

                    for attempt in $(seq 1 30); do
                        if curl -fsS http://127.0.0.1:18000/employees >/dev/null; then
                            APP_READY=1
                            break
                        fi
                        sleep 2
                    done

                    if [ "$APP_READY" -ne 1 ]; then
                        echo "Temporary Laravel application is not responding."
                        docker logs "$APP_CONTAINER"
                        exit 1
                    fi

                    echo "Preparing Python Selenium environment..."
                    python3 -m venv "$WORKSPACE/.selenium-venv"

                    "$WORKSPACE/.selenium-venv/bin/pip" install \
                        --disable-pip-version-check selenium==4.55.0

                    echo "Waiting for Selenium Chrome Grid..."
                    READY=0

                    for attempt in $(seq 1 30); do
                        if curl -fsS http://127.0.0.1:4444/status | \
                            python3 -c 'import sys,json; sys.exit(0 if json.load(sys.stdin).get("value", {}).get("ready") is True else 1)'; then
                            READY=1
                            break
                        fi
                        sleep 2
                    done

                    if [ "$READY" -ne 1 ]; then
                        echo "Selenium Chrome Grid is not ready."
                        exit 1
                    fi

                    echo "Running Selenium CRUD tests against NEW Docker image..."

                    SELENIUM_URL="http://127.0.0.1:4444" \
                    APP_URL="http://laravel-selenium-test:8000/employees" \
                    "$WORKSPACE/.selenium-venv/bin/python" \
                    selenium-tests/test_employee_crud.py

                    echo "ALL SELENIUM TESTS PASSED."
                '''
            }
        }

        stage('Deploy to Kubernetes') {
            steps {
                sh '''
                    kubectl set image deployment/laravel-app \
                    laravel=${DOCKER_IMAGE} \
                    -n ${K8S_NAMESPACE}

                    kubectl rollout status deployment/laravel-app \
                    -n ${K8S_NAMESPACE} --timeout=180s
                '''
            }
        }

        stage('Verify Kubernetes Deployment') {
            steps {
                sh '''
                    kubectl get pods -n ${K8S_NAMESPACE}
                    kubectl get services -n ${K8S_NAMESPACE}
                    kubectl get deployment laravel-app -n ${K8S_NAMESPACE}
                '''

                echo 'Kubernetes deployment verified successfully!'
            }
        }
    }

    post {
        success {
            echo 'CI/CD completed: Tests passed and Kubernetes deployment successful!'
        }

        failure {
            echo 'Pipeline failed. Check Console Output.'
        }
    }
}
