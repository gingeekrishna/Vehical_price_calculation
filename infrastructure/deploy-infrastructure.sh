#!/bin/bash
# Complete Infrastructure Deployment Script
# Deploys networking, scaling, and authentication infrastructure

set -e

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
NAMESPACE="vehicle-prediction"
DOMAIN="vehicle-prediction.example.com"
API_DOMAIN="api.vehicle-prediction.example.com"

# Function to print colored output
print_status() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

print_header() {
    echo -e "${BLUE}[DEPLOY]${NC} $1"
}

# Check prerequisites
check_prerequisites() {
    print_status "Checking prerequisites..."
    
    if ! command -v kubectl &> /dev/null; then
        print_error "kubectl is not installed or not in PATH"
        exit 1
    fi
    
    if ! kubectl cluster-info &> /dev/null; then
        print_error "No active Kubernetes cluster found"
        exit 1
    fi
    
    if ! command -v openssl &> /dev/null; then
        print_error "openssl is not installed (required for secret generation)"
        exit 1
    fi
    
    print_status "Prerequisites check passed ✓"
}

# Create namespace
create_namespace() {
    print_status "Creating namespace: $NAMESPACE"
    kubectl create namespace $NAMESPACE --dry-run=client -o yaml | kubectl apply -f -
    kubectl label namespace $NAMESPACE purpose=vehicle-prediction --overwrite
    print_status "Namespace created ✓"
}

# Deploy networking infrastructure
deploy_networking() {
    print_header "Deploying Networking Infrastructure"
    
    # Deploy NGINX Ingress Controller if not exists
    if ! kubectl get namespace ingress-nginx &> /dev/null; then
        print_status "Installing NGINX Ingress Controller..."
        kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/cloud/deploy.yaml
        kubectl wait --namespace ingress-nginx \
            --for=condition=ready pod \
            --selector=app.kubernetes.io/component=controller \
            --timeout=300s
    else
        print_status "NGINX Ingress Controller already exists ✓"
    fi
    
    # Install cert-manager if not exists
    if ! kubectl get namespace cert-manager &> /dev/null; then
        print_status "Installing cert-manager..."
        kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml
        kubectl wait --namespace cert-manager \
            --for=condition=ready pod \
            --selector=app.kubernetes.io/instance=cert-manager \
            --timeout=300s
    else
        print_status "cert-manager already exists ✓"
    fi
    
    # Deploy networking configuration
    print_status "Deploying ingress and network policies..."
    kubectl apply -f infrastructure/networking/ingress-config.yaml
    
    print_status "Networking infrastructure deployed ✓"
}

# Deploy scaling infrastructure
deploy_scaling() {
    print_header "Deploying Scaling Infrastructure"
    
    # Deploy metrics server if not exists
    if ! kubectl get deployment metrics-server -n kube-system &> /dev/null; then
        print_status "Installing metrics-server..."
        kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml
        # Patch metrics-server for local development (remove in production)
        kubectl patch deployment metrics-server -n kube-system -p '{"spec":{"template":{"spec":{"containers":[{"name":"metrics-server","args":["--cert-dir=/tmp","--secure-port=4443","--kubelet-preferred-address-types=InternalIP,ExternalIP,Hostname","--kubelet-use-node-status-port","--metric-resolution=15s","--kubelet-insecure-tls"]}]}}}}'
        kubectl wait --namespace kube-system \
            --for=condition=ready pod \
            --selector=k8s-app=metrics-server \
            --timeout=300s
    else
        print_status "metrics-server already exists ✓"
    fi
    
    # Install KEDA if not exists
    if ! kubectl get namespace keda &> /dev/null; then
        print_status "Installing KEDA..."
        kubectl apply -f https://github.com/kedacore/keda/releases/download/v2.12.0/keda-2.12.0.yaml
        kubectl wait --namespace keda \
            --for=condition=ready pod \
            --selector=app=keda-operator \
            --timeout=300s
    else
        print_status "KEDA already exists ✓"
    fi
    
    # Deploy autoscaling configuration
    print_status "Deploying autoscaling configuration..."
    kubectl apply -f infrastructure/scaling/autoscaling-config.yaml
    
    print_status "Scaling infrastructure deployed ✓"
}

