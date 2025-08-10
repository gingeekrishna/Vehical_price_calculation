# Vehicle Price Prediction Platform - Monitoring Setup Guide

## Overview

This directory contains comprehensive monitoring and alerting configurations for the Vehicle Price Prediction Platform, including:

- **Application Error Monitoring**: API errors, latency, authentication failures, model performance
- **Kubernetes Infrastructure Monitoring**: Pod health, node status, resource usage, storage issues
- **Alert Management**: Multi-channel notifications with severity-based routing
- **Dashboards**: Real-time visualization of system health and performance

## Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Prometheus    │◄──►│  AlertManager   │◄──►│    Grafana      │
│   (Metrics)     │    │ (Notifications) │    │  (Dashboards)   │
└─────────────────┘    └─────────────────┘    └─────────────────┘
          │                       │                       │
          ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│ Application     │    │ Email/Slack/    │    │ Real-time       │
│ & K8s Metrics   │    │ PagerDuty       │    │ Visualizations  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Components

### 1. Application Alerts (`prometheus/application-alerts.yml`)

#### High Priority Alerts
- **HighAPIErrorRate**: API error rate > 5%
- **ApplicationDown**: Service unavailable
- **HighPredictionErrorRate**: ML prediction failures > 10%
- **DatabaseConnectionErrors**: Database connectivity issues

#### Performance Alerts
- **HighAPILatency**: 95th percentile > 2 seconds
- **HighPredictionLatency**: 90th percentile > 5 seconds
- **ModelAccuracyDrop**: Accuracy below 85%

#### Security Alerts
- **AuthenticationFailures**: High auth failure rate
- **RateLimitExceeded**: Rate limiting violations

#### Resource Alerts
- **HighMemoryUsage**: Memory usage > 90%
- **FileDescriptorUsageHigh**: FD usage > 80%

### 2. Kubernetes Alerts (`prometheus/kubernetes-alerts.yml`)

#### Pod Health
- **PodCrashLooping**: Continuous pod restarts
- **PodNotReady**: Pods not ready for > 5 minutes
- **PodOOMKilled**: Out of memory kills

#### Node Health
- **NodeNotReady**: Node unavailable
- **NodeMemoryPressure**: Memory pressure condition
- **NodeDiskPressure**: Disk pressure condition

#### Resource Management
- **HighCPUUsage**: Container CPU > 90%
- **HighMemoryUsage**: Container memory > 90%
- **VolumeOutOfDiskSpace**: Volume < 3% free

#### Custom Resources
- **VehiclePredictionModelFailed**: Model deployment failures
- **OperatorDown**: Vehicle prediction operator unavailable

### 3. Alert Manager (`alertmanager/alertmanager.yml`)

#### Notification Channels
- **Email**: Platform teams and on-call engineers
- **Slack**: Real-time team notifications
- **PagerDuty**: Critical alert escalation
- **Microsoft Teams**: Enterprise team collaboration

#### Alert Routing
- **Critical Alerts**: Immediate multi-channel notification (< 10s)
- **Application Errors**: Application team (30s delay)
- **Infrastructure Issues**: Infrastructure team (1m delay)
- **Security Alerts**: Security team (5s delay)
- **Model Performance**: ML team (2m delay)

#### Inhibition Rules
- Suppress warning alerts when critical alerts are active
- Suppress pod alerts when node is down
- Suppress app alerts when deployment is down

### 4. Grafana Dashboard (`grafana/dashboard.json`)

#### Key Metrics
- **API Request Rate**: Requests per second by endpoint
- **Error Rate**: Percentage of failed requests
- **Response Time**: 50th and 95th percentile latency
- **Memory Usage**: Container memory utilization
- **Pod Status**: Ready/Not Ready pod counts
- **Cache Hit Rate**: Redis cache performance
- **Model Accuracy**: ML model performance metrics

## Quick Start

### 1. Deploy to Kubernetes

```bash
# Deploy the complete monitoring stack
kubectl apply -f monitoring/k8s-monitoring-stack.yaml

# Verify deployments
kubectl get pods -n monitoring
kubectl get services -n monitoring
```

### 2. Access Dashboards

```bash
# Get Grafana service URL
kubectl get svc grafana -n monitoring

# Port forward for local access
kubectl port-forward svc/grafana 3000:3000 -n monitoring

# Access at http://localhost:3000
# Default credentials: admin/admin123
```

### 3. Configure Notifications

1. **Update AlertManager configuration:**
   - Set SMTP credentials in `alertmanager.yml`
   - Configure Slack webhook URLs
   - Set PagerDuty integration keys

