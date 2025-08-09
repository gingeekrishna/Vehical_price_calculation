"""
Custom exceptions for the Vehicle Price Prediction SDK.
"""


class VehicleSDKException(Exception):
    """Base exception class for Vehicle SDK."""
    
    def __init__(self, message: str, error_code: str = None):
        super().__init__(message)
        self.message = message
        self.error_code = error_code or "VEHICLE_SDK_ERROR"
    
    def to_dict(self):
        """Convert exception to dictionary for API responses."""
        return {
            "error": self.error_code,
            "message": self.message,
            "type": self.__class__.__name__
        }


class ModelNotFoundError(VehicleSDKException):
    """Raised when a requested ML model is not found."""
    
    def __init__(self, model_name: str):
        message = f"Model '{model_name}' not found"
        super().__init__(message, "MODEL_NOT_FOUND")
        self.model_name = model_name


class ValidationError(VehicleSDKException):
    """Raised when input data validation fails."""
    
    def __init__(self, field: str, value: str, reason: str):
        message = f"Validation failed for field '{field}' with value '{value}': {reason}"
        super().__init__(message, "VALIDATION_ERROR")
        self.field = field
        self.value = value
        self.reason = reason


class PredictionError(VehicleSDKException):
    """Raised when prediction fails."""
    
    def __init__(self, reason: str):
        message = f"Prediction failed: {reason}"
        super().__init__(message, "PREDICTION_ERROR")


class ModelTrainingError(VehicleSDKException):
    """Raised when model training fails."""
    
    def __init__(self, reason: str):
        message = f"Model training failed: {reason}"
        super().__init__(message, "TRAINING_ERROR")


class DataProcessingError(VehicleSDKException):
    """Raised when data processing fails."""
    
    def __init__(self, reason: str):
        message = f"Data processing failed: {reason}"
        super().__init__(message, "DATA_PROCESSING_ERROR")


class ConfigurationError(VehicleSDKException):
    """Raised when configuration is invalid."""
    
    def __init__(self, parameter: str, reason: str):
        message = f"Configuration error for parameter '{parameter}': {reason}"
        super().__init__(message, "CONFIGURATION_ERROR")
        self.parameter = parameter


class APIError(VehicleSDKException):
    """Raised when API calls fail."""
    
    def __init__(self, endpoint: str, status_code: int, reason: str):
        message = f"API call to '{endpoint}' failed with status {status_code}: {reason}"
        super().__init__(message, "API_ERROR")
        self.endpoint = endpoint
        self.status_code = status_code
