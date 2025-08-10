#!/bin/bash
# Complete deployment script for Vehicle Prediction Platform Logging Infrastructure

set -e

echo "🚀 Deploying Vehicle Prediction Platform Logging Infrastructure..."

# Color codes for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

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
    
    print_status "Prerequisites check passed ✓"
}

# Create monitoring namespace
create_namespace() {
    print_status "Creating monitoring namespace..."
    kubectl apply -f - <<EOF
apiVersion: v1
kind: Namespace
metadata:
  name: monitoring
  labels:
    name: monitoring
    purpose: observability
EOF
    print_status "Namespace created ✓"
}

# Deploy Elasticsearch
deploy_elasticsearch() {
    print_status "Deploying Elasticsearch cluster..."
    
    kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: elasticsearch
  namespace: monitoring
spec:
  serviceName: elasticsearch
  replicas: 1
  selector:
    matchLabels:
      app: elasticsearch
  template:
    metadata:
      labels:
        app: elasticsearch
    spec:
      containers:
      - name: elasticsearch
        image: docker.elastic.co/elasticsearch/elasticsearch:8.11.0
        ports:
        - containerPort: 9200
        - containerPort: 9300
        env:
        - name: discovery.type
          value: single-node
        - name: ES_JAVA_OPTS
          value: "-Xms1g -Xmx1g"
        - name: xpack.security.enabled
          value: "false"
        - name: xpack.security.enrollment.enabled
          value: "false"
        - name: cluster.name
          value: "vehicle-prediction-logs"
        volumeMounts:
        - name: elasticsearch-data
          mountPath: /usr/share/elasticsearch/data
        - name: elasticsearch-config
          mountPath: /usr/share/elasticsearch/config/elasticsearch.yml
          subPath: elasticsearch.yml
        resources:
          limits:
            memory: 2Gi
            cpu: 1000m
          requests:
            memory: 1Gi
            cpu: 500m
      volumes:
      - name: elasticsearch-config
        configMap:
          name: elasticsearch-config
  volumeClaimTemplates:
  - metadata:
      name: elasticsearch-data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 10Gi
---
apiVersion: v1
kind: Service
metadata:
  name: elasticsearch
  namespace: monitoring
spec:
  selector:
    app: elasticsearch
  ports:
  - port: 9200
    targetPort: 9200
    name: rest
  - port: 9300
    targetPort: 9300
    name: inter-node
EOF

    print_status "Waiting for Elasticsearch to be ready..."
    kubectl wait --for=condition=ready pod -l app=elasticsearch -n monitoring --timeout=300s
    print_status "Elasticsearch deployed successfully ✓"
}

# Deploy Kibana
deploy_kibana() {
    print_status "Deploying Kibana..."
    
    kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: kibana
  namespace: monitoring
spec:
  replicas: 1
  selector:
    matchLabels:
      app: kibana
  template:
    metadata:
      labels:
        app: kibana
    spec:
      containers:
      - name: kibana
        image: docker.elastic.co/kibana/kibana:8.11.0
        ports:
        - containerPort: 5601
        env:
        - name: ELASTICSEARCH_HOSTS
          value: "http://elasticsearch:9200"
        volumeMounts:
        - name: kibana-config
          mountPath: /usr/share/kibana/config/kibana.yml
          subPath: kibana.yml
        resources:
          limits:
            memory: 1Gi
            cpu: 500m
          requests:
            memory: 512Mi
            cpu: 250m
      volumes:
      - name: kibana-config
        configMap:
          name: kibana-config
---
apiVersion: v1
kind: Service
metadata:
  name: kibana
  namespace: monitoring
spec:
  selector:
    app: kibana
  ports:
  - port: 5601
    targetPort: 5601
  type: ClusterIP
EOF

    print_status "Waiting for Kibana to be ready..."
    kubectl wait --for=condition=ready pod -l app=kibana -n monitoring --timeout=300s
    print_status "Kibana deployed successfully ✓"
}

# Deploy Logstash
deploy_logstash() {
    print_status "Deploying Logstash..."
    
    kubectl apply -f - <<EOF
apiVersion: apps/v1
kind: Deployment
metadata:
  name: logstash
  namespace: monitoring
spec:
  replicas: 1
  selector:
    matchLabels:
      app: logstash
  template:
    metadata:
      labels:
        app: logstash
    spec:
      containers:
      - name: logstash
        image: docker.elastic.co/logstash/logstash:8.11.0
        ports:
        - containerPort: 5044
        - containerPort: 8080
        - containerPort: 9600
        env:
        - name: LS_JAVA_OPTS
          value: "-Xms512m -Xmx512m"
        volumeMounts:
        - name: logstash-config
          mountPath: /usr/share/logstash/pipeline/logstash.conf
          subPath: logstash.conf
        - name: logstash-templates
          mountPath: /usr/share/logstash/templates/
        resources:
          limits:
            memory: 1Gi
            cpu: 500m
          requests:
            memory: 512Mi
            cpu: 250m
      volumes:
      - name: logstash-config
        configMap:
          name: logstash-config
      - name: logstash-templates
        configMap:
          name: logstash-templates
---
apiVersion: v1
kind: Service
metadata:
  name: logstash
  namespace: monitoring
spec:
  selector:
    app: logstash
  ports:
  - port: 5044
    targetPort: 5044
    name: beats
  - port: 8080
    targetPort: 8080
    name: http
  - port: 9600
    targetPort: 9600
    name: api
EOF

    print_status "Waiting for Logstash to be ready..."
    kubectl wait --for=condition=ready pod -l app=logstash -n monitoring --timeout=300s
    print_status "Logstash deployed successfully ✓"
}

