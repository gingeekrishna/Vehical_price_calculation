"""
Simple FastAPI application for vehicle price prediction - Demo Version
Ultra-fast startup without external dependencies
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import logging
import random
from datetime import datetime

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Vehicle Price Prediction API - Demo",
    description="A fast demo API for vehicle price prediction",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Demo data for quick responses
DEMO_MODELS = ["default_model", "premium_model", "budget_model"]
FUEL_TYPES = ["gasoline", "diesel", "electric", "hybrid"]
TRANSMISSIONS = ["automatic", "manual", "cvt"]
CONDITIONS = ["excellent", "good", "fair", "poor"]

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


class PredictionResponse(BaseModel):
    """Response model for predictions."""
    predicted_price: float = Field(..., description="Predicted price in USD")
    confidence_score: float = Field(..., ge=0, le=1, description="Confidence level")
    price_range: Dict[str, float] = Field(..., description="Price range estimate")
    model_version: str = Field(..., description="ML model version used")
    factors: Dict[str, float] = Field(..., description="Prediction factors")
    market_comparison: Optional[Dict[str, Any]] = Field(None, description="Market comparison data")
    timestamp: str = Field(..., description="Prediction timestamp")


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(..., description="Service status")
    timestamp: str = Field(..., description="Check timestamp")
    version: str = Field(..., description="API version")
    dependencies: Dict[str, str] = Field(..., description="Dependency status")


def calculate_demo_price(vehicle: VehicleDataRequest) -> float:
    """Calculate a realistic demo price based on vehicle attributes."""
    base_price = 20000  # Base price
    
    # Adjust for year (depreciation)
    current_year = datetime.now().year
    age = current_year - vehicle.year
    depreciation = max(0, base_price * 0.1 * age)
    
    # Adjust for mileage
    mileage_adjustment = vehicle.mileage * 0.1
    
    # Adjust for condition
    condition_multipliers = {
        "excellent": 1.2,
        "good": 1.0,
        "fair": 0.8,
        "poor": 0.6
    }
    condition_mult = condition_multipliers.get(vehicle.condition, 1.0)
    
    # Calculate final price
    price = (base_price - depreciation - mileage_adjustment) * condition_mult
    
    # Add some randomness for realism
    price += random.uniform(-2000, 2000)
    
    return max(5000, price)  # Minimum price


@app.get("/", tags=["General"])
async def root():
    """Root endpoint with basic API information."""
    return {
        "service": "Vehicle Price Prediction API - Demo",
        "version": "1.0.0",
        "status": "running",
        "message": "Fast demo version - ready for testing!",
        "docs_url": "/docs"
    }


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    """Comprehensive health check endpoint."""
    return HealthResponse(
        status="healthy",
        timestamp=datetime.now().isoformat(),
        version="1.0.0",
        dependencies={
            "demo_mode": "active",
            "api_server": "healthy",
            "ml_models": "simulated"
        }
    )


@app.post("/predict", response_model=PredictionResponse, tags=["Prediction"])
async def predict_price(
    vehicle: VehicleDataRequest,
    model_name: str = "default_model",
    include_market_data: bool = True
):
    """
    Predict vehicle price for a single vehicle.
    
    - **vehicle**: Vehicle information for prediction
    - **model_name**: ML model to use (default: "default_model")
    - **include_market_data**: Whether to include market comparison data
    """
    try:
        # Validate inputs
        if vehicle.fuel_type not in FUEL_TYPES:
            raise HTTPException(status_code=400, detail=f"Invalid fuel_type. Must be one of: {FUEL_TYPES}")
        
        if vehicle.transmission not in TRANSMISSIONS:
            raise HTTPException(status_code=400, detail=f"Invalid transmission. Must be one of: {TRANSMISSIONS}")
        
        if vehicle.condition not in CONDITIONS:
            raise HTTPException(status_code=400, detail=f"Invalid condition. Must be one of: {CONDITIONS}")
        
        # Calculate prediction
        predicted_price = calculate_demo_price(vehicle)
        confidence = random.uniform(0.75, 0.95)
        
        # Create price range
        price_range = {
            "min": predicted_price * 0.9,
            "max": predicted_price * 1.1
        }
        
        # Generate factors
        factors = {
            "year_impact": random.uniform(0.1, 0.3),
            "mileage_impact": random.uniform(0.1, 0.25),
            "condition_impact": random.uniform(0.15, 0.35),
            "make_model_impact": random.uniform(0.2, 0.4),
            "location_impact": random.uniform(0.05, 0.15)
        }
        
        # Market comparison (if requested)
        market_comparison = None
        if include_market_data:
            market_comparison = {
                "similar_vehicles_found": random.randint(15, 50),
                "average_market_price": predicted_price * random.uniform(0.95, 1.05),
                "market_trend": random.choice(["stable", "increasing", "decreasing"]),
                "days_on_market_avg": random.randint(20, 60)
            }
        
        return PredictionResponse(
            predicted_price=round(predicted_price, 2),
            confidence_score=round(confidence, 3),
            price_range=price_range,
            model_version=f"{model_name}_v1.2.3",
            factors=factors,
            market_comparison=market_comparison,
            timestamp=datetime.now().isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail={"error": "PREDICTION_ERROR", "message": str(e)})


@app.post("/predict/batch", response_model=List[PredictionResponse], tags=["Prediction"])
async def batch_predict(
    vehicles: List[VehicleDataRequest],
    model_name: str = "default_model"
):
    """
    Predict prices for multiple vehicles in batch.
    
    - **vehicles**: List of vehicles for prediction
    - **model_name**: ML model to use for all predictions
    """
    try:
        responses = []
        
        for vehicle in vehicles:
            # Use the single prediction logic
            prediction = await predict_price(vehicle, model_name, include_market_data=False)
            responses.append(prediction)
        
        return responses
        
    except Exception as e:
        logger.error(f"Batch prediction error: {str(e)}")
        raise HTTPException(status_code=500, detail={"error": "BATCH_PREDICTION_ERROR", "message": str(e)})


@app.get("/models", tags=["Models"])
async def list_models():
    """Get list of available ML models."""
    return {
        "models": DEMO_MODELS,
        "default": "default_model",
        "description": "Demo models for testing"
    }


@app.get("/enums", tags=["Reference"])
async def get_enums():
    """Get available enum values for vehicle attributes."""
    return {
        "fuel_types": FUEL_TYPES,
        "transmissions": TRANSMISSIONS,
        "conditions": CONDITIONS
    }


@app.get("/demo", tags=["Demo"])
async def get_demo_data():
    """Get sample data for testing the API."""
    return {
        "sample_vehicle": {
            "make": "Toyota",
            "model": "Camry",
            "year": 2020,
            "mileage": 25000.0,
            "fuel_type": "gasoline",
            "transmission": "automatic",
            "engine_size": 2.4,
            "condition": "good",
            "location": "California",
            "previous_owners": 1,
            "accident_history": False,
            "service_history": 0.8,
            "features": ["leather_seats", "sunroof"]
        },
        "curl_example": 'curl -X POST "http://localhost:8000/predict" -H "Content-Type: application/json" -d \'{"make":"Toyota","model":"Camry","year":2020,"mileage":25000,"fuel_type":"gasoline","transmission":"automatic","engine_size":2.4,"condition":"good","location":"California"}\''
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
