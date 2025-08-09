"""
Main vehicle price predictor class.
"""

import logging
import pickle
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Union
from datetime import datetime
import boto3
from botocore.exceptions import ClientError

from .models import VehicleData, PredictionResult, ModelConfig, MarketData
from .exceptions import ModelNotFoundError, PredictionError, ValidationError
from .utils import DataProcessor, FeatureEngineer


logger = logging.getLogger(__name__)


class VehiclePricePredictor:
    """
    Main class for vehicle price prediction.
    
    Provides methods for loading models, making predictions, and managing
    the prediction pipeline. Integrates with AWS services for model storage
    and market data retrieval.
    """
    
    def __init__(self, 
                 aws_region: str = "us-east-1",
                 s3_bucket: str = None,
                 model_prefix: str = "models/",
                 cache_enabled: bool = True):
        """
        Initialize the vehicle price predictor.
        
        Args:
            aws_region: AWS region for S3 and other services
            s3_bucket: S3 bucket for model storage
            model_prefix: Prefix for model files in S3
            cache_enabled: Whether to enable local model caching
        """
        self.aws_region = aws_region
        self.s3_bucket = s3_bucket
        self.model_prefix = model_prefix
        self.cache_enabled = cache_enabled
        
        # Initialize AWS clients
        self.s3_client = boto3.client('s3', region_name=aws_region)
        self.dynamodb = boto3.resource('dynamodb', region_name=aws_region)
        
        # Initialize components
        self.data_processor = DataProcessor()
        self.feature_engineer = FeatureEngineer()
        
        # Model cache
        self._model_cache = {}
        self._market_data_cache = {}
        
        logger.info(f"VehiclePricePredictor initialized for region {aws_region}")
    
    def load_model(self, model_name: str) -> object:
        """
        Load a machine learning model from S3 or cache.
        
        Args:
            model_name: Name of the model to load
            
        Returns:
            Loaded ML model object
            
        Raises:
            ModelNotFoundError: If model is not found
        """
        if self.cache_enabled and model_name in self._model_cache:
            logger.info(f"Loading model {model_name} from cache")
            return self._model_cache[model_name]
        
        try:
            # Construct S3 key
            s3_key = f"{self.model_prefix}{model_name}.pkl"
            
            # Download model from S3
            logger.info(f"Downloading model {model_name} from S3")
            response = self.s3_client.get_object(Bucket=self.s3_bucket, Key=s3_key)
            model_data = response['Body'].read()
            
            # Deserialize model
            model = pickle.loads(model_data)
            
            # Cache the model
            if self.cache_enabled:
                self._model_cache[model_name] = model
            
            logger.info(f"Successfully loaded model {model_name}")
            return model
            
        except ClientError as e:
            if e.response['Error']['Code'] == 'NoSuchKey':
                raise ModelNotFoundError(model_name)
            raise PredictionError(f"Failed to load model from S3: {str(e)}")
        except Exception as e:
            raise PredictionError(f"Failed to deserialize model: {str(e)}")
    
    def predict(self, 
                vehicle_data: VehicleData, 
                model_name: str = "default_model",
                include_market_data: bool = True) -> PredictionResult:
        """
        Predict vehicle price for given vehicle data.
        
        Args:
            vehicle_data: Vehicle information for prediction
            model_name: Name of the model to use
            include_market_data: Whether to include market comparison
            
        Returns:
            Prediction result with price and metadata
            
        Raises:
            ValidationError: If input data is invalid
            PredictionError: If prediction fails
        """
        try:
            # Validate input data
            self._validate_vehicle_data(vehicle_data)
            
            # Load the model
            model = self.load_model(model_name)
            
            # Process and engineer features
            processed_data = self.data_processor.process_vehicle_data(vehicle_data)
            features = self.feature_engineer.engineer_features(processed_data)
            
            # Make prediction
            prediction = model.predict([features])[0]
            
            # Calculate confidence score
            confidence = self._calculate_confidence(model, features)
            
            # Calculate price range
            price_range = self._calculate_price_range(prediction, confidence)
            
            # Get feature importance
            factors = self._get_prediction_factors(model, features)
            
            # Get market data if requested
            market_comparison = None
            if include_market_data:
                market_comparison = self._get_market_comparison(vehicle_data)
            
            result = PredictionResult(
                predicted_price=float(prediction),
                confidence_score=confidence,
                price_range=price_range,
                model_version=model_name,
                factors=factors,
                market_comparison=market_comparison
            )
            
            # Log prediction for analytics
            self._log_prediction(vehicle_data, result)
            
            return result
            
        except Exception as e:
            if isinstance(e, (ValidationError, ModelNotFoundError)):
                raise
            raise PredictionError(f"Prediction failed: {str(e)}")
    
    def batch_predict(self, 
                     vehicle_data_list: List[VehicleData], 
                     model_name: str = "default_model") -> List[PredictionResult]:
        """
        Predict prices for multiple vehicles.
        
        Args:
            vehicle_data_list: List of vehicle data for batch prediction
            model_name: Name of the model to use
            
        Returns:
            List of prediction results
        """
        results = []
        for vehicle_data in vehicle_data_list:
            try:
                result = self.predict(vehicle_data, model_name, include_market_data=False)
                results.append(result)
            except Exception as e:
                logger.error(f"Batch prediction failed for vehicle: {str(e)}")
                # Continue with other predictions
                continue
        
        return results
    
    def get_available_models(self) -> List[Dict[str, str]]:
        """
        Get list of available models from S3.
        
        Returns:
            List of model information dictionaries
        """
        try:
            response = self.s3_client.list_objects_v2(
                Bucket=self.s3_bucket,
                Prefix=self.model_prefix
            )
            
            models = []
            for obj in response.get('Contents', []):
                if obj['Key'].endswith('.pkl'):
                    model_name = obj['Key'].replace(self.model_prefix, '').replace('.pkl', '')
                    models.append({
                        'name': model_name,
                        'last_modified': obj['LastModified'].isoformat(),
                        'size': obj['Size']
                    })
            
            return models
            
        except ClientError as e:
            raise PredictionError(f"Failed to list models: {str(e)}")
    
    def _validate_vehicle_data(self, vehicle_data: VehicleData) -> None:
        """Validate vehicle data before prediction."""
        current_year = datetime.now().year
        
        if vehicle_data.year > current_year:
            raise ValidationError("year", str(vehicle_data.year), "Cannot be in the future")
        
        if vehicle_data.year < 1900:
            raise ValidationError("year", str(vehicle_data.year), "Too old")
        
        if vehicle_data.mileage < 0:
            raise ValidationError("mileage", str(vehicle_data.mileage), "Cannot be negative")
        
        if vehicle_data.engine_size <= 0:
            raise ValidationError("engine_size", str(vehicle_data.engine_size), "Must be positive")
        
        # Add more validation rules as needed
    
    def _calculate_confidence(self, model, features: List[float]) -> float:
        """Calculate prediction confidence score."""
        try:
            # For ensemble models, use prediction variance
            if hasattr(model, 'estimators_'):
                predictions = [est.predict([features])[0] for est in model.estimators_]
                variance = np.var(predictions)
                # Convert variance to confidence (0-1 scale)
                confidence = max(0.1, 1.0 - min(variance / 10000, 0.9))
            else:
                # For other models, use a default confidence based on training metrics
                confidence = 0.8  # This would come from model metadata in practice
            
            return float(confidence)
        except Exception:
            return 0.7  # Default confidence
    
    def _calculate_price_range(self, prediction: float, confidence: float) -> tuple[float, float]:
        """Calculate price range based on prediction and confidence."""
        # Lower confidence means wider range
        range_factor = 0.1 + (1 - confidence) * 0.2
        lower = prediction * (1 - range_factor)
        upper = prediction * (1 + range_factor)
        return (lower, upper)
    
    def _get_prediction_factors(self, model, features: List[float]) -> Dict[str, float]:
        """Get factors that influenced the prediction."""
        # This is a simplified version - in practice, you'd use SHAP or similar
        factor_names = [
            "age", "mileage", "brand", "condition", "fuel_type", 
            "transmission", "engine_size", "location", "features"
        ]
        
        try:
            if hasattr(model, 'feature_importances_'):
                importances = model.feature_importances_
                factors = dict(zip(factor_names[:len(importances)], 
                                 [float(imp) for imp in importances]))
            else:
                # Default factors
                factors = {name: 0.1 for name in factor_names}
            
            return factors
        except Exception:
            return {name: 0.1 for name in factor_names}
    
    def _get_market_comparison(self, vehicle_data: VehicleData) -> Optional[Dict]:
        """Get market comparison data for the vehicle."""
        try:
            # In practice, this would query a market data service
            # For demo purposes, return mock data
            market_data = MarketData(
                region=vehicle_data.location,
                average_price=25000.0,
                price_trend=2.5,  # 2.5% increase
                inventory_count=150,
                days_on_market=45.0
            )
            
            return market_data.to_dict()
        except Exception as e:
            logger.warning(f"Failed to get market data: {str(e)}")
            return None
    
    def _log_prediction(self, vehicle_data: VehicleData, result: PredictionResult) -> None:
        """Log prediction for analytics and monitoring."""
        try:
            # In practice, this would write to DynamoDB or CloudWatch
            log_entry = {
                "timestamp": datetime.now().isoformat(),
                "vehicle": vehicle_data.to_dict(),
                "prediction": result.to_dict()
            }
            logger.info(f"Prediction logged: {log_entry}")
        except Exception as e:
            logger.warning(f"Failed to log prediction: {str(e)}")
    
    def clear_cache(self) -> None:
        """Clear model and data cache."""
        self._model_cache.clear()
        self._market_data_cache.clear()
        logger.info("Model cache cleared")
    
    def health_check(self) -> Dict[str, str]:
        """Perform health check of the predictor."""
        status = {"status": "healthy", "timestamp": datetime.now().isoformat()}
        
        try:
            # Check S3 connectivity
            self.s3_client.head_bucket(Bucket=self.s3_bucket)
            status["s3_connection"] = "ok"
        except Exception as e:
            status["s3_connection"] = f"error: {str(e)}"
            status["status"] = "unhealthy"
        
        return status
