# Complete Infrastructure Deployment Guide
# Networking, Scaling, and API Authentication for Vehicle Prediction Platform

## Overview

This guide covers the deployment of enterprise-grade infrastructure components:

1. **Networking**: Ingress controllers, service mesh, load balancers, CDN
2. **Scaling**: Horizontal/Vertical Pod Autoscaling, Cluster Autoscaling, KEDA
3. **Authentication**: JWT tokens, API keys, OAuth2, RBAC

## Quick Start

### 1. Deploy Networking Infrastructure
```bash
# Deploy NGINX Ingress Controller
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.8.1/deploy/static/provider/cloud/deploy.yaml

# Deploy networking configuration
kubectl apply -f infrastructure/networking/ingress-config.yaml

# Install cert-manager for SSL certificates
kubectl apply -f https://github.com/cert-manager/cert-manager/releases/download/v1.13.0/cert-manager.yaml
```

### 2. Deploy Scaling Infrastructure
```bash
# Deploy metrics server (required for HPA)
kubectl apply -f https://github.com/kubernetes-sigs/metrics-server/releases/latest/download/components.yaml

# Deploy autoscaling configuration
kubectl apply -f infrastructure/scaling/autoscaling-config.yaml

# Install KEDA for event-driven scaling
kubectl apply -f https://github.com/kedacore/keda/releases/download/v2.12.0/keda-2.12.0.yaml
```

### 3. Deploy Authentication System
```bash
# Deploy authentication infrastructure
kubectl apply -f infrastructure/security/auth-config.yaml

# Create secrets (replace with actual values)
kubectl create secret generic auth-secrets \
  --from-literal=jwt-secret="your-jwt-secret-key-here" \
  --from-literal=database-url="postgresql://user:pass@postgresql:5432/authdb" \
  --from-literal=redis-url="redis://redis:6379/0" \
  -n vehicle-prediction
```

### 4. Deploy Enhanced API
```bash
# Install dependencies
pip install slowapi aioredis python-jose[cryptography] passlib[bcrypt]

# Run the secure API
python demo_api_secure.py
```

## Detailed Configuration

### Networking Components

#### NGINX Ingress Controller
- **SSL Termination**: Automatic HTTPS with Let's Encrypt
- **Rate Limiting**: 20 requests/second, 100 concurrent connections
- **Load Balancing**: Round-robin with session affinity
- **Security Headers**: HSTS, CSP, X-Frame-Options
- **CORS**: Configured for specific origins

#### Service Mesh (Istio)
- **Traffic Management**: Advanced routing and load balancing
- **Security**: mTLS between services
- **Observability**: Distributed tracing with Jaeger
- **Circuit Breaking**: Automatic failure recovery

#### Network Policies
- **Ingress Rules**: Allow traffic from ingress controller and monitoring
- **Egress Rules**: Restrict outbound traffic to necessary services
- **Namespace Isolation**: Separate network policies per environment

### Scaling Configuration

#### Horizontal Pod Autoscaler (HPA)
```yaml
Target Metrics:
- CPU: 70% utilization
- Memory: 80% utilization
- Custom: 100 requests/second
- Custom: 2 seconds processing time

Scaling Behavior:
- Min Replicas: 3
- Max Replicas: 50
- Scale Up: 100% increase, max 4 pods/30s
- Scale Down: 50% decrease, max 2 pods/60s
```

#### Vertical Pod Autoscaler (VPA)
- **Resource Optimization**: Automatic CPU/memory adjustments
- **Cost Savings**: Right-sizing based on actual usage
- **Performance**: Prevents resource starvation

#### Cluster Autoscaler
- **Node Scaling**: Automatic node provisioning based on demand
- **Cost Optimization**: Spot instances with graceful handling
- **Multi-AZ**: Cross-zone load balancing for high availability

#### KEDA Event-Driven Scaling
- **Prometheus Metrics**: Scale based on custom application metrics
- **Queue Length**: Scale based on Redis/SQS queue depth
- **External Triggers**: AWS CloudWatch, Azure Monitor integration

### Authentication & Security

#### JWT Authentication
```python
# Token Structure
{
  "sub": "user@example.com",
  "permissions": ["predict", "admin"],
  "exp": 1640995200,
  "iss": "vehicle-prediction-platform",
  "aud": "vehicle-prediction-api"
}

# Usage
headers = {
    "Authorization": "Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}
```

#### API Key Management
```python
# API Key Format
dev_ak_1234567890abcdef  # Development key
prod_ak_abcdef1234567890 # Production key
admin_ak_fedcba0987654321 # Admin key

# Usage
headers = {
    "X-API-Key": "prod_ak_abcdef1234567890"
}
```

#### OAuth2 Integration
- **Google**: Social login integration
- **GitHub**: Developer authentication
- **Microsoft**: Enterprise SSO
- **Custom**: Internal identity provider

#### Role-Based Access Control (RBAC)
```yaml
Roles:
- admin: Full system access
- developer: Read/write application resources
- user: Basic prediction access
- readonly: View-only access

Permissions:
- predict: Access prediction endpoints
- batch_predict: Bulk prediction operations
- admin: Administrative functions
- health: Health check access
```

## API Endpoints

### Authentication Endpoints
```bash
# Register new user
POST /auth/register
{
  "email": "user@example.com",
  "password": "SecurePass123!",
  "full_name": "John Doe"
}

# Login and get JWT token
POST /auth/login
{
  "email": "user@example.com",
  "password": "SecurePass123!"
}

# Response
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

### Prediction Endpoints
```bash
# Single prediction
POST /api/v1/predict
Authorization: Bearer <token>
# OR
X-API-Key: prod_ak_abcdef1234567890