# Deploy Fluentd
deploy_fluentd() {
    print_status "Deploying Fluentd DaemonSet..."
    
    kubectl apply -f - <<EOF
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRole
metadata:
  name: fluentd
rules:
- apiGroups:
  - ""
  resources:
  - pods
  - namespaces
  - nodes
  - nodes/proxy
  verbs:
  - get
  - list
  - watch
---
apiVersion: rbac.authorization.k8s.io/v1
kind: ClusterRoleBinding
metadata:
  name: fluentd
roleRef:
  kind: ClusterRole
  name: fluentd
  apiGroup: rbac.authorization.k8s.io
subjects:
- kind: ServiceAccount
  name: fluentd
  namespace: monitoring
---
apiVersion: v1
kind: ServiceAccount
metadata:
  name: fluentd
  namespace: monitoring
---
apiVersion: apps/v1
kind: DaemonSet
metadata:
  name: fluentd
  namespace: monitoring
spec:
  selector:
    matchLabels:
      name: fluentd
  template:
    metadata:
      labels:
        name: fluentd
    spec:
      serviceAccount: fluentd
      serviceAccountName: fluentd
      tolerations:
      - key: node-role.kubernetes.io/control-plane
        operator: Exists
        effect: NoSchedule
      - key: node-role.kubernetes.io/master
        operator: Exists
        effect: NoSchedule
      containers:
      - name: fluentd
        image: fluent/fluentd-kubernetes-daemonset:v1.16-debian-elasticsearch7-1
        env:
        - name: FLUENT_ELASTICSEARCH_HOST
          value: "elasticsearch.monitoring.svc.cluster.local"
        - name: FLUENT_ELASTICSEARCH_PORT
          value: "9200"
        - name: FLUENT_ELASTICSEARCH_SCHEME
          value: "http"
        - name: FLUENTD_SYSTEMD_CONF
          value: "disable"
        - name: FLUENT_CONTAINER_TAIL_EXCLUDE_PATH
          value: /var/log/containers/fluent*
        - name: FLUENT_CONTAINER_TAIL_PARSER_TYPE
          value: /^(?<time>.+) (?<stream>stdout|stderr)( (?<logtag>.))? (?<log>.*)$/
        resources:
          limits:
            memory: 512Mi
            cpu: 200m
          requests:
            memory: 200Mi
            cpu: 100m
        volumeMounts:
        - name: fluentd-config
          mountPath: /fluentd/etc/fluent.conf
          subPath: fluent.conf
        - name: varlog
          mountPath: /var/log
        - name: varlibdockercontainers
          mountPath: /var/lib/docker/containers
          readOnly: true
        - name: journal
          mountPath: /var/log/journal
          readOnly: true
        - name: systemd
          mountPath: /etc/systemd
          readOnly: true
        - name: machine-id
          mountPath: /etc/machine-id
          readOnly: true
      terminationGracePeriodSeconds: 30
      volumes:
      - name: fluentd-config
        configMap:
          name: fluentd-config
      - name: varlog
        hostPath:
          path: /var/log
      - name: varlibdockercontainers
        hostPath:
          path: /var/lib/docker/containers
      - name: journal
        hostPath:
          path: /var/log/journal
      - name: systemd
        hostPath:
          path: /etc/systemd
      - name: machine-id
        hostPath:
          path: /etc/machine-id
          type: File
EOF

    print_status "Waiting for Fluentd to be ready..."
    kubectl rollout status daemonset/fluentd -n monitoring --timeout=300s
    print_status "Fluentd deployed successfully ✓"
}

