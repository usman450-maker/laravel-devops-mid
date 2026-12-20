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

                    echo "Preparing Python environment for Selenium..."

                    python3 -m venv "$WORKSPACE/.selenium-venv"

                    "$WORKSPACE/.selenium-venv/bin/pip" install --disable-pip-version-check selenium==4.55.0

                    echo "Waiting for Selenium Chrome Grid..."

                    READY=0
                    for attempt in $(seq 1 30); do
                        if curl -fsS http://127.0.0.1:4444/status | python3 -c 'import sys,json; sys.exit(0 if json.load(sys.stdin).get("value", {}).get("ready") is True else 1)'; then
                            READY=1
                            break
                        fi
                        sleep 2
                    done

                    if [ "$READY" -ne 1 ]; then
                        echo "Selenium Chrome Grid is not ready."
                        exit 1
                    fi

                    echo "Running browser-based CRUD tests..."

                    SELENIUM_URL="http://127.0.0.1:4444" \
                    APP_URL="http://host.docker.internal/employees" \
                    "$WORKSPACE/.selenium-venv/bin/python" selenium-tests/test_employee_crud.py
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
