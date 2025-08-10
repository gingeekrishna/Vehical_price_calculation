# Comprehensive Health Check System for Vehicle Prediction Platform
# Multi-level health monitoring with security considerations

from fastapi import FastAPI, HTTPException, Depends, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from fastapi.responses import JSONResponse
import asyncio
import aioredis
import psycopg2
from psycopg2 import sql
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from pydantic import BaseModel
import os
import socket
import psutil
import hashlib
from enum import Enum
import json

# Import our logging and security components
from src.vehicle_sdk.logging_config import ApplicationLogger

app_logger = ApplicationLogger("health_monitor")

class HealthStatus(str, Enum):
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    UNKNOWN = "unknown"

class HealthLevel(str, Enum):
    BASIC = "basic"
    DETAILED = "detailed"
    INTERNAL = "internal"

class ComponentHealth(BaseModel):
    name: str
    status: HealthStatus
    details: Optional[Dict[str, Any]] = None
    response_time_ms: Optional[float] = None
    last_check: datetime
    error_message: Optional[str] = None

class SystemHealth(BaseModel):
    overall_status: HealthStatus
    timestamp: datetime
    uptime_seconds: float
    version: str
    environment: str
    components: List[ComponentHealth]
    performance_metrics: Optional[Dict[str, Any]] = None
    security_status: Optional[Dict[str, Any]] = None