{
  "make": "Toyota",
  "model": "Camry",
  "year": 2020,
  "mileage": 25000,
  "condition": "excellent",
  "engine_size": 2.5,
  "fuel_type": "gasoline",
  "transmission": "automatic"
}

# Response
{
  "prediction_id": "uuid-here",
  "predicted_price": 22500.00,
  "confidence": 0.89,
  "model_version": "v2.1.0",
  "processing_time": 0.145,
  "factors": {
    "year_impact": 10000.00,
    "mileage_impact": -2500.00,
    "condition_multiplier": 1.2
  }
}

# Batch prediction
POST /api/v1/batch-predict
Authorization: Bearer <token>

{
  "vehicles": [
    { "make": "Toyota", "model": "Camry", "year": 2020, "mileage": 25000, "condition": "excellent" },
    { "make": "Honda", "model": "Civic", "year": 2019, "mileage": 30000, "condition": "good" }
  ]
}
```

### Admin Endpoints
```bash
# System statistics (admin only)
GET /api/v1/admin/stats
Authorization: Bearer <admin-token>

# Clear cache (admin only)
DELETE /api/v1/admin/cache
Authorization: Bearer <admin-token>
```

## Security Features

### Rate Limiting
- **Global**: 20 requests/second per IP
- **Authentication**: 10 login attempts/minute
- **Registration**: 5 registrations/minute
- **API**: 100 predictions/minute per user

### Security Headers
```yaml
X-Frame-Options: DENY
X-Content-Type-Options: nosniff
X-XSS-Protection: 1; mode=block
Strict-Transport-Security: max-age=31536000; includeSubDomains
Content-Security-Policy: default-src 'self'
Referrer-Policy: strict-origin-when-cross-origin
```

### WAF Rules
- **SQL Injection**: Pattern-based detection and blocking
- **XSS**: Script injection prevention
- **Directory Traversal**: Path traversal protection
- **Rate Limiting**: Automated DDoS protection

## Monitoring and Observability

### Metrics
```bash
# Prometheus metrics available at /metrics
http_requests_total{method="POST",endpoint="/api/v1/predict",status="200"} 1500
http_request_duration_seconds_bucket{le="0.5"} 1200
active_connections 45
prediction_accuracy 0.89
api_key_usage_total{key_name="prod-partner-1"} 5000
```

### Logging
All requests are logged with:
- Request ID and Correlation ID
- Authentication details
- Performance metrics
- Security events
- Error details with stack traces

### Alerting
- **High Error Rate**: >5% error rate for 2 minutes
- **Slow Response**: >2 seconds average response time
- **Authentication Failures**: >10 failed attempts per minute
- **Resource Usage**: CPU/memory above 80%

## Load Testing

### Performance Testing
```bash
# Deploy load test job
kubectl apply -f infrastructure/scaling/autoscaling-config.yaml

# Monitor scaling behavior
kubectl get hpa -w
kubectl get pods -w

# Check metrics
curl http://localhost:9090/api/v1/query?query=rate(http_requests_total[1m])
```

### Expected Performance
- **Latency**: <200ms P95 response time
- **Throughput**: 1000+ requests/second with autoscaling
- **Availability**: 99.9% uptime with proper redundancy
- **Scaling**: 0-50 pods in <2 minutes

## Deployment Commands

### Complete Infrastructure Setup
```bash
#!/bin/bash

# 1. Deploy networking
kubectl apply -f infrastructure/networking/ingress-config.yaml

# 2. Deploy scaling
kubectl apply -f infrastructure/scaling/autoscaling-config.yaml

# 3. Deploy security
kubectl apply -f infrastructure/security/auth-config.yaml

# 4. Create secrets
kubectl create secret generic auth-secrets \
  --from-literal=jwt-secret="$(openssl rand -base64 32)" \
  --from-literal=database-url="postgresql://user:$(openssl rand -base64 12)@postgresql:5432/authdb" \
  --from-literal=redis-url="redis://redis:6379/0" \
  -n vehicle-prediction

kubectl create secret generic oauth-secrets \
  --from-literal=google-client-id="your-google-client-id" \
  --from-literal=google-client-secret="your-google-client-secret" \
  --from-literal=github-client-id="your-github-client-id" \
  --from-literal=github-client-secret="your-github-client-secret" \
  --from-literal=cookie-secret="$(openssl rand -base64 32)" \
  -n vehicle-prediction

# 5. Wait for deployments
kubectl wait --for=condition=available deployment/vehicle-auth-service -n vehicle-prediction --timeout=300s

# 6. Test the setup
curl -k https://api.vehicle-prediction.example.com/health
```

### Health Checks
```bash
# Check all components
kubectl get pods,svc,ingress -n vehicle-prediction
kubectl get hpa,vpa -n vehicle-prediction
kubectl top pods -n vehicle-prediction

# Test authentication
curl -X POST https://api.vehicle-prediction.example.com/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@company.com","password":"admin123"}'

# Test prediction with API key
curl -X POST https://api.vehicle-prediction.example.com/api/v1/predict \
  -H "Content-Type: application/json" \
  -H "X-API-Key: dev_ak_1234567890abcdef" \
  -d '{"make":"Toyota","model":"Camry","year":2020,"mileage":25000,"condition":"excellent"}'
```

This infrastructure provides enterprise-grade networking, scaling, and security for the Vehicle Prediction Platform, ensuring high availability, performance, and security in production environments.
