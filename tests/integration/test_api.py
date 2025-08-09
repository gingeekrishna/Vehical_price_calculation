"""
Integration tests for the Vehicle Price Prediction API.
Tests the FastAPI endpoints with realistic scenarios.
"""

import pytest
import json
from fastapi.testclient import TestClient
from unittest.mock import patch, Mock

from src.api.main import app
from src.vehicle_sdk import PredictionResult
from src.vehicle_sdk.models import FuelType, Transmission, VehicleCondition


@pytest.fixture
def client():
    """Create a test client for the FastAPI app."""
    return TestClient(app)


@pytest.fixture
def mock_predictor():
    """Mock the predictor for testing."""
    with patch('src.api.main.predictor') as mock:
        yield mock


@pytest.fixture
def sample_vehicle_request():
    """Sample vehicle data for API requests."""
    return {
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
        "service_history": 0.9,
        "features": ["leather_seats", "sunroof"]
    }


@pytest.fixture
def mock_prediction_result():
    """Mock prediction result."""
    from datetime import datetime
    return PredictionResult(
        predicted_price=28500.0,
        confidence_score=0.85,
        price_range=(26000.0, 31000.0),
        model_version="test_model",
        factors={
            "age": 0.25,
            "mileage": 0.30,
            "brand": 0.20,
            "condition": 0.25
        },
        market_comparison={
            "region": "California",
            "average_price": 27000.0,
            "price_trend": 2.5
        },
        timestamp=datetime.now()
    )


class TestHealthEndpoint:
    """Test health check endpoint."""
    
    def test_health_check_success(self, client, mock_predictor):
        """Test successful health check."""
        mock_predictor.health_check.return_value = {
            "status": "healthy",
            "s3_connection": "ok"
        }
        
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "dependencies" in data
    
    def test_health_check_unhealthy(self, client, mock_predictor):
        """Test health check when service is unhealthy."""
        mock_predictor.health_check.return_value = {
            "status": "unhealthy",
            "s3_connection": "error: connection failed"
        }
        
        response = client.get("/health")
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "unhealthy"


