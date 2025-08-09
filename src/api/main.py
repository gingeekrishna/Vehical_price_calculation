"""
FastAPI application for vehicle price prediction.
Demonstrates REST API development with proper error handling and documentation.
"""

from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import logging
import os
from datetime import datetime
import asyncio

from ..vehicle_sdk import VehiclePricePredictor, VehicleData, PredictionResult
from ..vehicle_sdk.models import FuelType, Transmission, VehicleCondition
from ..vehicle_sdk.exceptions import VehicleSDKException

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Vehicle Price Prediction API",
    description="A comprehensive API for vehicle price prediction using machine learning",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer()

# Initialize predictor
predictor = VehiclePricePredictor(
    aws_region=os.getenv("AWS_REGION", "us-east-1"),
    s3_bucket=os.getenv("MODEL_BUCKET", "vehicle-models"),
    cache_enabled=True
)


# Pydantic models for API
class VehicleDataRequest(BaseModel):
    """Request model for vehicle data."""
    make: str = Field(..., description="Vehicle manufacturer", example="Toyota")
    model: str = Field(..., description="Vehicle model", example="Camry")
    year: int = Field(..., ge=1900, le=2025, description="Manufacturing year", example=2020)
    mileage: float = Field(..., ge=0, description="Total miles driven", example=25000.0)
    fuel_type: str = Field(..., description="Type of fuel", example="gasoline")
    transmission: str = Field(..., description="Transmission type", example="automatic")
    engine_size: float = Field(..., gt=0, description="Engine displacement in liters", example=2.4)
    condition: str = Field(..., description="Vehicle condition", example="good")
    location: str = Field(..., description="Geographic location", example="California")
    previous_owners: int = Field(1, ge=0, description="Number of previous owners", example=1)
    accident_history: bool = Field(False, description="Whether vehicle has accident history")
    service_history: float = Field(1.0, ge=0, le=1, description="Service record completeness", example=0.8)
    features: List[str] = Field(default_factory=list, description="Additional features", example=["leather_seats", "sunroof"])

    def to_vehicle_data(self) -> VehicleData:
        """Convert to VehicleData object."""
        return VehicleData(
            make=self.make,
            model=self.model,
            year=self.year,
            mileage=self.mileage,
            fuel_type=FuelType(self.fuel_type),
            transmission=Transmission(self.transmission),
            engine_size=self.engine_size,
            condition=VehicleCondition(self.condition),
            location=self.location,
            previous_owners=self.previous_owners,
            accident_history=self.accident_history,
            service_history=self.service_history,
            features=self.features
        )


class PredictionResponse(BaseModel):
    """Response model for predictions."""
    predicted_price: float = Field(..., description="Predicted price in USD")
    confidence_score: float = Field(..., ge=0, le=1, description="Confidence level")
    price_range: Dict[str, float] = Field(..., description="Price range estimate")
    model_version: str = Field(..., description="ML model version used")
    factors: Dict[str, float] = Field(..., description="Prediction factors")
    market_comparison: Optional[Dict[str, Any]] = Field(None, description="Market comparison data")
    timestamp: str = Field(..., description="Prediction timestamp")


class BatchPredictionRequest(BaseModel):
    """Request model for batch predictions."""
    vehicles: List[VehicleDataRequest] = Field(..., description="List of vehicles to predict")
    model_name: str = Field("default_model", description="Model to use for predictions")


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(..., description="Service status")
    timestamp: str = Field(..., description="Check timestamp")
    version: str = Field(..., description="API version")
    dependencies: Dict[str, str] = Field(..., description="Dependency status")


class ErrorResponse(BaseModel):
    """Error response model."""
    error: str = Field(..., description="Error code")
    message: str = Field(..., description="Error message")
    details: Optional[Dict[str, Any]] = Field(None, description="Additional error details")


# Dependency for authentication
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    """
    Validate JWT token and return user information.
    In production, this would validate against a real auth service.
    """
    # For demo purposes, accept any token
    if not credentials.credentials:
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    return {"user_id": "demo_user", "permissions": ["predict", "batch_predict"]}


