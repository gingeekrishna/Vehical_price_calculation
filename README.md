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

## 📁 Project Structure

```
vehicle-price-prediction/
├── src/
│   ├── vehicle_sdk/          # Python SDK
│   ├── api/                  # FastAPI application
│   ├── ml_models/            # Machine learning models
│   └── operators/            # Kubernetes operators
├── k8s/
│   ├── operators/            # Custom operators
│   ├── crds/                 # Custom Resource Definitions
│   └── manifests/            # Kubernetes manifests
├── infrastructure/
│   ├── terraform/            # AWS infrastructure
│   └── helm/                 # Helm charts
├── .github/workflows/        # CI/CD pipelines
├── docker/                   # Docker configurations
└── tests/                    # Test suites
```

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