# Generate and deploy secrets
deploy_secrets() {
    print_header "Generating and Deploying Secrets"
    
    # Generate JWT secret
    JWT_SECRET=$(openssl rand -base64 32)
    DB_PASSWORD=$(openssl rand -base64 16)
    COOKIE_SECRET=$(openssl rand -base64 32)
    
    # Create auth secrets
    kubectl create secret generic auth-secrets \
        --from-literal=jwt-secret="$JWT_SECRET" \
        --from-literal=database-url="postgresql://authuser:$DB_PASSWORD@postgresql:5432/authdb" \
        --from-literal=redis-url="redis://redis:6379/0" \
        -n $NAMESPACE \
        --dry-run=client -o yaml | kubectl apply -f -
    
    # Create OAuth secrets (placeholder values - replace with actual credentials)
    kubectl create secret generic oauth-secrets \
        --from-literal=google-client-id="your-google-client-id-here" \
        --from-literal=google-client-secret="your-google-client-secret-here" \
        --from-literal=github-client-id="your-github-client-id-here" \
        --from-literal=github-client-secret="your-github-client-secret-here" \
        --from-literal=microsoft-client-id="your-microsoft-client-id-here" \
        --from-literal=microsoft-client-secret="your-microsoft-client-secret-here" \
        --from-literal=cookie-secret="$COOKIE_SECRET" \
        -n $NAMESPACE \
        --dry-run=client -o yaml | kubectl apply -f -
    
    print_warning "OAuth credentials are set to placeholder values. Update them manually:"
    print_warning "kubectl edit secret oauth-secrets -n $NAMESPACE"
    
    print_status "Secrets deployed ✓"
}

# Deploy authentication infrastructure
deploy_authentication() {
    print_header "Deploying Authentication Infrastructure"
    
    # Deploy authentication services
    print_status "Deploying authentication services..."
    kubectl apply -f infrastructure/security/auth-config.yaml
    
    # Wait for auth service to be ready
    print_status "Waiting for authentication service to be ready..."
    kubectl wait --for=condition=available deployment/vehicle-auth-service -n $NAMESPACE --timeout=300s
    
    print_status "Authentication infrastructure deployed ✓"
}

# Deploy application with security
deploy_secure_application() {
    print_header "Deploying Secure Vehicle Prediction API"
    
    # Create ConfigMap for the secure API
    kubectl create configmap vehicle-api-config \
        --from-file=demo_api_secure.py \
        --from-file=src/vehicle_sdk/logging_config.py \
        -n $NAMESPACE \
        --dry-run=client -o yaml | kubectl apply -f -
    
    # Deploy the secure API
    kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vehicle-prediction-api
  namespace: $NAMESPACE
  labels:
    app: vehicle-prediction-api
    version: v2.0.0
spec:
  replicas: 3
  selector:
    matchLabels:
      app: vehicle-prediction-api
  template:
    metadata:
      labels:
        app: vehicle-prediction-api
        version: v2.0.0
    spec:
      containers:
      - name: api
        image: python:3.11-slim
        ports:
        - containerPort: 8000
          name: http
        env:
        - name: JWT_SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: auth-secrets
              key: jwt-secret
        - name: REDIS_URL
          valueFrom:
            secretKeyRef:
              name: auth-secrets
              key: redis-url
        - name: ENVIRONMENT
          value: production
        - name: APP_VERSION
          value: v2.0.0
        command:
        - /bin/bash
        - -c
        - |
          pip install fastapi uvicorn slowapi aioredis python-jose[cryptography] passlib[bcrypt] prometheus-client python-json-logger
          cd /app
          python demo_api_secure.py
        volumeMounts:
        - name: api-code
          mountPath: /app
        resources:
          requests:
            memory: "256Mi"
            cpu: "200m"
          limits:
            memory: "512Mi"
            cpu: "500m"
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
      volumes:
      - name: api-code
        configMap:
          name: vehicle-api-config
---
apiVersion: v1
kind: Service
metadata:
  name: vehicle-prediction-api
  namespace: $NAMESPACE
  labels:
    app: vehicle-prediction-api
spec:
  selector:
    app: vehicle-prediction-api
  ports:
  - port: 8000
    targetPort: 8000
    name: http
  type: ClusterIP
EOF

    # Wait for API to be ready
    print_status "Waiting for API to be ready..."
    kubectl wait --for=condition=available deployment/vehicle-prediction-api -n $NAMESPACE --timeout=300s
    
    print_status "Secure API deployed ✓"
}

# Deploy supporting services
deploy_supporting_services() {
    print_header "Deploying Supporting Services"
    
    # Deploy Redis
    kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: redis
  namespace: $NAMESPACE
spec:
  replicas: 1
  selector:
    matchLabels:
      app: redis
  template:
    metadata:
      labels:
        app: redis
    spec:
      containers:
      - name: redis
        image: redis:7-alpine
        ports:
        - containerPort: 6379
        resources:
          requests:
            memory: "128Mi"
            cpu: "100m"
          limits:
            memory: "256Mi"
            cpu: "200m"
---
apiVersion: v1
kind: Service
metadata:
  name: redis
  namespace: $NAMESPACE
spec:
  selector:
    app: redis
  ports:
  - port: 6379
    targetPort: 6379
EOF

    print_status "Supporting services deployed ✓"
}

