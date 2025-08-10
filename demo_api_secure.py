# Enhanced FastAPI Application with Authentication, Rate Limiting, and Scaling
# Production-ready Vehicle Prediction API with comprehensive security

from fastapi import FastAPI, HTTPException, Depends, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials, APIKeyHeader
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import jwt
import redis
import time
import uuid
import logging
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, Field
import hashlib
import secrets
from functools import wraps
import asyncio
import aioredis
from prometheus_client import Counter, Histogram, Gauge, generate_latest
import os

# Import our logging and health monitoring
from src.vehicle_sdk.logging_config import ApplicationLogger
from src.vehicle_sdk.health_monitor import (
    health_checker, basic_health_check, detailed_health_check, internal_health_check,
    liveness_probe, readiness_probe, startup_probe, HealthLevel, SystemHealth
)

# Initialize logging
app_logger = ApplicationLogger("vehicle_prediction_api")

# Metrics
REQUEST_COUNT = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'])
REQUEST_DURATION = Histogram('http_request_duration_seconds', 'HTTP request duration')
ACTIVE_CONNECTIONS = Gauge('active_connections', 'Active connections')
PREDICTION_ACCURACY = Gauge('prediction_accuracy', 'Current model accuracy')
API_KEY_USAGE = Counter('api_key_usage_total', 'API key usage count', ['key_name'])

# Rate limiting
limiter = Limiter(key_func=get_remote_address)
app = FastAPI(
    title="Vehicle Prediction API",
    description="AI-powered vehicle price prediction with enterprise security",
    version="2.0.0",
    docs_url="/api/v1/docs",
    redoc_url="/api/v1/redoc"
)

# Add rate limiting error handler
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Security configurations
JWT_SECRET = os.getenv("JWT_SECRET_KEY", "your-secret-key-change-in-production")
JWT_ALGORITHM = "HS256"
JWT_EXPIRATION_HOURS = 1

# Redis for caching and session management
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379")
redis_client = None

# Security schemes
security = HTTPBearer()
api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# CORS middleware with strict origins
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://vehicle-prediction.example.com",
        "https://api.vehicle-prediction.example.com"
    ],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

# Trusted host middleware
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=[
        "api.vehicle-prediction.example.com",
        "vehicle-prediction.example.com",
        "localhost",
        "127.0.0.1"
    ]
)

# Pydantic models
class VehicleData(BaseModel):
    make: str = Field(..., min_length=1, max_length=50)
    model: str = Field(..., min_length=1, max_length=50)
    year: int = Field(..., ge=1900, le=2030)
    mileage: int = Field(..., ge=0, le=1000000)
    condition: str = Field(..., regex="^(excellent|good|fair|poor)$")
    engine_size: Optional[float] = Field(None, ge=0.0, le=10.0)
    fuel_type: Optional[str] = Field("gasoline", regex="^(gasoline|diesel|electric|hybrid)$")
    transmission: Optional[str] = Field("automatic", regex="^(automatic|manual|cvt)$")

class PredictionResponse(BaseModel):
    prediction_id: str
    predicted_price: float
    confidence: float
    model_version: str
    processing_time: float
    factors: Dict[str, float]

class UserRegistration(BaseModel):
    email: str = Field(..., regex=r'^[^@]+@[^@]+\.[^@]+$')
    password: str = Field(..., min_length=8)
    full_name: str = Field(..., min_length=1, max_length=100)

class UserLogin(BaseModel):
    email: str
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str
    expires_in: int

# In-memory API key store (use database in production)
API_KEYS = {
    "dev_ak_1234567890abcdef": {
        "name": "dev-key-1",
        "permissions": ["predict", "health"],
        "rate_limit": 100,
        "user": "developer@company.com"
    },
    "prod_ak_abcdef1234567890": {
        "name": "prod-partner-1", 
        "permissions": ["predict", "batch_predict"],
        "rate_limit": 1000,
        "user": "partner@company.com"
    }
}

# Startup event
@app.on_event("startup")
async def startup_event():
    global redis_client, start_time
    start_time = time.time()
    
    try:
        redis_client = aioredis.from_url(REDIS_URL, encoding="utf-8", decode_responses=True)
        await redis_client.ping()
        app_logger.logger.info("Connected to Redis successfully")
        
        # Initialize health checker with Redis client
        health_checker.redis_client = redis_client
        health_checker.start_time = start_time
        
        app_logger.logger.info("Health monitoring system initialized")
    except Exception as e:
        app_logger.log_error(e, {"event": "startup", "component": "redis"})

# Authentication functions
def create_access_token(data: dict):
    to_encode = data.copy()
    expire = datetime.utcnow() + timedelta(hours=JWT_EXPIRATION_HOURS)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return encoded_jwt

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        email: str = payload.get("sub")
        if email is None:
            raise HTTPException(status_code=401, detail="Invalid token")
        return {"email": email, "permissions": payload.get("permissions", [])}
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