2. **Apply updated configuration:**
```bash
kubectl apply -f monitoring/alertmanager/alertmanager.yml
kubectl rollout restart deployment/alertmanager -n monitoring
```

## Configuration

### Email Notifications

Update SMTP settings in `alertmanager.yml`:
```yaml
global:
  smtp_smarthost: 'your-smtp-server:587'
  smtp_from: 'alerts@yourdomain.com'
  smtp_auth_username: 'your-username'
  smtp_auth_password: 'your-password'
```

### Slack Integration

Add Slack webhook URL:
```yaml
slack_configs:
  - api_url: 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
    channel: '#alerts'
```

### PagerDuty Integration

Configure PagerDuty routing key:
```yaml
pagerduty_configs:
  - routing_key: 'your-pagerduty-integration-key'
```

## Alert Runbooks

Each alert includes runbook links pointing to:
- **Troubleshooting guides**: Step-by-step resolution procedures
- **Common causes**: Known issues and solutions
- **Escalation procedures**: When and how to escalate
- **Contact information**: Relevant team contacts

## Customization

### Adding New Alerts

1. **Create alert rule** in appropriate alerts file:
```yaml
- alert: YourCustomAlert
  expr: your_metric > threshold
  for: 5m
  labels:
    severity: warning
    service: your-service
    alert_type: custom
  annotations:
    summary: "Custom alert summary"
    description: "Custom alert description"
```

2. **Configure notification routing** in AlertManager:
```yaml
routes:
  - match:
      alert_type: custom
    receiver: 'custom-team'
```

### Modifying Thresholds

Update expressions in alert rules:
- Error rates: Adjust percentage thresholds
- Latency: Modify time thresholds
- Resource usage: Change percentage limits

### Adding Metrics

1. **Add scrape configuration** in Prometheus
2. **Create visualization** in Grafana
3. **Define alerts** based on new metrics

## Troubleshooting

### Common Issues

1. **Alerts not firing:**
   - Check Prometheus targets: `http://prometheus:9090/targets`
   - Verify metric collection
   - Validate alert expressions

2. **Notifications not sent:**
   - Check AlertManager status
   - Verify SMTP/webhook configurations
   - Review alert routing rules

3. **Missing metrics:**
   - Confirm application instrumentation
   - Check Kubernetes service discovery
   - Verify network connectivity

### Debugging Commands

```bash
# Check Prometheus configuration
kubectl exec -it prometheus-pod -n monitoring -- promtool check config /etc/prometheus/prometheus.yml

# Validate alert rules
kubectl exec -it prometheus-pod -n monitoring -- promtool check rules /etc/prometheus/rules/*.yml

# Test AlertManager configuration
kubectl exec -it alertmanager-pod -n monitoring -- amtool check-config /etc/alertmanager/alertmanager.yml

# View alert status
kubectl port-forward svc/prometheus 9090:9090 -n monitoring
# Visit http://localhost:9090/alerts
```

## Performance Tuning

### Prometheus
- **Retention**: Adjust `--storage.tsdb.retention.time`
- **Scrape interval**: Balance between detail and performance
- **Resource limits**: Scale based on metrics volume

### AlertManager
- **Group settings**: Optimize grouping for noise reduction
- **Repeat intervals**: Balance between awareness and spam

### Grafana
- **Query optimization**: Use efficient PromQL queries
- **Refresh rates**: Balance real-time needs with performance

## Security Considerations

- **Authentication**: Enable authentication for all components
- **RBAC**: Implement proper Kubernetes RBAC
- **TLS**: Use TLS for inter-component communication
- **Secret management**: Store credentials in Kubernetes secrets
- **Network policies**: Restrict network access between components

## Maintenance

### Regular Tasks
- **Review alert effectiveness**: Monthly alert review
- **Update thresholds**: Adjust based on system behavior
- **Cleanup old data**: Manage Prometheus storage
- **Test notifications**: Verify alert delivery channels

### Upgrades
- **Prometheus**: Follow semantic versioning
- **AlertManager**: Coordinate with Prometheus versions
- **Grafana**: Test dashboards after upgrades
- **Dependencies**: Keep exporters and libraries updated

## Support

For issues with monitoring configuration:
1. Check the troubleshooting section
2. Review Prometheus/AlertManager logs
3. Consult the [Platform Wiki](https://github.com/gingeekrishna/Vehical_price_calculation/wiki)
4. Contact the platform team: platform-team@vehicleprediction.com
