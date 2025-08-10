# Application Logging Configuration for Vehicle Price Prediction Platform
# Structured logging setup for FastAPI application with correlation IDs

import logging
import json
import time
from typing import Dict, Any, Optional
from datetime import datetime
import uuid
from pythonjsonlogger import jsonlogger
import os

class CorrelationIdFilter(logging.Filter):
    """Add correlation ID to log records for request tracing"""
    
    def filter(self, record):
        # Get correlation ID from context or generate new one
        correlation_id = getattr(record, 'correlation_id', None)
        if not correlation_id:
            correlation_id = str(uuid.uuid4())
        record.correlation_id = correlation_id
        return True

class VehiclePredictionFormatter(jsonlogger.JsonFormatter):
    """Custom JSON formatter for Vehicle Prediction Platform logs"""
    
    def add_fields(self, log_record: Dict[str, Any], record: logging.LogRecord, message_dict: Dict[str, Any]):
        super().add_fields(log_record, record, message_dict)
        
        # Add standard fields
        log_record['timestamp'] = datetime.utcnow().isoformat() + 'Z'
        log_record['level'] = record.levelname
        log_record['logger'] = record.name
        log_record['service'] = 'vehicle-prediction-api'
        log_record['environment'] = os.getenv('ENVIRONMENT', 'production')
        log_record['version'] = os.getenv('APP_VERSION', '1.0.0')
        
        # Add correlation ID for request tracing
        if hasattr(record, 'correlation_id'):
            log_record['correlation_id'] = record.correlation_id
            
        # Add request context if available
        if hasattr(record, 'request_id'):
            log_record['request_id'] = record.request_id
        if hasattr(record, 'user_id'):
            log_record['user_id'] = record.user_id
        if hasattr(record, 'session_id'):
            log_record['session_id'] = record.session_id
            
        # Add API-specific fields
        if hasattr(record, 'api_endpoint'):
            log_record['api_endpoint'] = record.api_endpoint
        if hasattr(record, 'http_method'):
            log_record['http_method'] = record.http_method
        if hasattr(record, 'http_status'):
            log_record['http_status'] = record.http_status
        if hasattr(record, 'response_time'):
            log_record['response_time'] = record.response_time
            
        # Add ML-specific fields
        if hasattr(record, 'prediction_model'):
            log_record['prediction_model'] = record.prediction_model
        if hasattr(record, 'prediction_accuracy'):
            log_record['prediction_accuracy'] = record.prediction_accuracy
        if hasattr(record, 'prediction_confidence'):
            log_record['prediction_confidence'] = record.prediction_confidence
            
        # Add error context
        if hasattr(record, 'error_type'):
            log_record['error_type'] = record.error_type
        if hasattr(record, 'error_code'):
            log_record['error_code'] = record.error_code
        if hasattr(record, 'stack_trace'):
            log_record['stack_trace'] = record.stack_trace

def setup_logging():
    """Configure structured logging for the application"""
    
    # Root logger configuration
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    
    # Remove default handlers
    for handler in root_logger.handlers[:]:
        root_logger.removeHandler(handler)
    
    # Console handler with JSON formatting
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO)
    
    # JSON formatter
    json_formatter = VehiclePredictionFormatter(
        '%(timestamp)s %(level)s %(logger)s %(message)s'
    )
    console_handler.setFormatter(json_formatter)
    
    # Add correlation ID filter
    correlation_filter = CorrelationIdFilter()
    console_handler.addFilter(correlation_filter)
    
    root_logger.addHandler(console_handler)
    
    # File handler for application logs (optional)
    if os.getenv('LOG_TO_FILE', 'false').lower() == 'true':
        file_handler = logging.FileHandler('/var/log/vehicle-prediction/app.log')
        file_handler.setLevel(logging.INFO)
        file_handler.setFormatter(json_formatter)
        file_handler.addFilter(correlation_filter)
        root_logger.addHandler(file_handler)
    
    # Configure specific loggers
    
    # FastAPI access logs
    uvicorn_access = logging.getLogger("uvicorn.access")
    uvicorn_access.setLevel(logging.INFO)
    
    # Database logs
    sqlalchemy_logger = logging.getLogger("sqlalchemy.engine")
    sqlalchemy_logger.setLevel(logging.WARNING)
    
    # Redis logs
    redis_logger = logging.getLogger("redis")
    redis_logger.setLevel(logging.WARNING)
    
    return root_logger

