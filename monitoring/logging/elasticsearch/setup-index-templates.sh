# Elasticsearch Index Templates Setup Script
# Run these commands to create index templates for different log types

# Application Logs Index Template
curl -X PUT "elasticsearch:9200/_index_template/vehicle-prediction-app-logs" \
-H "Content-Type: application/json" \
-d '{
  "index_patterns": ["vehicle-prediction-app-logs-*"],
  "priority": 200,
  "template": {
    "settings": {
      "number_of_shards": 2,
      "number_of_replicas": 1,
      "index.refresh_interval": "30s",
      "index.translog.flush_threshold_size": "1gb",
      "index.codec": "best_compression"
    },
    "mappings": {
      "properties": {
        "@timestamp": {"type": "date"},
        "timestamp": {"type": "date"},
        "level": {"type": "keyword"},
        "log_level": {"type": "keyword"},
        "message": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 256}}},
        "service": {"type": "keyword"},
        "component": {"type": "keyword"},
        "request_id": {"type": "keyword"},
        "correlation_id": {"type": "keyword"},
        "user_id": {"type": "keyword"},
        "api_endpoint": {"type": "keyword"},
        "http_method": {"type": "keyword"},
        "http_status": {"type": "integer"},
        "response_time": {"type": "float"},
        "prediction_model": {"type": "keyword"},
        "prediction_accuracy": {"type": "float"},
        "error_type": {"type": "keyword"},
        "environment": {"type": "keyword"},
        "cluster_name": {"type": "keyword"},
        "kubernetes": {
          "properties": {
            "namespace_name": {"type": "keyword"},
            "pod_name": {"type": "keyword"},
            "container_name": {"type": "keyword"}
          }
        }
      }
    }
  }
}'

# POD Logs Index Template
curl -X PUT "elasticsearch:9200/_index_template/vehicle-prediction-pod-logs" \
-H "Content-Type: application/json" \
-d '{
  "index_patterns": ["vehicle-prediction-pod-logs-*"],
  "priority": 200,
  "template": {
    "settings": {
      "number_of_shards": 3,
      "number_of_replicas": 1,
      "index.refresh_interval": "60s",
      "index.codec": "best_compression"
    },
    "mappings": {
      "properties": {
        "@timestamp": {"type": "date"},
        "log": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 1024}}},
        "stream": {"type": "keyword"},
        "kubernetes": {
          "properties": {
            "namespace_name": {"type": "keyword"},
            "pod_name": {"type": "keyword"},
            "container_name": {"type": "keyword"},
            "container_image": {"type": "keyword"},
            "host": {"type": "keyword"},
            "pod_labels": {"type": "object", "dynamic": true},
            "pod_annotations": {"type": "object", "dynamic": true}
          }
        },
        "log_level": {"type": "keyword"},
        "environment": {"type": "keyword"},
        "cluster_name": {"type": "keyword"},
        "node_name": {"type": "keyword"}
      }
    }
  }
}'

# Node Logs Index Template
curl -X PUT "elasticsearch:9200/_index_template/vehicle-prediction-node-logs" \
-H "Content-Type: application/json" \
-d '{
  "index_patterns": ["vehicle-prediction-node-logs-*"],
  "priority": 200,
  "template": {
    "settings": {
      "number_of_shards": 2,
      "number_of_replicas": 1,
      "index.refresh_interval": "60s"
    },
    "mappings": {
      "properties": {
        "@timestamp": {"type": "date"},
        "message": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 1024}}},
        "hostname": {"type": "keyword"},
        "systemd_unit": {"type": "keyword"},
        "_SYSTEMD_UNIT": {"type": "keyword"},
        "_HOSTNAME": {"type": "keyword"},
        "PRIORITY": {"type": "integer"},
        "_PID": {"type": "integer"},
        "_COMM": {"type": "keyword"},
        "log_level": {"type": "keyword"},
        "environment": {"type": "keyword"},
        "cluster_name": {"type": "keyword"},
        "node_name": {"type": "keyword"},
        "audit_type": {"type": "keyword"}
      }
    }
  }
}'

# Cluster Logs Index Template
curl -X PUT "elasticsearch:9200/_index_template/vehicle-prediction-cluster-logs" \
-H "Content-Type: application/json" \
-d '{
  "index_patterns": ["vehicle-prediction-cluster-logs-*"],
  "priority": 200,
  "template": {
    "settings": {
      "number_of_shards": 1,
      "number_of_replicas": 1,
      "index.refresh_interval": "60s"
    },
    "mappings": {
      "properties": {
        "@timestamp": {"type": "date"},
        "message": {"type": "text", "fields": {"keyword": {"type": "keyword", "ignore_above": 1024}}},
        "hostname": {"type": "keyword"},
        "component": {"type": "keyword"},
        "level": {"type": "keyword"},
        "source": {"type": "keyword"},
        "_SYSTEMD_UNIT": {"type": "keyword"},
        "_PID": {"type": "integer"},
        "log_level": {"type": "keyword"},
        "environment": {"type": "keyword"},
        "cluster_name": {"type": "keyword"},
        "api_version": {"type": "keyword"},
        "namespace": {"type": "keyword"},
        "reason": {"type": "keyword"},
        "event_type": {"type": "keyword"}
      }
    }
  }
}'
