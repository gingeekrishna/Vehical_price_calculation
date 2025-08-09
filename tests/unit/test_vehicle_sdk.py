"""
Unit tests for the Vehicle Price Prediction SDK.
Demonstrates comprehensive testing practices including mocking, fixtures, and parametrized tests.
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch, MagicMock
from datetime import datetime

from src.vehicle_sdk import VehiclePricePredictor, VehicleData, PredictionResult
from src.vehicle_sdk.models import FuelType, Transmission, VehicleCondition
from src.vehicle_sdk.exceptions import ValidationError, ModelNotFoundError, PredictionError
from src.vehicle_sdk.utils import DataProcessor, FeatureEngineer


class TestVehicleData:
    """Test VehicleData model validation and functionality."""
    
    def test_valid_vehicle_data_creation(self):
        """Test creating valid VehicleData object."""
        vehicle_data = VehicleData(
            make="Toyota",
            model="Camry",
            year=2020,
            mileage=25000.0,
            fuel_type=FuelType.GASOLINE,
            transmission=Transmission.AUTOMATIC,
            engine_size=2.4,
            condition=VehicleCondition.GOOD,
            location="California",
            previous_owners=1,
            accident_history=False,
            service_history=0.9,
            features=["leather_seats", "sunroof"]
        )
        
        assert vehicle_data.make == "Toyota"
        assert vehicle_data.model == "Camry"
        assert vehicle_data.year == 2020
        assert vehicle_data.fuel_type == FuelType.GASOLINE
        assert len(vehicle_data.features) == 2
    
    def test_invalid_year_raises_error(self):
        """Test that invalid year raises ValueError."""
        with pytest.raises(ValueError, match="Invalid year"):
            VehicleData(
                make="Toyota",
                model="Camry",
                year=1800,  # Invalid year
                mileage=25000.0,
                fuel_type=FuelType.GASOLINE,
                transmission=Transmission.AUTOMATIC,
                engine_size=2.4,
                condition=VehicleCondition.GOOD,
                location="California"
            )
    
    def test_negative_mileage_raises_error(self):
        """Test that negative mileage raises ValueError."""
        with pytest.raises(ValueError, match="Mileage cannot be negative"):
            VehicleData(
                make="Toyota",
                model="Camry",
                year=2020,
                mileage=-1000.0,  # Invalid mileage
                fuel_type=FuelType.GASOLINE,
                transmission=Transmission.AUTOMATIC,
                engine_size=2.4,
                condition=VehicleCondition.GOOD,
                location="California"
            )
    
    def test_to_dict_conversion(self):
        """Test VehicleData to dictionary conversion."""
        vehicle_data = VehicleData(
            make="Toyota",
            model="Camry",
            year=2020,
            mileage=25000.0,
            fuel_type=FuelType.GASOLINE,
            transmission=Transmission.AUTOMATIC,
            engine_size=2.4,
            condition=VehicleCondition.GOOD,
            location="California"
        )
        
        result = vehicle_data.to_dict()
        
        assert result["make"] == "Toyota"
        assert result["fuel_type"] == "gasoline"
        assert result["year"] == 2020
        assert isinstance(result, dict)


class TestDataProcessor:
    """Test DataProcessor functionality."""
    
    @pytest.fixture
    def sample_vehicle_data(self):
        """Create sample VehicleData for testing."""
        return VehicleData(
            make="Honda",
            model="Civic",
            year=2019,
            mileage=30000.0,
            fuel_type=FuelType.GASOLINE,
            transmission=Transmission.MANUAL,
            engine_size=1.8,
            condition=VehicleCondition.EXCELLENT,
            location="New York",
            features=["bluetooth", "backup_camera"]
        )
    
    def test_process_vehicle_data(self, sample_vehicle_data):
        """Test processing of vehicle data."""
        processor = DataProcessor()
        result = processor.process_vehicle_data(sample_vehicle_data)
        
        assert result["make"] == "honda"
        assert result["model"] == "civic"
        assert result["year"] == 2019
        assert result["fuel_type"] == "gasoline"
        assert result["feature_count"] == 2
        assert result["has_tech_features"] == 1


class TestFeatureEngineer:
    """Test FeatureEngineer functionality."""
    
    @pytest.fixture
    def sample_processed_data(self):
        """Create sample processed data for testing."""
        return {
            "make": "honda",
            "model": "civic",
            "year": 2019,
            "mileage": 30000.0,
            "engine_size": 1.8,
            "previous_owners": 1,
            "service_history": 0.9,
            "accident_history": 0,
            "feature_count": 2,
            "has_luxury_features": 0,
            "has_safety_features": 0,
            "has_tech_features": 1,
            "fuel_type": "gasoline",
            "transmission": "manual",
            "condition": "excellent",
            "location": "new york"
        }
    
    def test_engineer_features(self, sample_processed_data):
        """Test feature engineering."""
        engineer = FeatureEngineer()
        features = engineer.engineer_features(sample_processed_data)
        
        assert isinstance(features, list)
        assert len(features) > 0
        assert all(isinstance(f, (int, float)) for f in features)
    
    def test_get_feature_names(self):
        """Test getting feature names."""
        engineer = FeatureEngineer()
        feature_names = engineer.get_feature_names()
        
        assert isinstance(feature_names, list)
        assert "vehicle_age" in feature_names
        assert "mileage_per_year" in feature_names


class TestVehiclePricePredictor:
    """Test VehiclePricePredictor main functionality."""
    
    @pytest.fixture
    def mock_predictor(self):
        """Create a mock predictor for testing."""
        with patch('src.vehicle_sdk.predictor.boto3'):
            predictor = VehiclePricePredictor(
                aws_region="us-east-1",
                s3_bucket="test-bucket"
            )
            return predictor
    
    @pytest.fixture
    def sample_vehicle_data(self):
        """Create sample VehicleData for testing."""
        return VehicleData(
            make="BMW",
            model="X5",
            year=2021,
            mileage=15000.0,
            fuel_type=FuelType.GASOLINE,
            transmission=Transmission.AUTOMATIC,
            engine_size=3.0,
            condition=VehicleCondition.EXCELLENT,
            location="California",
            features=["leather_seats", "sunroof", "gps"]
        )
    
    @patch('src.vehicle_sdk.predictor.pickle.loads')
    @patch('src.vehicle_sdk.predictor.boto3.client')
    def test_load_model_success(self, mock_boto_client, mock_pickle_loads, mock_predictor):
        """Test successful model loading."""
        # Setup mocks
        mock_s3_client = Mock()
        mock_boto_client.return_value = mock_s3_client
        mock_s3_response = Mock()
        mock_s3_response.__getitem__.return_value.read.return_value = b"model_data"
        mock_s3_client.get_object.return_value = mock_s3_response
        
        mock_model = Mock()
        mock_pickle_loads.return_value = mock_model
        
        mock_predictor.s3_client = mock_s3_client
        
        # Test
        result = mock_predictor.load_model("test_model")
        
        # Assertions
        assert result == mock_model
        mock_s3_client.get_object.assert_called_once()
        mock_pickle_loads.assert_called_once()
    
    def test_load_model_not_found(self, mock_predictor):
        """Test model not found error."""
        from botocore.exceptions import ClientError
        
        # Setup mock to raise ClientError
        error_response = {'Error': {'Code': 'NoSuchKey'}}
        mock_predictor.s3_client.get_object.side_effect = ClientError(
            error_response, 'GetObject'
        )
        
        # Test
        with pytest.raises(ModelNotFoundError):
            mock_predictor.load_model("nonexistent_model")
    
    @patch.object(VehiclePricePredictor, 'load_model')
    @patch.object(VehiclePricePredictor, '_validate_vehicle_data')
    @patch.object(VehiclePricePredictor, '_calculate_confidence')
    @patch.object(VehiclePricePredictor, '_calculate_price_range')
    @patch.object(VehiclePricePredictor, '_get_prediction_factors')
    @patch.object(VehiclePricePredictor, '_log_prediction')
    def test_predict_success(self, mock_log, mock_factors, mock_range, 
                           mock_confidence, mock_validate, mock_load_model,
                           mock_predictor, sample_vehicle_data):
        """Test successful prediction."""
        # Setup mocks
        mock_model = Mock()
        mock_model.predict.return_value = [25000.0]
        mock_load_model.return_value = mock_model
        
        mock_confidence.return_value = 0.85
        mock_range.return_value = (23000.0, 27000.0)
        mock_factors.return_value = {"age": 0.3, "mileage": 0.4}
        
        # Mock data processing
        with patch.object(mock_predictor.data_processor, 'process_vehicle_data') as mock_process:
            mock_process.return_value = {"processed": "data"}
            
            with patch.object(mock_predictor.feature_engineer, 'engineer_features') as mock_engineer:
                mock_engineer.return_value = [1, 2, 3, 4, 5]
                
                # Test
                result = mock_predictor.predict(sample_vehicle_data, "test_model")
        
        # Assertions
        assert isinstance(result, PredictionResult)
        assert result.predicted_price == 25000.0
        assert result.confidence_score == 0.85
        assert result.price_range == (23000.0, 27000.0)
        mock_validate.assert_called_once_with(sample_vehicle_data)
        mock_load_model.assert_called_once_with("test_model")
    
    def test_validate_vehicle_data_invalid_year(self, mock_predictor):
        """Test validation with invalid year."""
        vehicle_data = VehicleData(
            make="Toyota",
            model="Camry",
            year=2030,  # Future year
            mileage=25000.0,
            fuel_type=FuelType.GASOLINE,
            transmission=Transmission.AUTOMATIC,
            engine_size=2.4,
            condition=VehicleCondition.GOOD,
            location="California"
        )
        
        with pytest.raises(ValidationError, match="Cannot be in the future"):
            mock_predictor._validate_vehicle_data(vehicle_data)
    
    @pytest.mark.parametrize("confidence,expected_min,expected_max", [
        (0.9, 22500.0, 27500.0),  # High confidence - narrow range
        (0.5, 20000.0, 30000.0),  # Low confidence - wide range
    ])
    def test_calculate_price_range(self, mock_predictor, confidence, expected_min, expected_max):
        """Test price range calculation with different confidence levels."""
        prediction = 25000.0
        result = mock_predictor._calculate_price_range(prediction, confidence)
        
        assert abs(result[0] - expected_min) < 1000  # Allow some tolerance
        assert abs(result[1] - expected_max) < 1000


class TestIntegration:
    """Integration tests for the complete prediction pipeline."""
    
    @pytest.fixture
    def integration_predictor(self):
        """Create a predictor for integration testing."""
        with patch('src.vehicle_sdk.predictor.boto3'):
            predictor = VehiclePricePredictor(
                aws_region="us-east-1",
                s3_bucket="test-bucket",
                cache_enabled=False  # Disable caching for tests
            )
            return predictor
    
    def test_complete_prediction_pipeline(self, integration_predictor):
        """Test the complete prediction pipeline end-to-end."""
        # Create test vehicle data
        vehicle_data = VehicleData(
            make="Tesla",
            model="Model 3",
            year=2022,
            mileage=5000.0,
            fuel_type=FuelType.ELECTRIC,
            transmission=Transmission.AUTOMATIC,
            engine_size=0.0,  # Electric vehicle
            condition=VehicleCondition.EXCELLENT,
            location="California",
            features=["autopilot", "premium_audio", "sunroof"]
        )
        
        # Mock the model loading and prediction
        with patch.object(integration_predictor, 'load_model') as mock_load:
            mock_model = Mock()
            mock_model.predict.return_value = [45000.0]
            mock_model.feature_importances_ = np.array([0.1, 0.2, 0.3, 0.4])
            mock_load.return_value = mock_model
            
            # Make prediction
            result = integration_predictor.predict(vehicle_data, "test_model")
        
        # Verify result structure
        assert isinstance(result, PredictionResult)
        assert result.predicted_price > 0
        assert 0 <= result.confidence_score <= 1
        assert len(result.price_range) == 2
        assert result.price_range[0] < result.price_range[1]
        assert isinstance(result.factors, dict)
        assert result.model_version == "test_model"
    
    def test_batch_prediction(self, integration_predictor):
        """Test batch prediction functionality."""
        # Create multiple vehicle data objects
        vehicles = [
            VehicleData(
                make="Honda",
                model="Civic",
                year=2020,
                mileage=20000.0,
                fuel_type=FuelType.GASOLINE,
                transmission=Transmission.MANUAL,
                engine_size=1.5,
                condition=VehicleCondition.GOOD,
                location="Texas"
            ),
            VehicleData(
                make="Ford",
                model="F-150",
                year=2019,
                mileage=40000.0,
                fuel_type=FuelType.GASOLINE,
                transmission=Transmission.AUTOMATIC,
                engine_size=5.0,
                condition=VehicleCondition.FAIR,
                location="Texas"
            )
        ]
        
        # Mock the model
        with patch.object(integration_predictor, 'load_model') as mock_load:
            mock_model = Mock()
            mock_model.predict.return_value = [22000.0]
            mock_model.feature_importances_ = np.array([0.1, 0.2, 0.3, 0.4])
            mock_load.return_value = mock_model
            
            # Test batch prediction
            results = integration_predictor.batch_predict(vehicles, "test_model")
        
        # Verify results
        assert len(results) == 2
        assert all(isinstance(result, PredictionResult) for result in results)


if __name__ == "__main__":
    pytest.main([__file__])
