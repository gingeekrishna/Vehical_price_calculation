# Logging Infrastructure Deployment Guide
# Complete setup for POD, Node, Cluster, and Application Logging

## Overview
This logging infrastructure provides comprehensive log collection, processing, and visualization for the Vehicle Prediction Platform across all infrastructure layers:

- **Application Logs**: Vehicle prediction API, database operations, ML predictions
- **POD Logs**: All Kubernetes pod logs with metadata enrichment
- **Node Logs**: System logs, kubelet, container runtime, kernel events
- **Cluster Logs**: API server, controller manager, scheduler, etcd audit logs

## Architecture Components

### 1. Fluentd (Log Collection)
- **DaemonSet deployment** on all cluster nodes
- **Systemd journal integration** for node-level logs
- **Kubernetes metadata enrichment** for pod logs
- **Multi-source collection** from files, journald, and API server

### 2. Logstash (Log Processing)
- **Log parsing and enrichment** with category-based routing
- **Performance monitoring** with response time classification
- **Security event detection** and alerting
- **Index template management** for optimized storage

### 3. Elasticsearch (Log Storage)
- **Index lifecycle management** with automatic rotation
- **Optimized mappings** for different log types
- **Clustered deployment** with replication for high availability
- **Performance tuning** for log ingestion and search

### 4. Kibana (Log Visualization)
- **Pre-configured dashboards** for each log category
- **Real-time monitoring** with alerting capabilities
- **Advanced analytics** for performance and error tracking
- **Custom visualizations** for ML prediction metrics

## Quick Deployment

### 1. Deploy the Complete ELK Stack
```bash
# Deploy all logging components
kubectl apply -f monitoring/logging/k8s-logging-stack.yaml

# Wait for all components to be ready
kubectl wait --for=condition=ready pod -l app=elasticsearch -n monitoring --timeout=300s
kubectl wait --for=condition=ready pod -l app=kibana -n monitoring --timeout=300s
kubectl wait --for=condition=ready pod -l app=logstash -n monitoring --timeout=300s
```

### 2. Setup Index Templates
```bash
# Apply Elasticsearch index templates
kubectl exec -it elasticsearch-0 -n monitoring -- /bin/bash -c "
cd /usr/share/elasticsearch/config/templates
./setup-index-templates.sh
"
```

### 3. Configure Application Logging
```python
# Add to your FastAPI application startup
from src.vehicle_sdk.logging_config import setup_logging, ApplicationLogger

# Initialize structured logging
setup_logging()
app_logger = ApplicationLogger("vehicle_prediction_api")

# Use throughout your application
app_logger.log_request_start(request_id, "POST", "/predict", correlation_id=correlation_id)
```

### 4. Access Kibana Dashboard
```bash
# Port forward to access Kibana
kubectl port-forward svc/kibana -n monitoring 5601:5601

# Open browser to http://localhost:5601
```

## Log Categories and Indices

### Application Logs (`vehicle-prediction-app-logs-*`)
**Sources**: FastAPI application, ML models, business logic
**Key Fields**:
- `correlation_id`: Request tracing across services
- `api_endpoint`, `http_method`, `http_status`: API request details
- `prediction_model`, `predicted_price`, `prediction_confidence`: ML metrics
- `response_time`, `processing_time`: Performance metrics
- `error_type`, `error_code`, `stack_trace`: Error tracking

**Sample Query**:
```json
{
  "query": {
    "bool": {
      "must": [
        { "term": { "service": "vehicle-prediction-api" } },
        { "range": { "response_time": { "gte": 2.0 } } }
      ]
    }
  }
}
```

### POD Logs (`vehicle-prediction-k8s-logs-*`)
**Sources**: All Kubernetes pods across all namespaces
**Key Fields**:
- `kubernetes.namespace_name`, `kubernetes.pod_name`: Pod identification
- `kubernetes.container_name`: Container within pod
- `kubernetes.labels.app`: Application labels
- `log`: Raw container log output
- `stream`: stdout/stderr stream identifier

**Sample Query**:
```json
{
  "query": {
    "bool": {
      "must": [
        { "term": { "kubernetes.namespace_name": "vehicle-prediction" } },
        { "term": { "level": "ERROR" } }
      ]
    }
  }
}
```