# Create ConfigMaps
create_configmaps() {
    print_status "Creating configuration ConfigMaps..."
    
    # Elasticsearch config
    kubectl create configmap elasticsearch-config -n monitoring \
        --from-file=elasticsearch.yml=monitoring/logging/elasticsearch.yml \
        --dry-run=client -o yaml | kubectl apply -f -
    
    # Kibana config
    kubectl create configmap kibana-config -n monitoring \
        --from-file=kibana.yml=monitoring/logging/kibana.yml \
        --dry-run=client -o yaml | kubectl apply -f -
    
    # Logstash config
    kubectl create configmap logstash-config -n monitoring \
        --from-file=logstash.conf=monitoring/logging/logstash/logstash.conf \
        --dry-run=client -o yaml | kubectl apply -f -
    
    # Logstash templates
    kubectl create configmap logstash-templates -n monitoring \
        --from-file=monitoring/logging/logstash/templates/ \
        --dry-run=client -o yaml | kubectl apply -f -
    
    # Fluentd config
    kubectl create configmap fluentd-config -n monitoring \
        --from-file=fluent.conf=monitoring/logging/fluentd/fluent.conf \
        --dry-run=client -o yaml | kubectl apply -f -
    
    print_status "ConfigMaps created successfully ✓"
}

# Setup index templates
setup_index_templates() {
    print_status "Setting up Elasticsearch index templates..."
    
    # Wait for Elasticsearch to be fully ready
    sleep 30
    
    # Get Elasticsearch pod name
    ES_POD=$(kubectl get pods -n monitoring -l app=elasticsearch -o jsonpath="{.items[0].metadata.name}")
    
    # Copy and execute index template setup
    kubectl exec -i $ES_POD -n monitoring -- bash -c "
        cd /usr/share/elasticsearch
        curl -X PUT 'localhost:9200/_index_template/vehicle-prediction-app-logs' \
            -H 'Content-Type: application/json' \
            -d '{
                \"index_patterns\": [\"vehicle-prediction-app-logs-*\"],
                \"template\": {
                    \"settings\": {
                        \"number_of_shards\": 2,
                        \"number_of_replicas\": 1
                    },
                    \"mappings\": {
                        \"properties\": {
                            \"@timestamp\": { \"type\": \"date\" },
                            \"level\": { \"type\": \"keyword\" },
                            \"service\": { \"type\": \"keyword\" },
                            \"correlation_id\": { \"type\": \"keyword\" },
                            \"api_endpoint\": { \"type\": \"keyword\" },
                            \"http_status\": { \"type\": \"integer\" },
                            \"response_time\": { \"type\": \"float\" },
                            \"prediction_model\": { \"type\": \"keyword\" },
                            \"predicted_price\": { \"type\": \"float\" }
                        }
                    }
                }
            }'
    "
    
    print_status "Index templates configured ✓"
}

# Verify deployment
verify_deployment() {
    print_status "Verifying deployment..."
    
    # Check all pods are running
    kubectl get pods -n monitoring
    
    # Check services
    kubectl get svc -n monitoring
    
    # Test Elasticsearch
    ES_POD=$(kubectl get pods -n monitoring -l app=elasticsearch -o jsonpath="{.items[0].metadata.name}")
    if kubectl exec $ES_POD -n monitoring -- curl -s localhost:9200/_cluster/health | grep -q "green\|yellow"; then
        print_status "Elasticsearch health check passed ✓"
    else
        print_warning "Elasticsearch health check failed"
    fi
    
    # Test Kibana
    KIBANA_POD=$(kubectl get pods -n monitoring -l app=kibana -o jsonpath="{.items[0].metadata.name}")
    if kubectl exec $KIBANA_POD -n monitoring -- curl -s localhost:5601/api/status | grep -q "available"; then
        print_status "Kibana health check passed ✓"
    else
        print_warning "Kibana health check failed"
    fi
    
    print_status "Deployment verification completed ✓"
}

# Setup port forwarding
setup_access() {
    print_status "Setting up access to logging infrastructure..."
    
    echo ""
    echo "🎉 Deployment completed successfully!"
    echo ""
    echo "Access your logging infrastructure:"
    echo "1. Kibana Dashboard:"
    echo "   kubectl port-forward svc/kibana -n monitoring 5601:5601"
    echo "   Then open: http://localhost:5601"
    echo ""
    echo "2. Elasticsearch API:"
    echo "   kubectl port-forward svc/elasticsearch -n monitoring 9200:9200"
    echo "   Then access: http://localhost:9200"
    echo ""
    echo "3. Logstash API:"
    echo "   kubectl port-forward svc/logstash -n monitoring 9600:9600"
    echo "   Then access: http://localhost:9600"
    echo ""
    echo "Index patterns to create in Kibana:"
    echo "- vehicle-prediction-app-logs-*"
    echo "- vehicle-prediction-k8s-logs-*"
    echo "- vehicle-prediction-node-logs-*"
    echo "- vehicle-prediction-cluster-logs-*"
    echo ""
    echo "📚 For detailed usage instructions, see monitoring/logging/README.md"
}

# Main execution
main() {
    echo "🚀 Vehicle Prediction Platform - Logging Infrastructure Deployment"
    echo "=================================================================="
    
    check_prerequisites
    create_namespace
    create_configmaps
    deploy_elasticsearch
    deploy_kibana
    deploy_logstash
    deploy_fluentd
    setup_index_templates
    verify_deployment
    setup_access
}

# Run main function
main "$@"
