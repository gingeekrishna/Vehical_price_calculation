"""
Vehicle Price Prediction SDK

A comprehensive SDK for vehicle price prediction with machine learning capabilities.
Demonstrates Python development best practices and clean architecture.
"""

from .predictor import VehiclePricePredictor
from .models import VehicleData, PredictionResult, ModelConfig
from .exceptions import VehicleSDKException, ModelNotFoundError, ValidationError
from .utils import DataProcessor, FeatureEngineer

__version__ = "1.0.0"
__author__ = "Vehicle Prediction Team"

__all__ = [
    "VehiclePricePredictor",
    "VehicleData", 
    "PredictionResult",
    "ModelConfig",
    "VehicleSDKException",
    "ModelNotFoundError", 
    "ValidationError",
    "DataProcessor",
    "FeatureEngineer"
]