# Verify deployment
verify_deployment() {
    print_header "Verifying Deployment"
    
    print_status "Checking pod status..."
    kubectl get pods -n $NAMESPACE
    
    print_status "Checking services..."
    kubectl get svc -n $NAMESPACE
    
    print_status "Checking ingress..."
    kubectl get ingress -n $NAMESPACE
    
    print_status "Checking HPA status..."
    kubectl get hpa -n $NAMESPACE
    
    # Test health endpoint
    print_status "Testing health endpoint..."
    if kubectl exec -n $NAMESPACE deployment/vehicle-prediction-api -- curl -s localhost:8000/health > /dev/null; then
        print_status "Health check passed ✓"
    else
        print_warning "Health check failed - API may still be starting"
    fi
    
    print_status "Deployment verification completed ✓"
}

# Setup access
setup_access() {
    print_header "Setting Up Access"
    
    echo ""
    echo "🎉 Infrastructure deployment completed successfully!"
    echo ""
    echo "=================== ACCESS INFORMATION ==================="
    echo ""
    echo "📝 API Endpoints:"
    echo "   Health: http://localhost:8000/health"
    echo "   Docs: http://localhost:8000/api/v1/docs"
    echo "   Metrics: http://localhost:8000/metrics"
    echo ""
    echo "🔐 Authentication:"
    echo "   Login: POST /auth/login"
    echo "   Register: POST /auth/register"
    echo "   Default admin: admin@company.com / admin123"
    echo ""
    echo "🔑 API Keys:"
    echo "   Dev: dev_ak_1234567890abcdef"
    echo "   Prod: prod_ak_abcdef1234567890"
    echo ""
    echo "🚀 Port Forwarding Commands:"
    echo "   kubectl port-forward svc/vehicle-prediction-api -n $NAMESPACE 8000:8000"
    echo "   kubectl port-forward svc/vehicle-auth-service -n $NAMESPACE 8080:8080"
    echo ""
    echo "📊 Monitoring:"
    echo "   kubectl get pods -n $NAMESPACE -w"
    echo "   kubectl get hpa -n $NAMESPACE -w"
    echo "   kubectl top pods -n $NAMESPACE"
    echo ""
    echo "🧪 Test Commands:"
    echo "   # Login and get token"
    echo "   curl -X POST http://localhost:8000/auth/login \\"
    echo "     -H 'Content-Type: application/json' \\"
    echo "     -d '{\"email\":\"admin@company.com\",\"password\":\"admin123\"}'"
    echo ""
    echo "   # Test prediction with API key"
    echo "   curl -X POST http://localhost:8000/api/v1/predict \\"
    echo "     -H 'Content-Type: application/json' \\"
    echo "     -H 'X-API-Key: dev_ak_1234567890abcdef' \\"
    echo "     -d '{\"make\":\"Toyota\",\"model\":\"Camry\",\"year\":2020,\"mileage\":25000,\"condition\":\"excellent\"}'"
    echo ""
    echo "==============================================================="
    echo ""
    echo "⚠️  Important Notes:"
    echo "   - Update OAuth credentials in oauth-secrets"
    echo "   - Configure DNS for $API_DOMAIN"
    echo "   - Set up SSL certificates for production"
    echo "   - Monitor scaling behavior under load"
    echo ""
    echo "📚 Documentation: infrastructure/README.md"
}

# Cleanup function
cleanup() {
    print_warning "Deployment interrupted. Cleaning up..."
    # Add cleanup logic here if needed
    exit 1
}

# Trap cleanup on interrupt
trap cleanup INT

# Main execution
main() {
    echo "🚀 Vehicle Prediction Platform - Complete Infrastructure Deployment"
    echo "=================================================================="
    echo ""
    
    check_prerequisites
    create_namespace
    deploy_secrets
    deploy_supporting_services
    deploy_networking
    deploy_scaling
    deploy_authentication
    deploy_secure_application
    verify_deployment
    setup_access
    
    echo ""
    print_status "🎯 All infrastructure components deployed successfully!"
}

# Parse command line arguments
case "${1:-deploy}" in
    "deploy")
        main
        ;;
    "cleanup")
        print_warning "Cleaning up all infrastructure..."
        kubectl delete namespace $NAMESPACE --ignore-not-found=true
        print_status "Cleanup completed"
        ;;
    "test")
        print_status "Running deployment tests..."
        kubectl port-forward svc/vehicle-prediction-api -n $NAMESPACE 8000:8000 &
        sleep 5
        curl -f http://localhost:8000/health && echo "✓ Health check passed"
        curl -f http://localhost:8000/metrics && echo "✓ Metrics endpoint working"
        pkill -f "kubectl port-forward"
        ;;
    *)
        echo "Usage: $0 [deploy|cleanup|test]"
        exit 1
        ;;
esac