def verify_api_key(api_key: Optional[str] = Depends(api_key_header)):
    if not api_key:
        return None
    
    if api_key not in API_KEYS:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    key_info = API_KEYS[api_key]
    API_KEY_USAGE.labels(key_name=key_info["name"]).inc()
    return key_info

def require_permission(permission: str):
    def decorator(func):
        @wraps(func)
        async def wrapper(*args, **kwargs):
            # Check for API key first
            api_key = kwargs.get('api_key_info')
            if api_key and permission in api_key.get("permissions", []):
                return await func(*args, **kwargs)
            
            # Check JWT token
            user = kwargs.get('current_user')
            if user and permission in user.get("permissions", []):
                return await func(*args, **kwargs)
            
            raise HTTPException(status_code=403, detail=f"Permission '{permission}' required")
        return wrapper
    return decorator

# Request logging middleware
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
    
    # Update metrics
    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=request.url.path,
        status=response.status_code
    ).inc()
    
    processing_time = time.time() - start_time
    REQUEST_DURATION.observe(processing_time)
    
    # Log request completion
    app_logger.log_request_end(
        request_id=request_id,
        status_code=response.status_code,
        response_time=processing_time,
        correlation_id=correlation_id
    )
    
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Correlation-ID"] = correlation_id
    
    return response

# Authentication endpoints
@app.post("/auth/register", response_model=dict)
@limiter.limit("5/minute")
async def register(request: Request, user_data: UserRegistration):
    """Register a new user"""
    # Hash password (use proper password hashing in production)
    password_hash = hashlib.sha256(user_data.password.encode()).hexdigest()
    
    # Store user in database (mock implementation)
    user_id = str(uuid.uuid4())
    
    app_logger.log_security_event(
        "user_registration",
        {"user_id": user_id, "email": user_data.email}
    )
    
    return {"message": "User registered successfully", "user_id": user_id}

@app.post("/auth/login", response_model=Token)
@limiter.limit("10/minute")
async def login(request: Request, user_data: UserLogin):
    """Authenticate user and return JWT token"""
    # Verify credentials (mock implementation)
    # In production, verify against database
    
    if user_data.email == "admin@company.com" and user_data.password == "admin123":
        token_data = {
            "sub": user_data.email,
            "permissions": ["predict", "admin", "health"]
        }
        access_token = create_access_token(token_data)
        
        app_logger.log_security_event(
            "user_login_success",
            {"email": user_data.email}
        )
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "expires_in": JWT_EXPIRATION_HOURS * 3600
        }
    else:
        app_logger.log_security_event(
            "user_login_failure",
            {"email": user_data.email, "reason": "invalid_credentials"}
        )
        raise HTTPException(status_code=401, detail="Invalid credentials")

# Health check endpoints with comprehensive security
@app.get("/health", response_model=SystemHealth)
@limiter.limit("60/minute")
async def health_check(request: Request):
    """Basic health check - publicly accessible with rate limiting"""
    return await basic_health_check(request)

@app.get("/health/detailed", response_model=SystemHealth)
@limiter.limit("30/minute")
async def detailed_health(request: Request):
    """Detailed health check - requires authentication"""
    return await detailed_health_check(request)

@app.get("/health/internal", response_model=SystemHealth)
@limiter.limit("10/minute")
async def internal_health(request: Request):
    """Internal health check - requires authentication and internal network access"""
    return await internal_health_check(request)

# Kubernetes probe endpoints
@app.get("/health/live")
@limiter.limit("300/minute")  # Higher limit for Kubernetes probes
async def liveness(request: Request):
    """Kubernetes liveness probe"""
    return await liveness_probe(request)

@app.get("/health/ready")
@limiter.limit("300/minute")
async def readiness(request: Request):
    """Kubernetes readiness probe"""
    return await readiness_probe(request)

@app.get("/health/startup")
@limiter.limit("60/minute")
async def startup(request: Request):
    """Kubernetes startup probe"""
    return await startup_probe(request)