class TestPredictionEndpoints:
    """Test prediction endpoints."""
    
    def test_predict_success(self, client, mock_predictor, sample_vehicle_request, mock_prediction_result):
        """Test successful price prediction."""
        mock_predictor.predict.return_value = mock_prediction_result
        
        # Mock authentication
        with patch('src.api.main.get_current_user') as mock_auth:
            mock_auth.return_value = {"user_id": "test_user"}
            
            response = client.post(
                "/predict",
                json=sample_vehicle_request,
                headers={"Authorization": "Bearer test_token"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert data["predicted_price"] == 28500.0
        assert data["confidence_score"] == 0.85
        assert "price_range" in data
        assert "factors" in data
        assert "market_comparison" in data
    
    def test_predict_invalid_data(self, client):
        """Test prediction with invalid vehicle data."""
        invalid_request = {
            "make": "Toyota",
            "model": "Camry",
            "year": 1800,  # Invalid year
            "mileage": 25000.0,
            "fuel_type": "gasoline",
            "transmission": "automatic",
            "engine_size": 2.4,
            "condition": "good",
            "location": "California"
        }
        
        with patch('src.api.main.get_current_user') as mock_auth:
            mock_auth.return_value = {"user_id": "test_user"}
            
            response = client.post(
                "/predict",
                json=invalid_request,
                headers={"Authorization": "Bearer test_token"}
            )
        
        assert response.status_code == 422  # Validation error
    
    def test_predict_unauthorized(self, client, sample_vehicle_request):
        """Test prediction without authentication."""
        response = client.post("/predict", json=sample_vehicle_request)
        
        assert response.status_code == 403  # Forbidden
    
    def test_batch_predict_success(self, client, mock_predictor, sample_vehicle_request, mock_prediction_result):
        """Test successful batch prediction."""
        batch_request = {
            "vehicles": [sample_vehicle_request, sample_vehicle_request],
            "model_name": "test_model"
        }
        
        mock_predictor.batch_predict.return_value = [mock_prediction_result, mock_prediction_result]
        
        with patch('src.api.main.get_current_user') as mock_auth:
            mock_auth.return_value = {"user_id": "test_user"}
            
            response = client.post(
                "/predict/batch",
                json=batch_request,
                headers={"Authorization": "Bearer test_token"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert len(data) == 2
        assert all(item["predicted_price"] == 28500.0 for item in data)
    
    def test_batch_predict_empty_list(self, client):
        """Test batch prediction with empty vehicle list."""
        batch_request = {
            "vehicles": [],
            "model_name": "test_model"
        }
        
        with patch('src.api.main.get_current_user') as mock_auth:
            mock_auth.return_value = {"user_id": "test_user"}
            
            response = client.post(
                "/predict/batch",
                json=batch_request,
                headers={"Authorization": "Bearer test_token"}
            )
        
        assert response.status_code == 422  # Validation error


class TestModelManagementEndpoints:
    """Test model management endpoints."""
    
    def test_list_models_success(self, client, mock_predictor):
        """Test successful model listing."""
        mock_predictor.get_available_models.return_value = [
            {
                "name": "random_forest_v1",
                "last_modified": "2023-01-01T00:00:00",
                "size": 1024000
            },
            {
                "name": "xgboost_v2",
                "last_modified": "2023-01-02T00:00:00",
                "size": 2048000
            }
        ]
        
        with patch('src.api.main.get_current_user') as mock_auth:
            mock_auth.return_value = {"user_id": "test_user"}
            
            response = client.get(
                "/models",
                headers={"Authorization": "Bearer test_token"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert "models" in data
        assert len(data["models"]) == 2
    
    def test_retrain_model_success(self, client):
        """Test successful model retraining trigger."""
        with patch('src.api.main.get_current_user') as mock_auth:
            mock_auth.return_value = {"user_id": "test_user"}
            
            response = client.post(
                "/models/test_model/retrain",
                headers={"Authorization": "Bearer test_token"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "in_progress"
        assert "test_model" in data["message"]
    
    def test_clear_cache_success(self, client, mock_predictor):
        """Test successful cache clearing."""
        with patch('src.api.main.get_current_user') as mock_auth:
            mock_auth.return_value = {"user_id": "test_user"}
            
            response = client.delete(
                "/cache",
                headers={"Authorization": "Bearer test_token"}
            )
        
        assert response.status_code == 200
        data = response.json()
        assert "Cache cleared successfully" in data["message"]
        mock_predictor.clear_cache.assert_called_once()


class TestReferenceEndpoints:
    """Test reference and utility endpoints."""
    
    def test_get_enums(self, client):
        """Test getting enum values."""
        response = client.get("/enums")
        
        assert response.status_code == 200
        data = response.json()
        assert "fuel_types" in data
        assert "transmissions" in data
        assert "conditions" in data
        assert "gasoline" in data["fuel_types"]
        assert "automatic" in data["transmissions"]
        assert "good" in data["conditions"]
    
    def test_root_endpoint(self, client):
        """Test root endpoint."""
        response = client.get("/")
        
        assert response.status_code == 200
        data = response.json()
        assert data["service"] == "Vehicle Price Prediction API"
        assert "version" in data
        assert "docs_url" in data


class TestErrorHandling:
    """Test error handling scenarios."""
    
    def test_prediction_with_invalid_fuel_type(self, client):
        """Test prediction with invalid fuel type."""
        invalid_request = {
            "make": "Toyota",
            "model": "Camry",
            "year": 2020,
            "mileage": 25000.0,
            "fuel_type": "invalid_fuel",  # Invalid fuel type
            "transmission": "automatic",
            "engine_size": 2.4,
            "condition": "good",
            "location": "California"
        }
        
        with patch('src.api.main.get_current_user') as mock_auth:
            mock_auth.return_value = {"user_id": "test_user"}
            
            response = client.post(
                "/predict",
                json=invalid_request,
                headers={"Authorization": "Bearer test_token"}
            )
        
        assert response.status_code == 422
    
    def test_internal_server_error(self, client, mock_predictor, sample_vehicle_request):
        """Test handling of internal server errors."""
        from src.vehicle_sdk.exceptions import PredictionError
        
        mock_predictor.predict.side_effect = PredictionError("Internal model error")
        
        with patch('src.api.main.get_current_user') as mock_auth:
            mock_auth.return_value = {"user_id": "test_user"}
            
            response = client.post(
                "/predict",
                json=sample_vehicle_request,
                headers={"Authorization": "Bearer test_token"}
            )
        
        assert response.status_code == 400
        data = response.json()
        assert "error" in data["detail"]


class TestPerformance:
    """Test performance-related scenarios."""
    
    def test_concurrent_predictions(self, client, mock_predictor, sample_vehicle_request, mock_prediction_result):
        """Test handling concurrent prediction requests."""
        import threading
        import time
        
        mock_predictor.predict.return_value = mock_prediction_result
        results = []
        
        def make_request():
            with patch('src.api.main.get_current_user') as mock_auth:
                mock_auth.return_value = {"user_id": "test_user"}
                
                response = client.post(
                    "/predict",
                    json=sample_vehicle_request,
                    headers={"Authorization": "Bearer test_token"}
                )
                results.append(response.status_code)
        
        # Create multiple threads for concurrent requests
        threads = []
        for _ in range(5):
            thread = threading.Thread(target=make_request)
            threads.append(thread)
            thread.start()
        
        # Wait for all threads to complete
        for thread in threads:
            thread.join()
        
        # All requests should succeed
        assert len(results) == 5
        assert all(status == 200 for status in results)


class TestDataValidation:
    """Test comprehensive data validation."""
    
    @pytest.mark.parametrize("field,value,expected_status", [
        ("year", 2030, 422),  # Future year
        ("mileage", -1000, 422),  # Negative mileage
        ("engine_size", 0, 422),  # Zero engine size
        ("previous_owners", -1, 422),  # Negative owners
        ("service_history", 1.5, 422),  # Service history > 1
    ])
    def test_field_validation(self, client, sample_vehicle_request, field, value, expected_status):
        """Test validation of specific fields."""
        request_data = sample_vehicle_request.copy()
        request_data[field] = value
        
        with patch('src.api.main.get_current_user') as mock_auth:
            mock_auth.return_value = {"user_id": "test_user"}
            
            response = client.post(
                "/predict",
                json=request_data,
                headers={"Authorization": "Bearer test_token"}
            )
        
        assert response.status_code == expected_status


if __name__ == "__main__":
    pytest.main([__file__])