### Node Logs (`vehicle-prediction-node-logs-*`)
**Sources**: System logs, kubelet, container runtime, kernel
**Key Fields**:
- `hostname`: Node identifier
- `systemd_unit`: Systemd service name
- `program`: Process name
- `facility`, `severity`: Syslog classification
- `source`: Log file source

**Sample Query**:
```json
{
  "query": {
    "bool": {
      "must": [
        { "term": { "systemd_unit": "kubelet.service" } },
        { "term": { "severity": "error" } }
      ]
    }
  }
}
```

### Cluster Logs (`vehicle-prediction-cluster-logs-*`)
**Sources**: API server, controller manager, scheduler, etcd
**Key Fields**:
- `component`: Control plane component
- `verb`: API operation (GET, POST, PUT, DELETE)
- `objectRef.kind`, `objectRef.name`: Kubernetes resource
- `user.username`: API client
- `responseStatus.code`: HTTP response code

**Sample Query**:
```json
{
  "query": {
    "bool": {
      "must": [
        { "term": { "component": "kube-apiserver" } },
        { "range": { "responseStatus.code": { "gte": 400 } } }
      ]
    }
  }
}
```

## Dashboard Configuration

### 1. Import Pre-built Dashboards
After Kibana is running, import the following dashboards:

#### Application Performance Dashboard
- API response time trends
- Error rate by endpoint
- ML prediction accuracy over time
- Database operation performance
- Cache hit/miss ratios

#### Infrastructure Health Dashboard
- Pod restart counts by namespace
- Node resource utilization from logs
- Kubelet error frequency
- Container runtime issues

#### Security Monitoring Dashboard
- Authentication failures
- Unauthorized API access attempts
- Suspicious user activity patterns
- Security event timeline

#### Operational Overview Dashboard
- Log volume by category
- Error distribution across services
- Performance bottleneck identification
- Real-time system health

### 2. Index Pattern Setup
Create index patterns in Kibana:

1. **Application Logs**: `vehicle-prediction-app-logs-*`
   - Time field: `@timestamp`
   - Refresh interval: 30 seconds

2. **Kubernetes Logs**: `vehicle-prediction-k8s-logs-*`
   - Time field: `@timestamp`
   - Refresh interval: 15 seconds

3. **Node Logs**: `vehicle-prediction-node-logs-*`
   - Time field: `@timestamp`
   - Refresh interval: 60 seconds

4. **Cluster Logs**: `vehicle-prediction-cluster-logs-*`
   - Time field: `@timestamp`
   - Refresh interval: 30 seconds

## Alerting Rules

### Critical Application Alerts
```yaml
# High API Error Rate
alert: HighAPIErrorRate
expr: |
  (
    sum(rate(http_requests_total{status=~"5.."}[5m])) /
    sum(rate(http_requests_total[5m]))
  ) > 0.05
for: 2m
labels:
  severity: critical
  service: vehicle-prediction-api
annotations:
  summary: "High API error rate detected"
  description: "API error rate is {{ $value | humanizePercentage }} over the last 5 minutes"

# Low Prediction Confidence
alert: LowPredictionConfidence
expr: avg(prediction_confidence) < 0.6
for: 5m
labels:
  severity: warning
  service: ml-model
annotations:
  summary: "ML model confidence dropping"
  description: "Average prediction confidence is {{ $value | humanizePercentage }}"
```

### Infrastructure Health Alerts
```yaml
# Pod Crash Loop
alert: PodCrashLooping
expr: increase(kube_pod_container_status_restarts_total[1h]) > 5
for: 5m
labels:
  severity: warning
  component: kubernetes
annotations:
  summary: "Pod {{ $labels.pod }} is crash looping"
  description: "Pod has restarted {{ $value }} times in the last hour"

# Node Log Errors
alert: HighNodeErrorRate
expr: |
  sum(rate(node_log_errors_total[5m])) by (hostname) > 10
for: 3m
labels:
  severity: warning
  component: node
annotations:
  summary: "High error rate on node {{ $labels.hostname }}"
  description: "Node is generating {{ $value }} errors per second"
```

## Performance Optimization

