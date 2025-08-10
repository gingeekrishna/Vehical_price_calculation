# Vehicle Price Prediction Platform

A comprehensive enterprise-grade vehicle price prediction platform demonstrating modern cloud-native architecture, Kubernetes operations, and advanced DevOps practices.

## 🚗 Project Overview

This project showcases a complete, scalable vehicle price prediction system built to demonstrate expertise in:
- **Python SDK Development** with comprehensive ML-enabled prediction algorithms
- **Kubernetes Operators** and Custom Resource Definitions (CRDs)
- **AWS Cloud Services** integration (EKS, RDS, ElastiCache, S3, IAM)
- **CI/CD Pipeline** with GitHub Actions and security scanning
- **DevOps Best Practices** including Infrastructure as Code and monitoring
- **Enterprise Architecture** with microservices and event-driven patterns

## 🏗️ Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │    │   API Gateway   │    │   ML Service    │
│   (React)       │◄──►│   (FastAPI)     │◄──►│   (Python)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
                                │                       │
                                ▼                       ▼
                       ┌─────────────────┐    ┌─────────────────┐
                       │   PostgreSQL    │    │   Redis Cache   │
                       │   (AWS RDS)     │    │   (ElastiCache) │
                       └─────────────────┘    └─────────────────┘
```

## 🛠️ Technology Stack

- **Backend**: Python, FastAPI, SQLAlchemy
- **ML Framework**: Scikit-learn, Pandas, NumPy
- **Database**: PostgreSQL (AWS RDS)
- **Cache**: Redis (AWS ElastiCache)
- **Container**: Docker, Kubernetes
- **Cloud**: AWS (EKS, RDS, ElastiCache, S3)
- **CI/CD**: GitHub Actions
- **Infrastructure**: Terraform, Helm
- **Monitoring**: Prometheus, Grafana

## 🧩 Core Components

### 1. FastAPI Application (`src/api/main.py`)
**Purpose**: High-performance REST API for vehicle price predictions
- **Framework**: FastAPI with automatic OpenAPI documentation
- **Features**: 
  - JWT authentication and authorization
  - Input validation with Pydantic models
  - Async request handling for scalability
  - Health checks and monitoring endpoints
  - Rate limiting and request throttling
- **Endpoints**:
  - `POST /predict` - Single vehicle price prediction
  - `POST /predict/batch` - Batch processing for multiple vehicles
  - `GET /health` - Health check with system status
  - `GET /models` - Available prediction models metadata
  - `GET /reference/*` - Reference data (makes, models, fuel types)

### 2. Demo API (`demo_api.py`)
**Purpose**: Ultra-fast standalone API for quick testing and development
- **Performance**: 3-second startup vs 5+ minutes for full Docker setup
- **Features**:
  - Realistic price prediction algorithm with confidence scoring
  - No external dependencies (PostgreSQL, Redis)
  - Full API compatibility with production version
  - Simulated ML models with realistic data patterns
- **Use Cases**: Development, testing, demos, rapid prototyping

### 3. Python SDK (`src/vehicle_sdk/`)
**Purpose**: Core library for vehicle price prediction logic
- **Architecture**: Modular, extensible design with clean interfaces
- **Components**:
  - `predictor.py` - Main prediction engine with multiple algorithms
  - `models.py` - Pydantic models for data validation
  - `utils.py` - Helper functions and data processing utilities
  - `exceptions.py` - Custom exception handling
- **Features**:
  - Multiple prediction algorithms (linear regression, random forest, XGBoost)
  - Confidence scoring and prediction intervals
  - Feature engineering and data preprocessing
  - Model versioning and metadata management
  - Caching for improved performance

### 4. Kubernetes Operator (`src/operators/model_operator.py`)
**Purpose**: Custom Kubernetes controller for ML model lifecycle management
- **Framework**: Kopf (Kubernetes Operator Pythonic Framework)
- **Capabilities**:
  - Automated model deployment and scaling
  - Rolling updates with zero downtime
  - Health monitoring and self-healing
  - Resource optimization based on load
  - Integration with AWS S3 for model storage
- **Custom Resources**: `VehiclePredictionModel` CRD for declarative model management

### 5. ML Training Service (`src/ml_models/trainer.py`)
**Purpose**: Automated model training and evaluation pipeline
- **Features**:
  - Automated data preprocessing and feature engineering
  - Multiple algorithm training and hyperparameter tuning
  - Model evaluation with cross-validation
  - Model registry integration
  - Automated retraining based on data drift detection
- **Algorithms Supported**:
  - Linear Regression (baseline)
  - Random Forest (ensemble)
  - XGBoost (gradient boosting)
  - Neural Networks (deep learning)

### 6. Infrastructure Components

#### AWS Infrastructure (`infrastructure/terraform/`)
**Purpose**: Cloud infrastructure provisioning with Infrastructure as Code
- **Components**:
  - **EKS Cluster**: Managed Kubernetes with auto-scaling node groups
  - **RDS PostgreSQL**: Application database with automated backups
  - **ElastiCache Redis**: Caching layer for improved performance
  - **S3 Buckets**: Model storage and data lake
  - **IAM Roles**: Service-to-service authentication with IRSA
  - **VPC**: Network isolation with security groups and subnets
  - **CloudWatch**: Logging and monitoring integration

#### Kubernetes Manifests (`k8s/`)
**Purpose**: Container orchestration and service deployment
- **CRDs** (`k8s/crds/`): Custom Resource Definitions for ML models
- **Operators** (`k8s/operators/`): Custom controllers for automated operations
- **Manifests** (`k8s/manifests/`): Standard Kubernetes resources

#### Helm Charts (`infrastructure/helm/`)
**Purpose**: Templated Kubernetes deployments with configuration management
- **Features**:
  - Environment-specific configurations (dev, staging, prod)
  - Dependency management
  - Rolling updates and rollback capabilities
  - Secret management integration

### 7. Container Configurations

#### Production Containers (`docker/`)
**Purpose**: Multi-stage Docker builds for optimized production deployments
- **Dockerfile.api**: FastAPI application container
- **Dockerfile.ml-service**: ML training service container
- **Dockerfile.operator**: Kubernetes operator container
- **Features**:
  - Multi-stage builds for minimal image size
  - Security scanning integration
  - Health checks and graceful shutdown
  - Resource optimization

#### Docker Compose Setups
**Purpose**: Local development and testing environments
- **docker-compose.yml**: Full production-like environment (8+ services)
- **docker-compose-fast.yml**: Simplified setup (3 services: API, PostgreSQL, Redis)
- **Features**:
  - Service discovery and networking
  - Volume mounts for development
  - Environment variable management
  - Health checks and dependency ordering

### 8. CI/CD Pipeline (`.github/workflows/`)
**Purpose**: Automated testing, security scanning, and deployment
- **Stages**:
  1. **Code Quality**: Linting, formatting, type checking
  2. **Testing**: Unit, integration, and performance tests
  3. **Security**: Vulnerability scanning with Trivy and Bandit
  4. **Build**: Container image building and registry push
  5. **Deploy**: Automated deployment to staging/production
- **Security Features**:
  - Dependency vulnerability scanning
  - Container image security analysis
  - Secret scanning and leak detection
  - SAST (Static Application Security Testing)

### 9. Testing Framework (`tests/`)
**Purpose**: Comprehensive testing strategy for reliability and performance
- **Unit Tests** (`tests/unit/`): Component-level testing
- **Integration Tests** (`tests/integration/`): End-to-end API testing
- **Performance Tests** (`tests/performance/`): Load testing with Locust
- **Coverage**: >90% code coverage with automated reporting

### 10. Monitoring & Observability

#### Application Monitoring
- **Metrics**: Custom Prometheus metrics for business and technical KPIs
- **Logging**: Structured JSON logging with correlation IDs
- **Tracing**: Distributed tracing for request flow analysis
- **Alerting**: Automated alerts for system health and performance

#### Infrastructure Monitoring
- **Resource Monitoring**: CPU, memory, disk, and network metrics
- **Container Metrics**: Pod resource usage and health status
- **Cluster Monitoring**: Kubernetes cluster health and capacity planning

## 📁 Detailed Project Structure

```
vehicle-price-prediction/
├── 📦 src/                           # Source code
│   ├── 🐍 vehicle_sdk/              # Core Python SDK
│   │   ├── __init__.py              # Package initialization
│   │   ├── predictor.py             # Main prediction engine
│   │   ├── models.py                # Pydantic data models
│   │   ├── utils.py                 # Utility functions
│   │   └── exceptions.py            # Custom exceptions
│   ├── 🚀 api/                      # FastAPI REST API
│   │   └── main.py                  # API application entry point
│   ├── 🧠 ml_models/                # Machine learning components
│   │   └── trainer.py               # Model training pipeline
│   └── ☸️ operators/                # Kubernetes operators
│       └── model_operator.py        # ML model lifecycle operator
├── ☁️ infrastructure/               # Infrastructure as Code
│   ├── 🏗️ terraform/               # AWS infrastructure
│   │   ├── main.tf                  # Main Terraform configuration
│   │   ├── variables.tf             # Input variables
│   │   └── outputs.tf               # Output values
│   └── 📊 helm/                     # Helm charts
│       └── vehicle-prediction/      # Main application chart
│           ├── Chart.yaml           # Chart metadata
│           ├── values.yaml          # Default values
│           └── templates/           # Kubernetes templates
│               └── deployment.yaml  # Deployment configuration
├── ☸️ k8s/                          # Kubernetes configurations
│   ├── 📋 crds/                     # Custom Resource Definitions
│   │   └── vehiclepredictionmodel.yaml  # VehiclePredictionModel CRD
│   ├── 🤖 operators/               # Operator deployments
│   └── 📄 manifests/               # Standard K8s resources
├── 🐳 docker/                       # Container configurations
│   ├── Dockerfile.api              # FastAPI container
│   ├── Dockerfile.ml-service       # ML service container
│   └── Dockerfile.operator         # Operator container
├── 🔄 .github/workflows/           # CI/CD pipelines
│   └── ci-cd.yml                   # Main workflow
├── 🧪 tests/                       # Test suites
│   ├── unit/                       # Unit tests
│   │   └── test_vehicle_sdk.py     # SDK unit tests
│   ├── integration/                # Integration tests
│   │   └── test_api.py             # API integration tests
│   └── performance/                # Performance tests
│       └── locustfile.py           # Load testing configuration
├── 📋 Requirements Files            # Dependency management
│   ├── requirements.txt            # Main dependencies
│   ├── requirements-api.txt        # API-specific dependencies
│   ├── requirements-ml.txt         # ML-specific dependencies
│   ├── requirements-operator.txt   # Operator dependencies
│   └── requirements-dev.txt        # Development dependencies
├── 🐳 Docker Compose Files         # Local development
│   ├── docker-compose.yml          # Full environment (8+ services)
│   └── docker-compose-fast.yml     # Simplified (3 services)
├── ⚡ demo_api.py                  # Ultra-fast demo API
├── 📖 README.md                    # Project documentation
├── 🚫 .gitignore                   # Git ignore rules
└── 📋 PROJECT_OVERVIEW.md          # Technical overview
```

### 🔍 Component Details

| Component | Purpose | Technology | Features |
|-----------|---------|------------|----------|
| **Demo API** | Fast development/testing | FastAPI + Python | 3-sec startup, no dependencies |
| **Production API** | Scalable REST service | FastAPI + PostgreSQL + Redis | JWT auth, async, monitoring |
| **Python SDK** | Core prediction logic | Python + scikit-learn | Multiple algorithms, caching |
| **K8s Operator** | ML model management | Kopf + Kubernetes API | Automated deployment, scaling |
| **Terraform** | Infrastructure provisioning | AWS + Terraform | EKS, RDS, S3, networking |
| **Helm Charts** | Application deployment | Kubernetes + Helm | Multi-env, templating |
| **CI/CD Pipeline** | Automation | GitHub Actions | Testing, security, deployment |
| **Monitoring** | Observability | Prometheus + Grafana | Metrics, alerts, dashboards |

## 🚀 Quick Start

### Option 1: Fast Demo API (Recommended for Testing)

Start the ultra-fast demo API instantly (3-second startup):

```bash
# Install minimal dependencies
pip install fastapi uvicorn

# Run the demo API
python demo_api.py
```

The API will be available at:
- **API Base**: http://localhost:8000
- **Interactive Docs**: http://localhost:8000/docs
- **Health Check**: http://localhost:8000/health
- **Redoc Documentation**: http://localhost:8000/redoc

### Option 2: Docker Development (Simplified)

```bash
# Start with fast Docker setup (3 services only)
docker-compose -f docker-compose-fast.yml up -d

# Check status
docker-compose -f docker-compose-fast.yml ps
```

### Option 3: Full Production Environment

```bash
# Clone repository
git clone <repository-url>
cd vehicle-price-prediction

# Deploy infrastructure
cd infrastructure/terraform
terraform init
terraform plan
terraform apply

# Deploy application
kubectl apply -f k8s/crds/
kubectl apply -f k8s/operators/
helm install vehicle-prediction infrastructure/helm/vehicle-prediction/
```

### Prerequisites
- Python 3.9+ (recommend 3.11.9)
- Docker & Docker Compose
- Kubernetes cluster (for full deployment)
- AWS CLI configured (for cloud deployment)
- kubectl and helm installed

## 🔧 Features Demonstrated

### 1. Python SDK Development
- Modular vehicle price prediction SDK
- Clean API design with proper error handling
- Unit tests and documentation

### 2. Kubernetes Operators & CRDs
- Custom VehiclePredictionModel resource
- Operator for managing ML model deployments
- Automated scaling and updates

### 3. AWS Cloud Integration
- EKS for Kubernetes orchestration
- RDS for database management
- ElastiCache for caching
- S3 for model storage
- CloudWatch for monitoring

### 4. DevOps & CI/CD
- Automated testing and linting
- Container image building and scanning
- Automated deployments to multiple environments
- Infrastructure as Code with Terraform

### 5. Software Engineering Best Practices
- Clean code architecture
- SOLID principles
- Comprehensive testing
- API documentation
- Security best practices

## 📊 API Usage Examples

### Health Check
```bash
curl http://localhost:8000/health
# Response: {"status": "healthy", "timestamp": "2024-01-XX..."}
```

### Vehicle Price Prediction
```bash
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: application/json" \
  -d '{
    "make": "Toyota",
    "model": "Camry",
    "year": 2020,
    "mileage": 25000,
    "fuel_type": "gasoline",
    "transmission": "automatic",
    "engine_size": 2.4,
    "condition": "good",
    "location": "California"
  }'

# Response: 
# {
#   "predicted_price": 24500.0,
#   "confidence_score": 0.85,
#   "model_version": "v1.2.3",
#   "factors": {
#     "depreciation": -0.25,
#     "mileage_impact": -0.15,
#     "location_premium": 0.10
#   }
# }
```

### Batch Processing
```bash
curl -X POST "http://localhost:8000/predict/batch" \
  -H "Content-Type: application/json" \
  -d '{
    "vehicles": [
      {
        "make": "Toyota",
        "model": "Camry",
        "year": 2020,
        "mileage": 25000,
        "fuel_type": "gasoline",
        "transmission": "automatic",
        "engine_size": 2.4,
        "condition": "good",
        "location": "California"
      },
      {
        "make": "Honda",
        "model": "Civic",
        "year": 2019,
        "mileage": 30000,
        "fuel_type": "gasoline",
        "transmission": "manual",
        "engine_size": 2.0,
        "condition": "excellent",
        "location": "Texas"
      }
    ]
  }'
```

### Available Models
```bash
curl http://localhost:8000/models
# Lists all available prediction models with metadata
```

### Reference Data
```bash
curl http://localhost:8000/reference/makes
curl http://localhost:8000/reference/models/Toyota
curl http://localhost:8000/reference/fuel-types
```

## 🔐 Security

- JWT authentication
- API rate limiting
- Container security scanning
- Network policies
- RBAC configuration

## 📈 Monitoring & Observability

- Application metrics with Prometheus
- Distributed tracing with Jaeger
- Centralized logging with ELK stack
- Custom Grafana dashboards

## 🧪 Testing

```bash
# Run unit tests
pytest tests/unit/

# Run integration tests
pytest tests/integration/

# Run load tests
locust -f tests/load/locustfile.py
```

## 📚 Documentation

- [API Documentation](docs/api.md)
- [SDK Usage Guide](docs/sdk.md)
- [Operator Guide](docs/operators.md)
- [Deployment Guide](docs/deployment.md)

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

MIT License - see LICENSE file for details.