class ApplicationLogger:
    """Application-specific logger with convenience methods"""
    
    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        
    def log_request_start(self, request_id: str, method: str, endpoint: str, 
                         user_id: Optional[str] = None, correlation_id: Optional[str] = None):
        """Log API request start"""
        extra = {
            'request_id': request_id,
            'api_endpoint': endpoint,
            'http_method': method,
            'correlation_id': correlation_id or str(uuid.uuid4()),
            'user_id': user_id,
            'event_type': 'request_start'
        }
        self.logger.info(f"API request started: {method} {endpoint}", extra=extra)
        
    def log_request_end(self, request_id: str, status_code: int, response_time: float,
                       correlation_id: Optional[str] = None):
        """Log API request completion"""
        extra = {
            'request_id': request_id,
            'http_status': status_code,
            'response_time': response_time,
            'correlation_id': correlation_id,
            'event_type': 'request_end'
        }
        level = logging.INFO if status_code < 400 else logging.ERROR
        self.logger.log(level, f"API request completed: {status_code} in {response_time:.3f}s", extra=extra)
        
    def log_prediction_request(self, request_id: str, model_name: str, vehicle_data: Dict[str, Any],
                              correlation_id: Optional[str] = None):
        """Log ML prediction request"""
        extra = {
            'request_id': request_id,
            'prediction_model': model_name,
            'correlation_id': correlation_id,
            'event_type': 'prediction_request',
            'vehicle_make': vehicle_data.get('make'),
            'vehicle_model': vehicle_data.get('model'),
            'vehicle_year': vehicle_data.get('year')
        }
        self.logger.info(f"Prediction request for {model_name}", extra=extra)
        
    def log_prediction_result(self, request_id: str, model_name: str, predicted_price: float,
                             confidence: float, processing_time: float, correlation_id: Optional[str] = None):
        """Log ML prediction result"""
        extra = {
            'request_id': request_id,
            'prediction_model': model_name,
            'predicted_price': predicted_price,
            'prediction_confidence': confidence,
            'processing_time': processing_time,
            'correlation_id': correlation_id,
            'event_type': 'prediction_result'
        }
        self.logger.info(f"Prediction completed: ${predicted_price:.2f} (confidence: {confidence:.2f})", extra=extra)
        
    def log_model_performance(self, model_name: str, accuracy: float, mae: float, rmse: float):
        """Log model performance metrics"""
        extra = {
            'prediction_model': model_name,
            'prediction_accuracy': accuracy,
            'mean_absolute_error': mae,
            'root_mean_square_error': rmse,
            'event_type': 'model_performance'
        }
        self.logger.info(f"Model performance: {model_name} accuracy={accuracy:.3f}", extra=extra)
        
    def log_database_operation(self, operation: str, table: str, duration: float, 
                              record_count: Optional[int] = None, correlation_id: Optional[str] = None):
        """Log database operations"""
        extra = {
            'database_operation': operation,
            'database_table': table,
            'operation_duration': duration,
            'correlation_id': correlation_id,
            'event_type': 'database_operation'
        }
        if record_count is not None:
            extra['record_count'] = record_count
        self.logger.info(f"Database {operation} on {table} completed in {duration:.3f}s", extra=extra)
        
    def log_cache_operation(self, operation: str, key: str, hit: bool = None, 
                           duration: float = None, correlation_id: Optional[str] = None):
        """Log cache operations"""
        extra = {
            'cache_operation': operation,
            'cache_key': key,
            'correlation_id': correlation_id,
            'event_type': 'cache_operation'
        }
        if hit is not None:
            extra['cache_hit'] = hit
        if duration is not None:
            extra['operation_duration'] = duration
            
        message = f"Cache {operation}: {key}"
        if hit is not None:
            message += f" ({'HIT' if hit else 'MISS'})"
        self.logger.info(message, extra=extra)
        
    def log_error(self, error: Exception, context: Optional[Dict[str, Any]] = None,
                 correlation_id: Optional[str] = None):
        """Log application errors with context"""
        extra = {
            'error_type': type(error).__name__,
            'error_message': str(error),
            'correlation_id': correlation_id,
            'event_type': 'application_error'
        }
        
        if context:
            extra.update(context)
            
        # Add stack trace for debugging
        import traceback
        extra['stack_trace'] = traceback.format_exc()
        
        self.logger.error(f"Application error: {type(error).__name__}: {str(error)}", extra=extra)
        
    def log_security_event(self, event_type: str, details: Dict[str, Any], 
                          user_id: Optional[str] = None, correlation_id: Optional[str] = None):
        """Log security-related events"""
        extra = {
            'security_event_type': event_type,
            'user_id': user_id,
            'correlation_id': correlation_id,
            'event_type': 'security_event'
        }
        extra.update(details)
        
        self.logger.warning(f"Security event: {event_type}", extra=extra)

# Usage example for FastAPI application
"""
from app.logging_config import setup_logging, ApplicationLogger

# Setup logging at application startup
setup_logging()

# Create logger instance
app_logger = ApplicationLogger("vehicle_prediction_api")

# In your FastAPI endpoints:
@app.post("/predict")
async def predict_price(request: PredictionRequest):
    request_id = str(uuid.uuid4())
    correlation_id = str(uuid.uuid4())
    start_time = time.time()
    
    # Log request start
    app_logger.log_request_start(
        request_id=request_id,
        method="POST",
        endpoint="/predict",
        correlation_id=correlation_id
    )
    
    try:
        # Log prediction request
        app_logger.log_prediction_request(
            request_id=request_id,
            model_name="default_model",
            vehicle_data=request.dict(),
            correlation_id=correlation_id
        )
        
        # Perform prediction
        result = await prediction_service.predict(request)
        
        # Log prediction result
        app_logger.log_prediction_result(
            request_id=request_id,
            model_name="default_model",
            predicted_price=result.predicted_price,
            confidence=result.confidence,
            processing_time=time.time() - start_time,
            correlation_id=correlation_id
        )
        
        # Log request completion
        app_logger.log_request_end(
            request_id=request_id,
            status_code=200,
            response_time=time.time() - start_time,
            correlation_id=correlation_id
        )
        
        return result
        
    except Exception as e:
        # Log error
        app_logger.log_error(
            error=e,
            context={"request_id": request_id, "endpoint": "/predict"},
            correlation_id=correlation_id
        )
        
        # Log failed request
        app_logger.log_request_end(
            request_id=request_id,
            status_code=500,
            response_time=time.time() - start_time,
            correlation_id=correlation_id
        )
        
        raise
"""
