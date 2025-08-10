# Health Check API Documentation and Security Guide
# Comprehensive guide for health monitoring endpoints with security considerations

## Overview

The Vehicle Prediction Platform provides multi-level health monitoring with comprehensive security controls:

1. **Basic Health Check** (`/health`) - Public endpoint with rate limiting
2. **Detailed Health Check** (`/health/detailed`) - Authenticated endpoint with component status
3. **Internal Health Check** (`/health/internal`) - Internal network only with full diagnostics
4. **Kubernetes Probes** (`/health/live`, `/health/ready`, `/health/startup`) - Container orchestration

## Security Features

### Multi-Level Access Control
- **Public**: Basic API availability check
- **Authenticated**: Detailed component status for authorized users
- **Internal**: Comprehensive diagnostics for internal monitoring systems

### Rate Limiting
- **Basic Health**: 60 requests/minute per IP
- **Detailed Health**: 30 requests/minute per authenticated user
- **Internal Health**: 10 requests/minute per internal client
- **Kubernetes Probes**: 300 requests/minute (higher for orchestration)

### Network Security
- **IP Whitelisting**: Internal endpoints restricted to private networks
- **Request Filtering**: Malformed requests blocked
- **Security Headers**: Comprehensive security headers on all responses

### Data Protection
- **Sensitive Data Masking**: IP addresses and credentials masked in logs
- **Audit Logging**: All health check access logged with security context
- **Authentication Required**: Detailed diagnostics require valid JWT tokens

## API Endpoints

### Basic Health Check
```http
GET /health
```

**Security**: Public access with rate limiting  
**Response**: Basic system status  
**Use Case**: External monitoring, load balancer health checks

```json
{
  "overall_status": "healthy",
  "timestamp": "2025-08-10T10:30:00Z",
  "uptime_seconds": 3600.5,
  "version": "2.0.0",
  "environment": "production",
  "components": [
    {
      "name": "api",
      "status": "healthy",
      "details": {"message": "API is running"},
      "response_time_ms": 1.0,
      "last_check": "2025-08-10T10:30:00Z"
    }
  ]
}
```

### Detailed Health Check
```http
GET /health/detailed
Authorization: Bearer <jwt_token>
```

**Security**: Requires authentication  
**Response**: Component-level diagnostics  
**Use Case**: Application monitoring, troubleshooting

```json
{
  "overall_status": "healthy",
  "timestamp": "2025-08-10T10:30:00Z",
  "uptime_seconds": 3600.5,
  "version": "2.0.0",
  "environment": "production",
  "components": [
    {
      "name": "redis",
      "status": "healthy",
      "details": {
        "connected_clients": 5,
        "used_memory": "2.1M",
        "uptime_seconds": 86400,
        "version": "7.0.0"
      },
      "response_time_ms": 15.2,
      "last_check": "2025-08-10T10:30:00Z"
    },
    {
      "name": "database",
      "status": "healthy",
      "details": {
        "version": "PostgreSQL 15.3",
        "table_count": 12,
        "connection_time_ms": 45.1
      },
      "response_time_ms": 45.1,
      "last_check": "2025-08-10T10:30:00Z"
    },
    {
      "name": "ml_model",
      "status": "healthy",
      "details": {
        "model_version": "v2.1.0",
        "prediction_time_ms": 120.5,
        "model_accuracy": 0.89,
        "model_loaded": true
      },
      "response_time_ms": 120.5,
      "last_check": "2025-08-10T10:30:00Z"
    },
    {
      "name": "system_resources",
      "status": "healthy",
      "details": {
        "cpu_percent": 45.2,
        "memory_percent": 68.1,
        "memory_available_gb": 2.5,
        "disk_percent": 35.8,
        "disk_free_gb": 15.2
      },
      "response_time_ms": 5.0,
      "last_check": "2025-08-10T10:30:00Z"
    }
  ],
  "performance_metrics": {
    "uptime_seconds": 3600.5,
    "total_requests": 15420,
    "average_response_time_ms": 146.95,
    "memory_usage_mb": 245.8
  }
}
```

