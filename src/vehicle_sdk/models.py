"""
Vehicle data models and schemas for the prediction SDK.
"""

from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from datetime import datetime
from enum import Enum


class FuelType(Enum):
    """Enumeration for fuel types."""
    GASOLINE = "gasoline"
    DIESEL = "diesel"
    ELECTRIC = "electric"
    HYBRID = "hybrid"
    LPG = "lpg"


class Transmission(Enum):
    """Enumeration for transmission types."""
    MANUAL = "manual"
    AUTOMATIC = "automatic"
    CVT = "cvt"
    SEMI_AUTOMATIC = "semi_automatic"


class VehicleCondition(Enum):
    """Enumeration for vehicle condition."""
    EXCELLENT = "excellent"
    GOOD = "good"
    FAIR = "fair"
    POOR = "poor"


@dataclass
class VehicleData:
    """
    Vehicle data structure for price prediction.
    
    Attributes:
        make: Vehicle manufacturer (e.g., Toyota, BMW)
        model: Vehicle model (e.g., Camry, X5)
        year: Manufacturing year
        mileage: Total miles driven
        fuel_type: Type of fuel used
        transmission: Transmission type
        engine_size: Engine displacement in liters
        condition: Overall condition of the vehicle
        location: Geographic location (affects market pricing)
        previous_owners: Number of previous owners
        accident_history: Whether vehicle has accident history
        service_history: Service record completeness (0-1 scale)
        features: Additional features (leather seats, sunroof, etc.)
    """
    make: str
    model: str
    year: int
    mileage: float
    fuel_type: FuelType
    transmission: Transmission
    engine_size: float
    condition: VehicleCondition
    location: str
    previous_owners: int = 1
    accident_history: bool = False
    service_history: float = 1.0  # 0-1 scale
    features: Optional[List[str]] = None
    
    def __post_init__(self):
        """Validate data after initialization."""
        if self.year < 1900 or self.year > datetime.now().year + 1:
            raise ValueError(f"Invalid year: {self.year}")
        
        if self.mileage < 0:
            raise ValueError(f"Mileage cannot be negative: {self.mileage}")
            
        if self.engine_size <= 0:
            raise ValueError(f"Engine size must be positive: {self.engine_size}")
            
        if not 0 <= self.service_history <= 1:
            raise ValueError(f"Service history must be between 0 and 1: {self.service_history}")
            
        if self.previous_owners < 0:
            raise ValueError(f"Previous owners cannot be negative: {self.previous_owners}")
        
        if self.features is None:
            self.features = []
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API serialization."""
        return {
            "make": self.make,
            "model": self.model,
            "year": self.year,
            "mileage": self.mileage,
            "fuel_type": self.fuel_type.value,
            "transmission": self.transmission.value,
            "engine_size": self.engine_size,
            "condition": self.condition.value,
            "location": self.location,
            "previous_owners": self.previous_owners,
            "accident_history": self.accident_history,
            "service_history": self.service_history,
            "features": self.features
        }


@dataclass
class PredictionResult:
    """
    Result of vehicle price prediction.
    
    Attributes:
        predicted_price: Predicted price in USD
        confidence_score: Confidence level (0-1)
        price_range: Minimum and maximum price estimates
        model_version: Version of the ML model used
        factors: Key factors influencing the prediction
        market_comparison: Comparison with similar vehicles
        timestamp: When the prediction was made
    """
    predicted_price: float
    confidence_score: float
    price_range: tuple[float, float]
    model_version: str
    factors: Dict[str, float]
    market_comparison: Optional[Dict[str, Any]] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        """Set timestamp if not provided."""
        if self.timestamp is None:
            self.timestamp = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API serialization."""
        return {
            "predicted_price": self.predicted_price,
            "confidence_score": self.confidence_score,
            "price_range": {
                "min": self.price_range[0],
                "max": self.price_range[1]
            },
            "model_version": self.model_version,
            "factors": self.factors,
            "market_comparison": self.market_comparison,
            "timestamp": self.timestamp.isoformat()
        }


@dataclass
class ModelConfig:
    """
    Configuration for ML models.
    
    Attributes:
        model_name: Name of the model
        model_type: Type of algorithm (e.g., 'random_forest', 'xgboost')
        hyperparameters: Model hyperparameters
        feature_columns: List of feature columns to use
        target_column: Target variable column name
        preprocessing_steps: Data preprocessing configuration
        validation_split: Fraction of data for validation
        random_state: Random seed for reproducibility
    """
    model_name: str
    model_type: str
    hyperparameters: Dict[str, Any]
    feature_columns: List[str]
    target_column: str = "price"
    preprocessing_steps: Optional[List[str]] = None
    validation_split: float = 0.2
    random_state: int = 42
    
    def __post_init__(self):
        """Set default preprocessing steps if not provided."""
        if self.preprocessing_steps is None:
            self.preprocessing_steps = [
                "handle_missing_values",
                "encode_categorical",
                "scale_numerical",
                "feature_engineering"
            ]


@dataclass
class MarketData:
    """
    Market data for comparison and analysis.
    
    Attributes:
        region: Geographic region
        average_price: Average price for similar vehicles
        price_trend: Price trend over time
        inventory_count: Number of similar vehicles in market
        days_on_market: Average days vehicles stay on market
    """
    region: str
    average_price: float
    price_trend: float  # Percentage change
    inventory_count: int
    days_on_market: float
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for API serialization."""
        return {
            "region": self.region,
            "average_price": self.average_price,
            "price_trend": self.price_trend,
            "inventory_count": self.inventory_count,
            "days_on_market": self.days_on_market
        }
