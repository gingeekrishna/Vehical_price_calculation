"""
Kubernetes Operator for Vehicle Prediction Models

This operator manages the lifecycle of vehicle price prediction models,
including training, deployment, and monitoring. Demonstrates advanced
Kubernetes programming with custom resources and controllers.
"""

import asyncio
import logging
import yaml
import json
from datetime import datetime, timedelta
from typing import Dict, Any, Optional

import kopf
import kubernetes
from kubernetes.client import ApiClient, CustomObjectsApi, AppsV1Api, CoreV1Api
from kubernetes.client.rest import ApiException

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Kubernetes clients
api_client = ApiClient()
custom_api = CustomObjectsApi(api_client)
apps_api = AppsV1Api(api_client)
core_api = CoreV1Api(api_client)

# Constants
GROUP = "ml.vehicleprice.io"
VERSION = "v1"
PLURAL = "vehiclepredictionmodels"


@kopf.on.startup()
def startup_handler(settings: kopf.OperatorSettings, **_):
    """Configure operator startup settings."""
    settings.peering.priority = 100
    settings.peering.name = "vehicle-prediction-operator"
    settings.watching.connect_timeout = 60
    settings.watching.server_timeout = 300
    logger.info("Vehicle Prediction Model Operator starting up...")


@kopf.on.create(GROUP, VERSION, PLURAL)
async def create_model(spec: Dict[str, Any], name: str, namespace: str, **kwargs):
    """
    Handle creation of a VehiclePredictionModel resource.
    
    This function is called when a new VehiclePredictionModel CRD is created.
    It sets up the model training pipeline and deployment.
    """
    logger.info(f"Creating VehiclePredictionModel: {name} in namespace: {namespace}")
    
    try:
        # Update status to Pending
        await update_status(name, namespace, {
            "phase": "Pending",
            "conditions": [{
                "type": "Initializing",
                "status": "True",
                "lastTransitionTime": datetime.now().isoformat(),
                "reason": "ResourceCreated",
                "message": "Model resource created, initializing..."
            }]
        })
        
        # Validate spec
        validation_result = validate_model_spec(spec)
        if not validation_result["valid"]:
            raise kopf.PermanentError(f"Invalid spec: {validation_result['errors']}")
        
        # Create ConfigMap for model configuration
        await create_model_config(name, namespace, spec)
        
        # Create training job if needed
        if should_train_model(spec):
            await create_training_job(name, namespace, spec)
            await update_status(name, namespace, {
                "phase": "Training",
                "conditions": [{
                    "type": "Training",
                    "status": "True", 
                    "lastTransitionTime": datetime.now().isoformat(),
                    "reason": "TrainingStarted",
                    "message": "Model training job started"
                }]
            })
        else:
            # Skip training, go directly to deployment
            await deploy_model(name, namespace, spec)
        
        logger.info(f"Successfully created VehiclePredictionModel: {name}")
        
    except Exception as e:
        logger.error(f"Failed to create model {name}: {str(e)}")
        await update_status(name, namespace, {
            "phase": "Failed",
            "conditions": [{
                "type": "Failed",
                "status": "True",
                "lastTransitionTime": datetime.now().isoformat(),
                "reason": "CreationFailed",
                "message": str(e)
            }]
        })
        raise


@kopf.on.update(GROUP, VERSION, PLURAL)
async def update_model(spec: Dict[str, Any], name: str, namespace: str, **kwargs):
    """
    Handle updates to a VehiclePredictionModel resource.
    """
    logger.info(f"Updating VehiclePredictionModel: {name} in namespace: {namespace}")
    
    try:
        await update_status(name, namespace, {
            "phase": "Updating",
            "conditions": [{
                "type": "Updating",
                "status": "True",
                "lastTransitionTime": datetime.now().isoformat(),
                "reason": "ResourceUpdated",
                "message": "Model resource updated, applying changes..."
            }]
        })
        
        # Update deployment with new configuration
        await update_model_deployment(name, namespace, spec)
        
        await update_status(name, namespace, {
            "phase": "Ready",
            "conditions": [{
                "type": "Ready",
                "status": "True",
                "lastTransitionTime": datetime.now().isoformat(),
                "reason": "UpdateCompleted",
                "message": "Model successfully updated"
            }]
        })
        
        logger.info(f"Successfully updated VehiclePredictionModel: {name}")
        
    except Exception as e:
        logger.error(f"Failed to update model {name}: {str(e)}")
        await update_status(name, namespace, {
            "phase": "Failed",
            "conditions": [{
                "type": "Failed",
                "status": "True",
                "lastTransitionTime": datetime.now().isoformat(),
                "reason": "UpdateFailed",
                "message": str(e)
            }]
        })
        raise