### Internal Health Check
```http
GET /health/internal
Authorization: Bearer <jwt_token>
X-Forwarded-For: 192.168.1.100
```

**Security**: Requires authentication AND internal network  
**Response**: Full diagnostics including external dependencies  
**Use Case**: Internal monitoring systems, DevOps dashboards

```json
{
  "overall_status": "healthy",
  "timestamp": "2025-08-10T10:30:00Z",
  "uptime_seconds": 3600.5,
  "version": "2.0.0",
  "environment": "production",
  "components": [
    // ... all components from detailed check plus:
    {
      "name": "external_dependencies",
      "status": "healthy",
      "details": {
        "services": [
          {
            "name": "vehicle_data_api",
            "status": "healthy",
            "response_time_ms": 250
          },
          {
            "name": "pricing_service",
            "status": "healthy",
            "response_time_ms": 180
          }
        ]
      },
      "response_time_ms": 350.0,
      "last_check": "2025-08-10T10:30:00Z"
    }
  ],
  "performance_metrics": {
    "uptime_seconds": 3600.5,
    "total_requests": 15420,
    "average_response_time_ms": 146.95,
    "memory_usage_mb": 245.8
  },
  "security_status": {
    "tls_enabled": true,
    "client_ip_whitelisted": true,
    "rate_limit_remaining": 8,
    "client_ip": "192.168.xxx.xxx",
    "security_headers_present": {
      "x_forwarded_for": true,
      "user_agent": true,
      "authorization": true
    }
  }
}
```

### Kubernetes Probes

#### Liveness Probe
```http
GET /health/live
```
**Purpose**: Determines if container should be restarted  
**Response**: `{"status": "alive"}` or HTTP 503

#### Readiness Probe
```http
GET /health/ready
```
**Purpose**: Determines if pod can receive traffic  
**Response**: `{"status": "ready"}` or HTTP 503

#### Startup Probe
```http
GET /health/startup
```
**Purpose**: Determines if application has finished starting  
**Response**: `{"status": "started"}` or HTTP 503

## Security Implementation

### Authentication Flow
```python
# JWT Token Verification
headers = {
    "Authorization": "Bearer eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9..."
}

response = requests.get(
    "https://api.vehicle-prediction.example.com/health/detailed",
    headers=headers
)
```

### Rate Limiting
```python
# Rate limit tracking per IP
rate_limits = {
    "192.168.1.100": [
        timestamp1, timestamp2, ...  # Request timestamps in last minute
    ]
}

# Block if > 60 requests in last minute for basic health
if len(rate_limits.get(client_ip, [])) >= 60:
    return {"error": "Rate limit exceeded"}, 429
```

### Network Access Control
```python
# Internal network check
INTERNAL_NETWORKS = [
    "127.0.0.1",
    "10.0.0.0/8",
    "172.16.0.0/12", 
    "192.168.0.0/16"
]

def is_internal_ip(client_ip):
    for network in INTERNAL_NETWORKS:
        if ipaddress.ip_address(client_ip) in ipaddress.ip_network(network):
            return True
    return False
```

## Monitoring and Alerting

### Prometheus Metrics
```prometheus
# Health check status (0=unhealthy, 1=degraded, 2=healthy)
vehicle_prediction_health_status{component="redis"} 2

# Health check response time
vehicle_prediction_health_check_duration_seconds{component="database"} 0.045

# Health check request count
vehicle_prediction_health_checks_total{level="detailed"} 1500

# Security events
vehicle_prediction_security_events_total{event_type="rate_limit_exceeded"} 25
```

### Alert Rules
```yaml
# Critical component down
- alert: ComponentUnhealthy
  expr: vehicle_prediction_health_status < 1
  for: 2m
  labels:
    severity: critical
  annotations:
    summary: "Component {{ $labels.component }} is unhealthy"

# High health check failure rate
- alert: HealthCheckFailures
  expr: rate(vehicle_prediction_health_check_failures_total[5m]) > 0.1
  for: 1m
  labels:
    severity: warning
  annotations:
    summary: "High health check failure rate: {{ $value }}/sec"

# Security: High rate limit violations
- alert: HealthCheckRateLimitViolations
  expr: rate(vehicle_prediction_rate_limit_violations_total[5m]) > 1
  for: 30s
  labels:
    severity: warning
  annotations:
    summary: "High rate limit violations on health endpoints"
```

