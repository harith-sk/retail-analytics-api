import time
import uuid
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp
import logging

logger = logging.getLogger(__name__)


class LoggingMiddleware(BaseHTTPMiddleware):
    """
    Middleware for logging all HTTP requests and responses
    
    Features:
    - Generates unique correlation ID for each request
    - Logs request details (method, path, headers)
    - Logs response details (status code, duration)
    - Tracks performance (response time)
    """
    
    def __init__(self, app: ASGIApp):
        super().__init__(app)
    
    async def dispatch(self, request: Request, call_next):
        """
        Process each request/response
        
        Flow:
        1. Generate correlation ID
        2. Log incoming request
        3. Process request
        4. Log outgoing response with duration
        """
        # Generate unique correlation ID
        correlation_id = str(uuid.uuid4())
        
        # Add correlation ID to request state (accessible in route handlers)
        request.state.correlation_id = correlation_id
        
        # Get client IP
        client_ip = request.client.host if request.client else "unknown"
        
        # Start timer
        start_time = time.time()
        
        # Log incoming request
        logger.info(
            f"Incoming request: {request.method} {request.url.path}",
            extra={
                "correlation_id": correlation_id,
                "method": request.method,
                "endpoint": request.url.path,
                "ip_address": client_ip,
                "user_agent": request.headers.get("user-agent", "unknown"),
                "query_params": str(request.query_params)
            }
        )
        
        # Process request
        try:
            response = await call_next(request)
            
            # Calculate duration
            duration_ms = round((time.time() - start_time) * 1000, 2)
            
            # Add correlation ID to response headers
            response.headers["X-Correlation-ID"] = correlation_id
            
            # Log response
            log_level = logging.INFO if response.status_code < 400 else logging.WARNING
            logger.log(
                log_level,
                f"Request completed: {request.method} {request.url.path} - {response.status_code}",
                extra={
                    "correlation_id": correlation_id,
                    "method": request.method,
                    "endpoint": request.url.path,
                    "status_code": response.status_code,
                    "duration_ms": duration_ms,
                    "ip_address": client_ip
                }
            )
            
            # Log slow requests (> 1 second)
            if duration_ms > 1000:
                logger.warning(
                    f"Slow request detected: {request.url.path} took {duration_ms}ms",
                    extra={
                        "correlation_id": correlation_id,
                        "endpoint": request.url.path,
                        "duration_ms": duration_ms
                    }
                )
            
            return response
        
        except Exception as e:
            # Calculate duration even for errors
            duration_ms = round((time.time() - start_time) * 1000, 2)
            
            # Log error
            logger.error(
                f"Request failed: {request.method} {request.url.path}",
                exc_info=True,
                extra={
                    "correlation_id": correlation_id,
                    "method": request.method,
                    "endpoint": request.url.path,
                    "duration_ms": duration_ms,
                    "ip_address": client_ip,
                    "error": str(e)
                }
            )
            
            # Re-raise exception to be handled by FastAPI
            raise