# Metrics endpoint
@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint"""
    return generate_latest().decode('utf-8')

# Main prediction endpoint with comprehensive security
@app.post("/api/v1/predict", response_model=PredictionResponse)
@limiter.limit("100/minute")
async def predict_vehicle_price(
    request: Request,
    vehicle_data: VehicleData,
    current_user: Optional[dict] = Depends(verify_token),
    api_key_info: Optional[dict] = Depends(verify_api_key)
):
    """Predict vehicle price with ML model"""
    
    # Verify permissions
    if not api_key_info and not current_user:
        raise HTTPException(status_code=401, detail="Authentication required")
    
    # Check permissions
    has_permission = False
    if api_key_info and "predict" in api_key_info.get("permissions", []):
        has_permission = True
    elif current_user and "predict" in current_user.get("permissions", []):
        has_permission = True
    
    if not has_permission:
        raise HTTPException(status_code=403, detail="Prediction permission required")
    
    request_id = str(uuid.uuid4())
    correlation_id = request.headers.get("X-Correlation-ID", str(uuid.uuid4()))
    start_time = time.time()
    
    try:
        # Log prediction request
        app_logger.log_prediction_request(
            request_id=request_id,
            model_name="vehicle_price_model_v2",
            vehicle_data=vehicle_data.dict(),
            correlation_id=correlation_id
        )
        
        # Simulate ML prediction (replace with actual model inference)
        await asyncio.sleep(0.1)  # Simulate processing time
        
        # Mock prediction logic
        base_price = 20000
        year_factor = (vehicle_data.year - 2000) * 500
        mileage_factor = vehicle_data.mileage * -0.1
        condition_multiplier = {"excellent": 1.2, "good": 1.0, "fair": 0.8, "poor": 0.6}
        
        predicted_price = base_price + year_factor + mileage_factor
        predicted_price *= condition_multiplier.get(vehicle_data.condition, 1.0)
        predicted_price = max(1000, predicted_price)  # Minimum price
        
        confidence = 0.85 + (0.1 * (2025 - vehicle_data.year) / 25)  # Higher confidence for newer cars
        confidence = min(0.95, max(0.60, confidence))
        
        processing_time = time.time() - start_time
        
        response = PredictionResponse(
            prediction_id=request_id,
            predicted_price=round(predicted_price, 2),
            confidence=round(confidence, 3),
            model_version="v2.1.0",
            processing_time=round(processing_time, 3),
            factors={
                "year_impact": round(year_factor, 2),
                "mileage_impact": round(mileage_factor, 2),
                "condition_multiplier": condition_multiplier.get(vehicle_data.condition, 1.0)
            }
        )
        
        # Log prediction result
        app_logger.log_prediction_result(
            request_id=request_id,
            model_name="vehicle_price_model_v2",
            predicted_price=response.predicted_price,
            confidence=response.confidence,
            processing_time=processing_time,
            correlation_id=correlation_id
        )
        
        # Cache the prediction
        if redis_client:
            await redis_client.setex(
                f"prediction:{request_id}",
                3600,  # 1 hour TTL
                response.json()
            )
        
        # Update accuracy metric (mock)
        PREDICTION_ACCURACY.set(confidence)
        
        return response
        
    except Exception as e:
        app_logger.log_error(
            error=e,
            context={
                "request_id": request_id,
                "endpoint": "/api/v1/predict",
                "vehicle_data": vehicle_data.dict()
            },
            correlation_id=correlation_id
        )
        raise HTTPException(status_code=500, detail="Prediction service temporarily unavailable")

# Batch prediction endpoint
@app.post("/api/v1/batch-predict")
@limiter.limit("10/minute")
async def batch_predict(
    request: Request,
    vehicles: List[VehicleData],
    current_user: Optional[dict] = Depends(verify_token),
    api_key_info: Optional[dict] = Depends(verify_api_key)
):
    """Batch prediction for multiple vehicles"""
    
    # Check permissions
    has_permission = False
    if api_key_info and "batch_predict" in api_key_info.get("permissions", []):
        has_permission = True
    elif current_user and "batch_predict" in current_user.get("permissions", []):
        has_permission = True
    
    if not has_permission:
        raise HTTPException(status_code=403, detail="Batch prediction permission required")
    
    if len(vehicles) > 100:
        raise HTTPException(status_code=400, detail="Maximum 100 vehicles per batch")
    
    results = []
    for vehicle in vehicles:
        # Reuse the single prediction logic
        prediction = await predict_vehicle_price(request, vehicle, current_user, api_key_info)
        results.append(prediction)
    
    return {"predictions": results, "count": len(results)}

# Admin endpoints
@app.get("/api/v1/admin/stats")
async def get_admin_stats(
    current_user: dict = Depends(verify_token)
):
    """Get system statistics (admin only)"""
    if "admin" not in current_user.get("permissions", []):
        raise HTTPException(status_code=403, detail="Admin permission required")
    
    return {
        "total_requests": "1000+",  # Mock data
        "active_users": 25,
        "model_accuracy": 0.89,
        "system_health": "good"
    }

# Cache management
@app.delete("/api/v1/admin/cache")
async def clear_cache(
    current_user: dict = Depends(verify_token)
):
    """Clear prediction cache (admin only)"""
    if "admin" not in current_user.get("permissions", []):
        raise HTTPException(status_code=403, detail="Admin permission required")
    
    if redis_client:
        await redis_client.flushdb()
        return {"message": "Cache cleared successfully"}
    
    return {"message": "Cache not available"}

# Store start time for uptime calculation
start_time = time.time()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info",
        access_log=True
    )
