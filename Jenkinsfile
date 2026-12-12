pipeline {
    agent any

    parameters {
        choice(
            name: 'DEPLOY_TARGET',
            choices: ['PRIVATE', 'PUBLIC', 'BOTH'],
            description: 'Choose where to deploy: Private (VirtualBox), Public (AWS EC2), or Both'
        )
        string(
            name: 'EC2_IP',
            defaultValue: '',
            description: 'Current Public IPv4 of your AWS EC2 instance (required for PUBLIC or BOTH)'
        )
        string(
            name: 'LAMBDA_URL',
            defaultValue: '',
            description: 'Your AWS Lambda Function URL'
        )
    }

    environment {
        KUBECONFIG = '/etc/rancher/k3s/k3s.yaml'
        IMAGE_NAME = "hybrid-cloud-app:v${env.BUILD_NUMBER}"
    }

    stages {
        stage('Build Docker Image') {
            steps {
                sh '''
                    docker build -t "$IMAGE_NAME" ./app
                    docker save "$IMAGE_NAME" -o app-image.tar
                '''
            }
        }

        stage('Deploy to Private Cloud (VirtualBox)') {
            when {
                expression { params.DEPLOY_TARGET == 'PRIVATE' || params.DEPLOY_TARGET == 'BOTH' }
            }
            steps {
                sh '''
                    sudo /usr/local/bin/k3s ctr images import app-image.tar
                    sed "s|IMAGE_PLACEHOLDER|$IMAGE_NAME|g" k8s/deployment.yaml | kubectl apply -f -
                    kubectl rollout status deployment/hybrid-cloud-app --timeout=90s
                    kubectl get pods,svc
                '''
            }
        }

        stage('Deploy to Public Cloud (AWS EC2)') {
            when {
                expression { params.DEPLOY_TARGET == 'PUBLIC' || params.DEPLOY_TARGET == 'BOTH' }
            }
            steps {
                withCredentials([file(credentialsId: 'ec2-ssh-key', variable: 'SSH_KEY')]) {
                    sh '''
                        if [ -z "$EC2_IP" ]; then
                            echo "ERROR: EC2_IP parameter is empty!"
                            exit 1
                        fi
                        sed "s|IMAGE_PLACEHOLDER|$IMAGE_NAME|g" k8s/deployment.yaml > rendered-deployment.yaml
                        scp -i "$SSH_KEY" -o StrictHostKeyChecking=no app-image.tar rendered-deployment.yaml ubuntu@"$EC2_IP":/tmp/
                        ssh -i "$SSH_KEY" -o StrictHostKeyChecking=no ubuntu@"$EC2_IP" "
                            sudo k3s ctr images import /tmp/app-image.tar &&
                            KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl apply -f /tmp/rendered-deployment.yaml &&
                            KUBECONFIG=/etc/rancher/k3s/k3s.yaml kubectl rollout status deployment/hybrid-cloud-app --timeout=90s &&
                            rm -f /tmp/app-image.tar /tmp/rendered-deployment.yaml
                        "
                    '''
                }
            }
        }

        stage('Trigger AWS Lambda Hook') {
            when {
                expression { params.LAMBDA_URL?.trim() }
            }
            steps {
                sh '''
                    curl -s -X POST "$LAMBDA_URL" \
                      -H "Content-Type: application/json" \
                      -d "{\\"target\\":\\"$DEPLOY_TARGET\\",\\"version\\":\\"v$BUILD_NUMBER\\"}"
                    echo ""
                '''
            }
        }
    }

    post {
        always {
            sh 'rm -f app-image.tar rendered-deployment.yaml'
        }
    }
}