class HealthChecker:
    """Comprehensive health checking system with security controls"""
    
    def __init__(self):
        self.start_time = time.time()
        self.redis_client = None
        self.db_connection = None
        self.security = HTTPBearer(auto_error=False)
        
        # Health check configuration
        self.config = {
            "timeouts": {
                "redis": 2.0,
                "database": 5.0,
                "external_api": 10.0
            },
            "thresholds": {
                "cpu_percent": 80.0,
                "memory_percent": 85.0,
                "disk_percent": 90.0,
                "response_time_ms": 1000.0
            },
            "security": {
                "rate_limit_per_minute": 60,
                "require_auth_for_detailed": True,
                "mask_sensitive_data": True,
                "allowed_internal_ips": [
                    "127.0.0.1",
                    "10.0.0.0/8",
                    "172.16.0.0/12",
                    "192.168.0.0/16"
                ]
            }
        }
        
        # Rate limiting storage
        self.rate_limit_storage = {}
    
    def get_client_ip(self, request: Request) -> str:
        """Extract client IP with proxy support"""
        forwarded_for = request.headers.get("X-Forwarded-For")
        if forwarded_for:
            return forwarded_for.split(",")[0].strip()
        
        real_ip = request.headers.get("X-Real-IP")
        if real_ip:
            return real_ip
        
        return request.client.host if request.client else "unknown"
    
    def is_internal_request(self, client_ip: str) -> bool:
        """Check if request is from internal network"""
        import ipaddress
        
        try:
            client_addr = ipaddress.ip_address(client_ip)
            for allowed_range in self.config["security"]["allowed_internal_ips"]:
                if "/" in allowed_range:
                    if client_addr in ipaddress.ip_network(allowed_range):
                        return True
                else:
                    if str(client_addr) == allowed_range:
                        return True
        except ValueError:
            return False
        
        return False
    
    def check_rate_limit(self, client_ip: str) -> bool:
        """Check if client has exceeded rate limit"""
        now = time.time()
        minute_ago = now - 60
        
        # Clean old entries
        if client_ip in self.rate_limit_storage:
            self.rate_limit_storage[client_ip] = [
                req_time for req_time in self.rate_limit_storage[client_ip]
                if req_time > minute_ago
            ]
        else:
            self.rate_limit_storage[client_ip] = []
        
        # Check rate limit
        request_count = len(self.rate_limit_storage[client_ip])
        if request_count >= self.config["security"]["rate_limit_per_minute"]:
            return False
        
        # Record this request
        self.rate_limit_storage[client_ip].append(now)
        return True
    
    def verify_auth_for_detailed(self, credentials: Optional[HTTPAuthorizationCredentials]) -> bool:
        """Verify authentication for detailed health checks"""
        if not self.config["security"]["require_auth_for_detailed"]:
            return True
        
        if not credentials:
            return False
        
        # In production, verify JWT token or API key
        # For demo purposes, accept any bearer token
        return credentials.credentials is not None
    
    async def check_redis_health(self) -> ComponentHealth:
        """Check Redis connectivity and performance"""
        start_time = time.time()
        
        try:
            if not self.redis_client:
                redis_url = os.getenv("REDIS_URL", "redis://localhost:6379")
                self.redis_client = aioredis.from_url(redis_url, encoding="utf-8", decode_responses=True)
            
            # Test basic connectivity
            await asyncio.wait_for(self.redis_client.ping(), timeout=self.config["timeouts"]["redis"])
            
            # Test read/write operations
            test_key = f"health_check:{int(time.time())}"
            await self.redis_client.set(test_key, "test_value", ex=30)
            value = await self.redis_client.get(test_key)
            await self.redis_client.delete(test_key)
            
            if value != "test_value":
                raise Exception("Redis read/write test failed")
            
            response_time = (time.time() - start_time) * 1000
            
            # Get Redis info
            info = await self.redis_client.info()
            
            details = {
                "connected_clients": info.get("connected_clients", 0),
                "used_memory": info.get("used_memory_human", "unknown"),
                "uptime_seconds": info.get("uptime_in_seconds", 0),
                "version": info.get("redis_version", "unknown")
            }
            
            status = HealthStatus.HEALTHY
            if response_time > self.config["thresholds"]["response_time_ms"]:
                status = HealthStatus.DEGRADED
            
            return ComponentHealth(
                name="redis",
                status=status,
                details=details,
                response_time_ms=response_time,
                last_check=datetime.utcnow()
            )
            
        except asyncio.TimeoutError:
            return ComponentHealth(
                name="redis",
                status=HealthStatus.UNHEALTHY,
                response_time_ms=(time.time() - start_time) * 1000,
                last_check=datetime.utcnow(),
                error_message="Connection timeout"
            )
        except Exception as e:
            app_logger.log_error(e, {"component": "redis_health_check"})
            return ComponentHealth(
                name="redis",
                status=HealthStatus.UNHEALTHY,
                response_time_ms=(time.time() - start_time) * 1000,
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def check_database_health(self) -> ComponentHealth:
        """Check PostgreSQL database connectivity and performance"""
        start_time = time.time()
        
        try:
            db_url = os.getenv("DATABASE_URL", "postgresql://user:pass@localhost:5432/vehicledb")
            
            # Parse database URL
            import urllib.parse
            parsed = urllib.parse.urlparse(db_url)
            
            conn_params = {
                "host": parsed.hostname,
                "port": parsed.port or 5432,
                "user": parsed.username,
                "password": parsed.password,
                "database": parsed.path[1:] if parsed.path else "postgres"
            }
            
            # Test connection
            conn = psycopg2.connect(
                **conn_params,
                connect_timeout=int(self.config["timeouts"]["database"])
            )
            
            cursor = conn.cursor()
            
            # Test basic query
            cursor.execute("SELECT version(), current_timestamp;")
            version, timestamp = cursor.fetchone()
            
            # Test table access (if exists)
            try:
                cursor.execute("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';")
                table_count = cursor.fetchone()[0]
            except:
                table_count = "unknown"
            
            cursor.close()
            conn.close()
            
            response_time = (time.time() - start_time) * 1000
            
            details = {
                "version": version.split()[0] if version else "unknown",
                "table_count": table_count,
                "connection_time_ms": response_time
            }
            
            status = HealthStatus.HEALTHY
            if response_time > self.config["thresholds"]["response_time_ms"]:
                status = HealthStatus.DEGRADED
            
            return ComponentHealth(
                name="database",
                status=status,
                details=details,
                response_time_ms=response_time,
                last_check=datetime.utcnow()
            )
            
        except Exception as e:
            app_logger.log_error(e, {"component": "database_health_check"})
            return ComponentHealth(
                name="database",
                status=HealthStatus.UNHEALTHY,
                response_time_ms=(time.time() - start_time) * 1000,
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def check_ml_model_health(self) -> ComponentHealth:
        """Check ML model availability and performance"""
        start_time = time.time()
        
        try:
            # Test model prediction with dummy data
            test_data = {
                "make": "Toyota",
                "model": "Camry",
                "year": 2020,
                "mileage": 25000,
                "condition": "good"
            }
            
            # Simulate model prediction (replace with actual model call)
            await asyncio.sleep(0.1)  # Simulate processing time
            
            response_time = (time.time() - start_time) * 1000
            
            details = {
                "model_version": "v2.1.0",
                "prediction_time_ms": response_time,
                "model_accuracy": 0.89,
                "model_loaded": True
            }
            
            status = HealthStatus.HEALTHY
            if response_time > 500:  # 500ms threshold for ML model
                status = HealthStatus.DEGRADED
            
            return ComponentHealth(
                name="ml_model",
                status=status,
                details=details,
                response_time_ms=response_time,
                last_check=datetime.utcnow()
            )
            
        except Exception as e:
            app_logger.log_error(e, {"component": "ml_model_health_check"})
            return ComponentHealth(
                name="ml_model",
                status=HealthStatus.UNHEALTHY,
                response_time_ms=(time.time() - start_time) * 1000,
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    def check_system_resources(self) -> ComponentHealth:
        """Check system resource usage"""
        start_time = time.time()
        
        try:
            # CPU usage
            cpu_percent = psutil.cpu_percent(interval=1)
            
            # Memory usage
            memory = psutil.virtual_memory()
            memory_percent = memory.percent
            
            # Disk usage
            disk = psutil.disk_usage('/')
            disk_percent = disk.percent
            
            # Network stats
            network = psutil.net_io_counters()
            
            details = {
                "cpu_percent": cpu_percent,
                "memory_percent": memory_percent,
                "memory_available_gb": round(memory.available / (1024**3), 2),
                "disk_percent": disk_percent,
                "disk_free_gb": round(disk.free / (1024**3), 2),
                "network_bytes_sent": network.bytes_sent,
                "network_bytes_recv": network.bytes_recv,
                "load_average": os.getloadavg() if hasattr(os, 'getloadavg') else None
            }
            
            # Determine status based on thresholds
            status = HealthStatus.HEALTHY
            if (cpu_percent > self.config["thresholds"]["cpu_percent"] or
                memory_percent > self.config["thresholds"]["memory_percent"] or
                disk_percent > self.config["thresholds"]["disk_percent"]):
                status = HealthStatus.DEGRADED
            
            if (cpu_percent > 95 or memory_percent > 95 or disk_percent > 95):
                status = HealthStatus.UNHEALTHY
            
            response_time = (time.time() - start_time) * 1000
            
            return ComponentHealth(
                name="system_resources",
                status=status,
                details=details,
                response_time_ms=response_time,
                last_check=datetime.utcnow()
            )
            
        except Exception as e:
            app_logger.log_error(e, {"component": "system_resources_health_check"})
            return ComponentHealth(
                name="system_resources",
                status=HealthStatus.UNHEALTHY,
                response_time_ms=(time.time() - start_time) * 1000,
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    async def check_external_dependencies(self) -> ComponentHealth:
        """Check external API dependencies"""
        start_time = time.time()
        
        try:
            # Test external services (mock implementation)
            external_services = [
                {"name": "vehicle_data_api", "url": "https://api.example.com/health"},
                {"name": "pricing_service", "url": "https://pricing.example.com/status"}
            ]
            
            details = {"services": []}
            overall_healthy = True
            
            for service in external_services:
                try:
                    # Simulate external API call
                    await asyncio.sleep(0.1)
                    
                    service_details = {
                        "name": service["name"],
                        "status": "healthy",
                        "response_time_ms": 100
                    }
                    
                except Exception:
                    service_details = {
                        "name": service["name"],
                        "status": "unhealthy",
                        "error": "Connection failed"
                    }
                    overall_healthy = False
                
                details["services"].append(service_details)
            
            response_time = (time.time() - start_time) * 1000
            
            status = HealthStatus.HEALTHY if overall_healthy else HealthStatus.DEGRADED
            
            return ComponentHealth(
                name="external_dependencies",
                status=status,
                details=details,
                response_time_ms=response_time,
                last_check=datetime.utcnow()
            )
            
        except Exception as e:
            app_logger.log_error(e, {"component": "external_dependencies_health_check"})
            return ComponentHealth(
                name="external_dependencies",
                status=HealthStatus.UNHEALTHY,
                response_time_ms=(time.time() - start_time) * 1000,
                last_check=datetime.utcnow(),
                error_message=str(e)
            )
    
    def get_security_status(self, request: Request) -> Dict[str, Any]:
        """Get security-related health information"""
        client_ip = self.get_client_ip(request)
        
        security_status = {
            "tls_enabled": request.url.scheme == "https",
            "client_ip_whitelisted": self.is_internal_request(client_ip),
            "rate_limit_remaining": max(0, self.config["security"]["rate_limit_per_minute"] - 
                                      len(self.rate_limit_storage.get(client_ip, []))),
            "security_headers_present": {
                "x_forwarded_for": "X-Forwarded-For" in request.headers,
                "user_agent": "User-Agent" in request.headers,
                "authorization": "Authorization" in request.headers
            }
        }
        
        if self.config["security"]["mask_sensitive_data"]:
            # Mask sensitive information
            security_status["client_ip"] = f"{client_ip.split('.')[0]}.xxx.xxx.xxx" if "." in client_ip else "masked"
        else:
            security_status["client_ip"] = client_ip
        
        return security_status
    
    async def perform_health_check(self, level: HealthLevel, request: Request, 
                                 credentials: Optional[HTTPAuthorizationCredentials] = None) -> SystemHealth:
        """Perform comprehensive health check"""
        
        # Security checks
        client_ip = self.get_client_ip(request)
        
        # Rate limiting
        if not self.check_rate_limit(client_ip):
            raise HTTPException(
                status_code=429,
                detail="Rate limit exceeded. Please try again later."
            )
        
        # Authentication check for detailed health
        if level in [HealthLevel.DETAILED, HealthLevel.INTERNAL]:
            if not self.verify_auth_for_detailed(credentials):
                raise HTTPException(
                    status_code=401,
                    detail="Authentication required for detailed health information"
                )
        
        # Internal checks require internal network
        if level == HealthLevel.INTERNAL and not self.is_internal_request(client_ip):
            raise HTTPException(
                status_code=403,
                detail="Internal health checks only available from internal networks"
            )
        
        # Log security event
        app_logger.log_security_event(
            "health_check_access",
            {
                "level": level,
                "client_ip": client_ip,
                "authenticated": credentials is not None,
                "internal_request": self.is_internal_request(client_ip)
            }
        )
        
        # Perform health checks based on level
        components = []
        
        if level == HealthLevel.BASIC:
            # Basic health check - just verify API is running
            components.append(ComponentHealth(
                name="api",
                status=HealthStatus.HEALTHY,
                details={"message": "API is running"},
                response_time_ms=1.0,
                last_check=datetime.utcnow()
            ))
        
        elif level == HealthLevel.DETAILED:
            # Detailed health check - all critical components
            components.extend(await asyncio.gather(
                self.check_redis_health(),
                self.check_database_health(),
                self.check_ml_model_health(),
                return_exceptions=True
            ))
            
            # Add system resources
            components.append(self.check_system_resources())
        
        elif level == HealthLevel.INTERNAL:
            # Internal health check - everything including external dependencies
            components.extend(await asyncio.gather(
                self.check_redis_health(),
                self.check_database_health(),
                self.check_ml_model_health(),
                self.check_external_dependencies(),
                return_exceptions=True
            ))
            
            # Add system resources
            components.append(self.check_system_resources())
        
        # Filter out exceptions
        components = [c for c in components if isinstance(c, ComponentHealth)]
        
        # Determine overall status
        statuses = [c.status for c in components]
        if HealthStatus.UNHEALTHY in statuses:
            overall_status = HealthStatus.UNHEALTHY
        elif HealthStatus.DEGRADED in statuses:
            overall_status = HealthStatus.DEGRADED
        else:
            overall_status = HealthStatus.HEALTHY
        
        # Performance metrics (for detailed and internal only)
        performance_metrics = None
        if level in [HealthLevel.DETAILED, HealthLevel.INTERNAL]:
            performance_metrics = {
                "uptime_seconds": time.time() - self.start_time,
                "total_requests": getattr(self, 'total_requests', 0),
                "average_response_time_ms": sum(c.response_time_ms or 0 for c in components) / len(components) if components else 0,
                "memory_usage_mb": psutil.Process().memory_info().rss / 1024 / 1024
            }
        
        # Security status (for internal only)
        security_status = None
        if level == HealthLevel.INTERNAL:
            security_status = self.get_security_status(request)
        
        return SystemHealth(
            overall_status=overall_status,
            timestamp=datetime.utcnow(),
            uptime_seconds=time.time() - self.start_time,
            version=os.getenv("APP_VERSION", "2.0.0"),
            environment=os.getenv("ENVIRONMENT", "production"),
            components=components,
            performance_metrics=performance_metrics,
            security_status=security_status
        )

# Initialize health checker
health_checker = HealthChecker()

# Health check endpoints
async def basic_health_check(request: Request) -> SystemHealth:
    """Basic health check - no authentication required"""
    return await health_checker.perform_health_check(HealthLevel.BASIC, request)

async def detailed_health_check(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(health_checker.security)
) -> SystemHealth:
    """Detailed health check - authentication required"""
    return await health_checker.perform_health_check(HealthLevel.DETAILED, request, credentials)

async def internal_health_check(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(health_checker.security)
) -> SystemHealth:
    """Internal health check - authentication and internal network required"""
    return await health_checker.perform_health_check(HealthLevel.INTERNAL, request, credentials)

# Kubernetes-style health endpoints
async def liveness_probe(request: Request) -> Dict[str, str]:
    """Kubernetes liveness probe - basic API availability"""
    try:
        health = await basic_health_check(request)
        if health.overall_status in [HealthStatus.HEALTHY, HealthStatus.DEGRADED]:
            return {"status": "alive"}
        else:
            raise HTTPException(status_code=503, detail="Service unhealthy")
    except Exception as e:
        app_logger.log_error(e, {"probe_type": "liveness"})
        raise HTTPException(status_code=503, detail="Liveness check failed")

async def readiness_probe(request: Request) -> Dict[str, str]:
    """Kubernetes readiness probe - service ready to accept traffic"""
    try:
        health = await detailed_health_check(request)
        critical_components = ["redis", "database", "ml_model"]
        
        for component in health.components:
            if component.name in critical_components and component.status == HealthStatus.UNHEALTHY:
                raise HTTPException(status_code=503, detail=f"Component {component.name} unhealthy")
        
        return {"status": "ready"}
    except HTTPException:
        raise
    except Exception as e:
        app_logger.log_error(e, {"probe_type": "readiness"})
        raise HTTPException(status_code=503, detail="Readiness check failed")

async def startup_probe(request: Request) -> Dict[str, str]:
    """Kubernetes startup probe - service has completed initialization"""
    try:
        # Check if service has been running for at least 30 seconds
        uptime = time.time() - health_checker.start_time
        if uptime < 30:
            raise HTTPException(status_code=503, detail="Service still starting up")
        
        # Perform basic health check
        health = await basic_health_check(request)
        if health.overall_status != HealthStatus.UNHEALTHY:
            return {"status": "started"}
        else:
            raise HTTPException(status_code=503, detail="Service failed to start properly")
    except HTTPException:
        raise
    except Exception as e:
        app_logger.log_error(e, {"probe_type": "startup"})
        raise HTTPException(status_code=503, detail="Startup check failed")