## Kubernetes Configuration

### Deployment with Health Checks
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vehicle-prediction-api
spec:
  template:
    spec:
      containers:
      - name: api
        image: vehicle-prediction/api:v2.0.0
        livenessProbe:
          httpGet:
            path: /health/live
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /health/ready
            port: 8000
          initialDelaySeconds: 5
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 3
        startupProbe:
          httpGet:
            path: /health/startup
            port: 8000
          initialDelaySeconds: 10
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 30
```

### Network Policy for Health Checks
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: health-check-access
spec:
  podSelector:
    matchLabels:
      app: vehicle-prediction-api
  ingress:
  # Allow kubelet health checks
  - from:
    - namespaceSelector:
        matchLabels:
          name: kube-system
    ports:
    - protocol: TCP
      port: 8000
  # Allow monitoring systems
  - from:
    - namespaceSelector:
        matchLabels:
          name: monitoring
    ports:
    - protocol: TCP
      port: 8000
```

## Testing Health Endpoints

### Basic Health Check Test
```bash
# Test basic health (no auth required)
curl -X GET https://api.vehicle-prediction.example.com/health \
  -H "User-Agent: External-Monitor/1.0"

# Expected: 200 OK with basic status
```

### Detailed Health Check Test
```bash
# Get JWT token first
TOKEN=$(curl -X POST https://api.vehicle-prediction.example.com/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@company.com","password":"admin123"}' \
  | jq -r '.access_token')

# Test detailed health (auth required)
curl -X GET https://api.vehicle-prediction.example.com/health/detailed \
  -H "Authorization: Bearer $TOKEN" \
  -H "User-Agent: Monitoring-System/2.0"

# Expected: 200 OK with detailed component status
```

### Internal Health Check Test
```bash
# Test from internal network with auth
curl -X GET https://api.vehicle-prediction.example.com/health/internal \
  -H "Authorization: Bearer $TOKEN" \
  -H "X-Forwarded-For: 192.168.1.100" \
  -H "User-Agent: Internal-Monitor/1.0"

# Expected: 200 OK with full diagnostics
```

### Rate Limit Test
```bash
# Test rate limiting
for i in {1..70}; do
  curl -X GET https://api.vehicle-prediction.example.com/health &
done
wait

# Expected: Some requests return 429 Too Many Requests
```

### Security Test
```bash
# Test unauthorized access to detailed health
curl -X GET https://api.vehicle-prediction.example.com/health/detailed

# Expected: 401 Unauthorized

# Test internal health from external IP
curl -X GET https://api.vehicle-prediction.example.com/health/internal \
  -H "Authorization: Bearer $TOKEN" \
  -H "X-Forwarded-For: 203.0.113.1"  # External IP

# Expected: 403 Forbidden
```

## Best Practices

### Security Best Practices
1. **Always use HTTPS** for health endpoints in production
2. **Implement proper authentication** for detailed health checks
3. **Use network policies** to restrict internal health endpoints
4. **Monitor for abuse** with rate limiting and alerting
5. **Mask sensitive data** in health responses
6. **Log security events** for audit trails

### Performance Best Practices
1. **Keep basic health checks fast** (<100ms)
2. **Use appropriate timeouts** for external dependencies
3. **Cache health results** for frequently accessed endpoints
4. **Implement circuit breakers** for external services
5. **Monitor health check performance** with metrics

### Operational Best Practices
1. **Use different health levels** for different use cases
2. **Implement graceful degradation** for non-critical components
3. **Provide actionable error messages** in health responses
4. **Set up alerting** on health check failures
5. **Regular health endpoint testing** in CI/CD pipelines

This comprehensive health check system provides robust monitoring capabilities while maintaining strong security controls and operational excellence.
