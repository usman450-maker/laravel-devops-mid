
pipeline {
    agent any

    environment {
        COMPOSE_PROJECT_NAME = 'laravel-app'
        K8S_NAMESPACE = 'devops'
        DOCKER_IMAGE = 'laravel-devops-app:latest'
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
            echo 'Jenkins CI/CD with Kubernetes completed successfully!'
        }

        failure {
            echo 'Pipeline failed. Check Console Output.'
        }
    }
}