@kopf.on.delete(GROUP, VERSION, PLURAL)
async def delete_model(spec: Dict[str, Any], name: str, namespace: str, **kwargs):
    """
    Handle deletion of a VehiclePredictionModel resource.
    """
    logger.info(f"Deleting VehiclePredictionModel: {name} in namespace: {namespace}")
    
    try:
        # Clean up associated resources
        await cleanup_model_resources(name, namespace)
        logger.info(f"Successfully deleted VehiclePredictionModel: {name}")
        
    except Exception as e:
        logger.error(f"Failed to delete model {name}: {str(e)}")
        # Don't raise here to allow deletion to proceed


@kopf.timer(GROUP, VERSION, PLURAL, interval=300)  # Check every 5 minutes
async def monitor_model(spec: Dict[str, Any], name: str, namespace: str, **kwargs):
    """
    Periodic monitoring of model health and performance.
    """
    try:
        # Check if model needs retraining
        if should_retrain_model(spec, name, namespace):
            logger.info(f"Triggering retraining for model: {name}")
            await retrain_model(name, namespace, spec)
        
        # Check deployment health
        await check_deployment_health(name, namespace)
        
        # Update metrics
        await update_model_metrics(name, namespace)
        
    except Exception as e:
        logger.error(f"Monitoring failed for model {name}: {str(e)}")


# Helper functions

def validate_model_spec(spec: Dict[str, Any]) -> Dict[str, Any]:
    """Validate the model specification."""
    errors = []
    
    # Required fields
    required_fields = ["modelName", "modelType", "version"]
    for field in required_fields:
        if field not in spec:
            errors.append(f"Missing required field: {field}")
    
    # Validate model type
    valid_types = ["random_forest", "xgboost", "linear_regression", "neural_network"]
    if spec.get("modelType") not in valid_types:
        errors.append(f"Invalid modelType. Must be one of: {valid_types}")
    
    # Validate deployment configuration
    deployment = spec.get("deployment", {})
    replicas = deployment.get("replicas", 2)
    if not isinstance(replicas, int) or replicas < 1 or replicas > 10:
        errors.append("Replicas must be an integer between 1 and 10")
    
    return {
        "valid": len(errors) == 0,
        "errors": errors
    }


def should_train_model(spec: Dict[str, Any]) -> bool:
    """Determine if model should be trained."""
    training_config = spec.get("training", {})
    return training_config.get("autoRetrain", True)


def should_retrain_model(spec: Dict[str, Any], name: str, namespace: str) -> bool:
    """Determine if model should be retrained based on schedule or metrics."""
    training_config = spec.get("training", {})
    
    if not training_config.get("autoRetrain", False):
        return False
    
    # Check schedule (simplified - in practice use proper cron evaluation)
    schedule = training_config.get("schedule")
    if schedule:
        # For demo, retrain daily if schedule is set
        return True  # Simplified logic
    
    return False


async def update_status(name: str, namespace: str, status_update: Dict[str, Any]):
    """Update the status of a VehiclePredictionModel resource."""
    try:
        # Get current resource
        current = custom_api.get_namespaced_custom_object(
            group=GROUP,
            version=VERSION,
            namespace=namespace,
            plural=PLURAL,
            name=name
        )
        
        # Update status
        if "status" not in current:
            current["status"] = {}
        current["status"].update(status_update)
        
        # Patch the resource
        custom_api.patch_namespaced_custom_object_status(
            group=GROUP,
            version=VERSION,
            namespace=namespace,
            plural=PLURAL,
            name=name,
            body=current
        )
        
    except ApiException as e:
        logger.error(f"Failed to update status for {name}: {e}")


async def create_model_config(name: str, namespace: str, spec: Dict[str, Any]):
    """Create ConfigMap with model configuration."""
    config_name = f"{name}-config"
    
    config_map = {
        "apiVersion": "v1",
        "kind": "ConfigMap",
        "metadata": {
            "name": config_name,
            "namespace": namespace,
            "labels": {
                "app": "vehicle-prediction",
                "model": name
            }
        },
        "data": {
            "model-config.yaml": yaml.dump(spec),
            "model-name": spec["modelName"],
            "model-type": spec["modelType"],
            "model-version": spec["version"]
        }
    }
    
    try:
        core_api.create_namespaced_config_map(namespace, config_map)
        logger.info(f"Created ConfigMap {config_name} for model {name}")
    except ApiException as e:
        if e.status == 409:  # Already exists
            core_api.patch_namespaced_config_map(config_name, namespace, config_map)
            logger.info(f"Updated ConfigMap {config_name} for model {name}")
        else:
            raise