@app.get("/", tags=["General"])
async def root():
    """Root endpoint with basic API information."""
    return {
        "service": "Vehicle Price Prediction API",
        "version": "1.0.0",
        "status": "running",
        "docs_url": "/docs"
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Comprehensive health check endpoint."""
    try:
        # Check predictor health
        predictor_health = predictor.health_check()
        
        return HealthResponse(
            status="healthy" if predictor_health["status"] == "healthy" else "unhealthy",
            timestamp=datetime.now().isoformat(),
            version="1.0.0",
            dependencies={
                "predictor": predictor_health["status"],
                "s3": predictor_health.get("s3_connection", "unknown")
            }
        )
    except Exception as e:
        logger.error(f"Health check failed: {str(e)}")
        return HealthResponse(
            status="unhealthy",
            timestamp=datetime.now().isoformat(),
            version="1.0.0",
            dependencies={"error": str(e)}
        )


@app.post("/predict", response_model=PredictionResponse, tags=["Prediction"])
async def predict_price(
    vehicle: VehicleDataRequest,
    model_name: str = "default_model",
    include_market_data: bool = True,
    user=Depends(get_current_user)
):
    """
    Predict vehicle price for a single vehicle.
    
    - **vehicle**: Vehicle information for prediction
    - **model_name**: ML model to use (default: "default_model")
    - **include_market_data**: Whether to include market comparison data
    """
    try:
        # Convert request to VehicleData
        vehicle_data = vehicle.to_vehicle_data()
        
        # Make prediction
        result = predictor.predict(
            vehicle_data=vehicle_data,
            model_name=model_name,
            include_market_data=include_market_data
        )
        
        # Convert to response format
        return PredictionResponse(
            predicted_price=result.predicted_price,
            confidence_score=result.confidence_score,
            price_range={
                "min": result.price_range[0],
                "max": result.price_range[1]
            },
            model_version=result.model_version,
            factors=result.factors,
            market_comparison=result.market_comparison,
            timestamp=result.timestamp.isoformat()
        )
        
    except VehicleSDKException as e:
        logger.error(f"Prediction error: {str(e)}")
        raise HTTPException(status_code=400, detail=e.to_dict())
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail={"error": "INTERNAL_ERROR", "message": str(e)})


@app.post("/predict/batch", response_model=List[PredictionResponse], tags=["Prediction"])
async def batch_predict(
    request: BatchPredictionRequest,
    user=Depends(get_current_user)
):
    """
    Predict prices for multiple vehicles in batch.
    
    - **vehicles**: List of vehicles for prediction
    - **model_name**: ML model to use for all predictions
    """
    try:
        # Convert requests to VehicleData objects
        vehicle_data_list = [vehicle.to_vehicle_data() for vehicle in request.vehicles]
        
        # Make batch predictions
        results = predictor.batch_predict(
            vehicle_data_list=vehicle_data_list,
            model_name=request.model_name
        )
        
        # Convert to response format
        responses = []
        for result in results:
            responses.append(PredictionResponse(
                predicted_price=result.predicted_price,
                confidence_score=result.confidence_score,
                price_range={
                    "min": result.price_range[0],
                    "max": result.price_range[1]
                },
                model_version=result.model_version,
                factors=result.factors,
                market_comparison=result.market_comparison,
                timestamp=result.timestamp.isoformat()
            ))
        
        return responses
        
    except VehicleSDKException as e:
        logger.error(f"Batch prediction error: {str(e)}")
        raise HTTPException(status_code=400, detail=e.to_dict())
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail={"error": "INTERNAL_ERROR", "message": str(e)})


@app.get("/models", tags=["Models"])
async def list_models(user=Depends(get_current_user)):
    """
    Get list of available ML models.
    """
    try:
        models = predictor.get_available_models()
        return {"models": models}
    except Exception as e:
        logger.error(f"Failed to list models: {str(e)}")
        raise HTTPException(status_code=500, detail={"error": "MODEL_LIST_ERROR", "message": str(e)})


@app.post("/models/{model_id}/retrain", tags=["Models"])
async def retrain_model(
    model_id: str,
    background_tasks: BackgroundTasks,
    user=Depends(get_current_user)
):
    """
    Trigger model retraining in the background.
    
    - **model_id**: ID of the model to retrain
    """
    try:
        # Add retraining task to background
        background_tasks.add_task(_retrain_model_background, model_id)
        
        return {
            "message": f"Model {model_id} retraining started",
            "status": "in_progress",
            "timestamp": datetime.now().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to start retraining: {str(e)}")
        raise HTTPException(status_code=500, detail={"error": "RETRAIN_ERROR", "message": str(e)})


@app.delete("/cache", tags=["Cache"])
async def clear_cache(user=Depends(get_current_user)):
    """
    Clear model cache.
    """
    try:
        predictor.clear_cache()
        return {
            "message": "Cache cleared successfully",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to clear cache: {str(e)}")
        raise HTTPException(status_code=500, detail={"error": "CACHE_ERROR", "message": str(e)})


@app.get("/enums", tags=["Reference"])
async def get_enums():
    """
    Get available enum values for vehicle attributes.
    """
    return {
        "fuel_types": [ft.value for ft in FuelType],
        "transmissions": [t.value for t in Transmission],
        "conditions": [c.value for c in VehicleCondition]
    }


# Background task functions
async def _retrain_model_background(model_id: str):
    """Background task for model retraining."""
    try:
        logger.info(f"Starting retraining for model {model_id}")
        # Simulate model retraining
        await asyncio.sleep(10)  # Placeholder for actual retraining
        logger.info(f"Completed retraining for model {model_id}")
    except Exception as e:
        logger.error(f"Retraining failed for model {model_id}: {str(e)}")


# Error handlers
@app.exception_handler(VehicleSDKException)
async def vehicle_sdk_exception_handler(request, exc: VehicleSDKException):
    """Handle VehicleSDK exceptions."""
    return HTTPException(status_code=400, detail=exc.to_dict())


@app.exception_handler(ValueError)
async def value_error_handler(request, exc: ValueError):
    """Handle value errors."""
    return HTTPException(status_code=400, detail={"error": "VALIDATION_ERROR", "message": str(exc)})


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