### Elasticsearch Tuning
```yaml
# Cluster settings for log ingestion
PUT /_cluster/settings
{
  "persistent": {
    "indices.memory.index_buffer_size": "20%",
    "indices.memory.min_index_buffer_size": "96mb",
    "thread_pool.write.queue_size": 1000,
    "thread_pool.search.queue_size": 1000
  }
}

# Index template settings for performance
{
  "settings": {
    "refresh_interval": "30s",
    "number_of_replicas": 0,
    "index.translog.flush_threshold_size": "1gb",
    "index.merge.policy.max_merged_segment": "2gb"
  }
}
```

### Logstash Tuning
```yaml
# Pipeline settings for high throughput
pipeline.workers: 4
pipeline.batch.size: 1000
pipeline.batch.delay: 50
queue.type: persisted
queue.max_bytes: 2gb
```

### Fluentd Optimization
```xml
# Buffer configuration for performance
<buffer>
  @type file
  path /var/log/fluentd-buffers/
  flush_mode interval
  flush_interval 10s
  chunk_limit_size 32MB
  queue_limit_length 128
  retry_max_interval 30
  retry_forever true
</buffer>
```

## Monitoring and Maintenance

### Log Retention Policy
```json
# Index Lifecycle Management policy
PUT /_ilm/policy/vehicle-prediction-logs-policy
{
  "policy": {
    "phases": {
      "hot": {
        "actions": {
          "rollover": {
            "max_size": "5gb",
            "max_age": "1d"
          }
        }
      },
      "warm": {
        "min_age": "7d",
        "actions": {
          "allocate": {
            "number_of_replicas": 0
          }
        }
      },
      "delete": {
        "min_age": "30d"
      }
    }
  }
}
```

### Health Checks
```bash
# Check Elasticsearch cluster health
curl -X GET "elasticsearch:9200/_cluster/health?pretty"

# Check index status
curl -X GET "elasticsearch:9200/_cat/indices/vehicle-prediction-*?v"

# Check Fluentd metrics
kubectl exec -it fluentd-xxx -n monitoring -- curl localhost:24220/api/plugins.json

# Check Logstash pipeline stats
curl -X GET "logstash:9600/_node/stats/pipelines?pretty"
```

### Troubleshooting

#### Common Issues and Solutions

1. **Fluentd not collecting logs**
   ```bash
   # Check Fluentd pod logs
   kubectl logs -f daemonset/fluentd -n monitoring
   
   # Verify RBAC permissions
   kubectl auth can-i get pods --as=system:serviceaccount:monitoring:fluentd
   ```

2. **Elasticsearch storage issues**
   ```bash
   # Check disk usage
   curl -X GET "elasticsearch:9200/_cat/allocation?v"
   
   # Clear old indices
   curl -X DELETE "elasticsearch:9200/vehicle-prediction-*-2024.01.*"
   ```

3. **Kibana dashboard not loading**
   ```bash
   # Check Kibana logs
   kubectl logs -f deployment/kibana -n monitoring
   
   # Verify Elasticsearch connectivity
   kubectl exec -it kibana-xxx -n monitoring -- curl elasticsearch:9200/_cluster/health
   ```

4. **High memory usage**
   ```bash
   # Check JVM heap usage
   curl -X GET "elasticsearch:9200/_nodes/stats/jvm?pretty"
   
   # Adjust heap size in deployment
   kubectl patch statefulset elasticsearch -n monitoring -p '{"spec":{"template":{"spec":{"containers":[{"name":"elasticsearch","env":[{"name":"ES_JAVA_OPTS","value":"-Xms2g -Xmx2g"}]}]}}}}'
   ```

## Integration with Application

### FastAPI Integration Example
```python
from src.vehicle_sdk.logging_config import ApplicationLogger
import time
import uuid

app_logger = ApplicationLogger("vehicle_prediction_api")

@app.middleware("http")
async def logging_middleware(request: Request, call_next):
    request_id = str(uuid.uuid4())
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    start_time = time.time()
    
    # Log request start
    app_logger.log_request_start(
        request_id=request_id,
        method=request.method,
        endpoint=str(request.url.path),
        correlation_id=correlation_id
    )
    
    response = await call_next(request)
    
    # Log request completion
    app_logger.log_request_end(
        request_id=request_id,
        status_code=response.status_code,
        response_time=time.time() - start_time,
        correlation_id=correlation_id
    )
    
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Correlation-ID"] = correlation_id
    
    return response
```

This comprehensive logging infrastructure provides full observability across your Vehicle Prediction Platform, enabling effective monitoring, debugging, and performance optimization at all levels of the system.