async def create_training_job(name: str, namespace: str, spec: Dict[str, Any]):
    """Create a Kubernetes Job for model training."""
    job_name = f"{name}-training"
    
    job_spec = {
        "apiVersion": "batch/v1",
        "kind": "Job",
        "metadata": {
            "name": job_name,
            "namespace": namespace,
            "labels": {
                "app": "vehicle-prediction",
                "model": name,
                "component": "training"
            }
        },
        "spec": {
            "template": {
                "spec": {
                    "containers": [{
                        "name": "model-trainer",
                        "image": "vehicle-prediction/trainer:latest",
                        "env": [
                            {"name": "MODEL_NAME", "value": spec["modelName"]},
                            {"name": "MODEL_TYPE", "value": spec["modelType"]},
                            {"name": "S3_BUCKET", "value": spec.get("training", {}).get("dataSource", {}).get("s3Bucket", "")},
                            {"name": "S3_KEY", "value": spec.get("training", {}).get("dataSource", {}).get("s3Key", "")}
                        ],
                        "resources": {
                            "requests": {"cpu": "500m", "memory": "1Gi"},
                            "limits": {"cpu": "2", "memory": "4Gi"}
                        }
                    }],
                    "restartPolicy": "Never"
                }
            },
            "backoffLimit": 3
        }
    }
    
    # Create job using the batch API
    batch_api = kubernetes.client.BatchV1Api(api_client)
    try:
        batch_api.create_namespaced_job(namespace, job_spec)
        logger.info(f"Created training job {job_name} for model {name}")
    except ApiException as e:
        logger.error(f"Failed to create training job: {e}")
        raise


async def deploy_model(name: str, namespace: str, spec: Dict[str, Any]):
    """Deploy the trained model as a Kubernetes Deployment."""
    deployment_name = f"{name}-deployment"
    deployment_config = spec.get("deployment", {})
    
    deployment_spec = {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {
            "name": deployment_name,
            "namespace": namespace,
            "labels": {
                "app": "vehicle-prediction",
                "model": name,
                "component": "prediction"
            }
        },
        "spec": {
            "replicas": deployment_config.get("replicas", 2),
            "selector": {
                "matchLabels": {
                    "app": "vehicle-prediction",
                    "model": name,
                    "component": "prediction"
                }
            },
            "template": {
                "metadata": {
                    "labels": {
                        "app": "vehicle-prediction",
                        "model": name,
                        "component": "prediction"
                    }
                },
                "spec": {
                    "containers": [{
                        "name": "model-server",
                        "image": "vehicle-prediction/api:latest",
                        "ports": [{"containerPort": 8000}],
                        "env": [
                            {"name": "MODEL_NAME", "value": spec["modelName"]},
                            {"name": "MODEL_VERSION", "value": spec["version"]}
                        ],
                        "resources": deployment_config.get("resources", {
                            "requests": {"cpu": "100m", "memory": "256Mi"},
                            "limits": {"cpu": "500m", "memory": "512Mi"}
                        }),
                        "livenessProbe": {
                            "httpGet": {"path": "/health", "port": 8000},
                            "initialDelaySeconds": 30,
                            "periodSeconds": 10
                        },
                        "readinessProbe": {
                            "httpGet": {"path": "/health", "port": 8000},
                            "initialDelaySeconds": 5,
                            "periodSeconds": 5
                        }
                    }]
                }
            }
        }
    }
    
    try:
        apps_api.create_namespaced_deployment(namespace, deployment_spec)
        logger.info(f"Created deployment {deployment_name} for model {name}")
        
        # Create service
        await create_model_service(name, namespace)
        
        # Update status to Ready
        await update_status(name, namespace, {
            "phase": "Ready",
            "deployedReplicas": deployment_config.get("replicas", 2),
            "conditions": [{
                "type": "Ready",
                "status": "True",
                "lastTransitionTime": datetime.now().isoformat(),
                "reason": "DeploymentReady",
                "message": "Model deployed successfully"
            }]
        })
        
    except ApiException as e:
        logger.error(f"Failed to create deployment: {e}")
        raise


