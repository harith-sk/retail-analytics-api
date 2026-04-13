import time
import threading
from starlette.middleware.base import BaseHTTPMiddleware
from fastapi import Request
from fastapi.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)

class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, max_requests: int = 50, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        # Stores IP -> [timestamp1, timestamp2, ...]
        self.clients = {}
        # Protects our dictionary from concurrency data corruption
        self.lock = threading.Lock()

    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "unknown"
        
        # Don't rate limit documentation or health check
        if request.url.path in ["/docs", "/openapi.json", "/health"]:
            return await call_next(request)

        current_time = time.time()
        
        with self.lock:
            # Initialize bucket if new client
            if client_ip not in self.clients:
                self.clients[client_ip] = []
            
            # Remove timestamps older than our sliding window
            self.clients[client_ip] = [
                t for t in self.clients[client_ip] 
                if current_time - t < self.window_seconds
            ]
            
            # Check if bucket is full
            if len(self.clients[client_ip]) >= self.max_requests:
                logger.warning(f"Rate limit exceeded for IP: {client_ip} (Blocked)")
                return JSONResponse(
                    status_code=429,
                    content={"error": "Too Many Requests. Please wait before trying again."}
                )
                
            # Log legitimate request
            self.clients[client_ip].append(current_time)

        # Pass to the next middleware or route
        response = await call_next(request)
        return response
