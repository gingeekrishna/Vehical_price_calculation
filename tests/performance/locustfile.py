"""
Performance tests using Locust for load testing the Vehicle Price Prediction API.
"""

from locust import HttpUser, task, between
import json
import random


class VehiclePredictionUser(HttpUser):
    """
    Simulates a user making requests to the Vehicle Price Prediction API.
    """
    
    wait_time = between(1, 3)  # Wait 1-3 seconds between requests
    
    def on_start(self):
        """Called when a user starts."""
        # In a real scenario, you would authenticate here
        self.headers = {
            "Authorization": "Bearer test_token",
            "Content-Type": "application/json"
        }
    
    @task(3)
    def predict_price(self):
        """Test single vehicle price prediction (70% of requests)."""
        vehicle_data = self._generate_random_vehicle()
        
        response = self.client.post(
            "/predict",
            json=vehicle_data,
            headers=self.headers,
            name="predict_single_vehicle"
        )
        
        if response.status_code == 200:
            data = response.json()
            # Validate response structure
            assert "predicted_price" in data
            assert "confidence_score" in data
            assert 0 <= data["confidence_score"] <= 1
    
    @task(1)
    def batch_predict(self):
        """Test batch prediction (20% of requests)."""
        vehicles = [self._generate_random_vehicle() for _ in range(random.randint(2, 5))]
        batch_data = {
            "vehicles": vehicles,
            "model_name": "default_model"
        }
        
        response = self.client.post(
            "/predict/batch",
            json=batch_data,
            headers=self.headers,
            name="predict_batch"
        )
        
        if response.status_code == 200:
            data = response.json()
            assert len(data) == len(vehicles)
    
    @task(1)
    def health_check(self):
        """Test health endpoint (10% of requests)."""
        response = self.client.get("/health", name="health_check")
        assert response.status_code == 200
    
    def _generate_random_vehicle(self):
        """Generate random vehicle data for testing."""
        makes = ["Toyota", "Honda", "Ford", "BMW", "Mercedes", "Audi", "Nissan"]
        models = ["Sedan", "SUV", "Truck", "Hatchback", "Coupe"]
        fuel_types = ["gasoline", "diesel", "electric", "hybrid"]
        transmissions = ["automatic", "manual", "cvt"]
        conditions = ["excellent", "good", "fair", "poor"]
        locations = ["California", "Texas", "New York", "Florida", "Illinois"]
        features = ["leather_seats", "sunroof", "gps", "bluetooth", "backup_camera", "heated_seats"]
        
        return {
            "make": random.choice(makes),
            "model": random.choice(models),
            "year": random.randint(2010, 2023),
            "mileage": random.randint(5000, 150000),
            "fuel_type": random.choice(fuel_types),
            "transmission": random.choice(transmissions),
            "engine_size": round(random.uniform(1.0, 6.0), 1),
            "condition": random.choice(conditions),
            "location": random.choice(locations),
            "previous_owners": random.randint(1, 4),
            "accident_history": random.choice([True, False]),
            "service_history": round(random.uniform(0.5, 1.0), 2),
            "features": random.sample(features, random.randint(0, 3))
        }


class AdminUser(HttpUser):
    """
    Simulates an admin user performing administrative tasks.
    """
    
    wait_time = between(5, 15)  # Longer wait time for admin tasks
    weight = 1  # Lower weight means fewer admin users
    
    def on_start(self):
        """Called when an admin user starts."""
        self.headers = {
            "Authorization": "Bearer admin_token",
            "Content-Type": "application/json"
        }
    
    @task(2)
    def list_models(self):
        """Test model listing."""
        response = self.client.get(
            "/models",
            headers=self.headers,
            name="list_models"
        )
        assert response.status_code == 200
    
    @task(1)
    def clear_cache(self):
        """Test cache clearing."""
        response = self.client.delete(
            "/cache",
            headers=self.headers,
            name="clear_cache"
        )
        assert response.status_code == 200
    
    @task(1)
    def get_enums(self):
        """Test enum endpoint."""
        response = self.client.get("/enums", name="get_enums")
        assert response.status_code == 200