async def create_model_service(name: str, namespace: str):
    """Create a Service for the model deployment."""
    service_name = f"{name}-service"
    
    service_spec = {
        "apiVersion": "v1",
        "kind": "Service",
        "metadata": {
            "name": service_name,
            "namespace": namespace,
            "labels": {
                "app": "vehicle-prediction",
                "model": name
            }
        },
        "spec": {
            "selector": {
                "app": "vehicle-prediction",
                "model": name,
                "component": "prediction"
            },
            "ports": [{
                "port": 80,
                "targetPort": 8000,
                "protocol": "TCP"
            }],
            "type": "ClusterIP"
        }
    }
    
    try:
        core_api.create_namespaced_service(namespace, service_spec)
        logger.info(f"Created service {service_name} for model {name}")
    except ApiException as e:
        if e.status != 409:  # Ignore if already exists
            logger.error(f"Failed to create service: {e}")
            raise


async def update_model_deployment(name: str, namespace: str, spec: Dict[str, Any]):
    """Update an existing model deployment."""
    deployment_name = f"{name}-deployment"
    deployment_config = spec.get("deployment", {})
    
    try:
        # Get current deployment
        current_deployment = apps_api.read_namespaced_deployment(deployment_name, namespace)
        
        # Update replica count
        current_deployment.spec.replicas = deployment_config.get("replicas", 2)
        
        # Update resource limits
        resources = deployment_config.get("resources", {})
        if resources:
            current_deployment.spec.template.spec.containers[0].resources = resources
        
        # Apply the update
        apps_api.patch_namespaced_deployment(deployment_name, namespace, current_deployment)
        logger.info(f"Updated deployment {deployment_name}")
        
    except ApiException as e:
        logger.error(f"Failed to update deployment: {e}")
        raise


async def check_deployment_health(name: str, namespace: str):
    """Check the health of a model deployment."""
    deployment_name = f"{name}-deployment"
    
    try:
        deployment = apps_api.read_namespaced_deployment(deployment_name, namespace)
        
        # Check if deployment is ready
        ready_replicas = deployment.status.ready_replicas or 0
        desired_replicas = deployment.spec.replicas or 0
        
        if ready_replicas < desired_replicas:
            logger.warning(f"Deployment {deployment_name} not fully ready: {ready_replicas}/{desired_replicas}")
            await update_status(name, namespace, {
                "conditions": [{
                    "type": "DeploymentHealth",
                    "status": "False",
                    "lastTransitionTime": datetime.now().isoformat(),
                    "reason": "NotFullyReady",
                    "message": f"Only {ready_replicas}/{desired_replicas} replicas ready"
                }]
            })
        else:
            await update_status(name, namespace, {
                "deployedReplicas": ready_replicas
            })
        
    except ApiException as e:
        if e.status != 404:  # Ignore if deployment doesn't exist yet
            logger.error(f"Failed to check deployment health: {e}")


async def update_model_metrics(name: str, namespace: str):
    """Update model performance metrics."""
    # In a real implementation, this would query the model's metrics endpoint
    # and update the status with accuracy, latency, etc.
    try:
        await update_status(name, namespace, {
            "accuracy": 0.85,  # Mock accuracy
            "lastTrained": datetime.now().isoformat()
        })
    except Exception as e:
        logger.error(f"Failed to update metrics for {name}: {e}")


async def retrain_model(name: str, namespace: str, spec: Dict[str, Any]):
    """Trigger model retraining."""
    logger.info(f"Starting retraining for model {name}")
    
    await update_status(name, namespace, {
        "phase": "Training",
        "conditions": [{
            "type": "Training",
            "status": "True",
            "lastTransitionTime": datetime.now().isoformat(),
            "reason": "RetrainingStarted", 
            "message": "Model retraining initiated"
        }]
    })
    
    # Create new training job
    await create_training_job(name, namespace, spec)


async def cleanup_model_resources(name: str, namespace: str):
    """Clean up all resources associated with a model."""
    resources_to_delete = [
        (f"{name}-deployment", apps_api.delete_namespaced_deployment),
        (f"{name}-service", core_api.delete_namespaced_service),
        (f"{name}-config", core_api.delete_namespaced_config_map)
    ]
    
    for resource_name, delete_func in resources_to_delete:
        try:
            delete_func(resource_name, namespace)
            logger.info(f"Deleted {resource_name}")
        except ApiException as e:
            if e.status != 404:  # Ignore if already deleted
                logger.warning(f"Failed to delete {resource_name}: {e}")


if __name__ == "__main__":
    # Run the operator
    kopf.run()
