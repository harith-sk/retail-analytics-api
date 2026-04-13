from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import logging

# Import routers
from app.api.routes.analytics import router as analytics_router
from app.api.routes.upload import router as upload_router
from app.api.routes.auth import router as auth_router

# Import middleware
from app.middleware.logging_middleware import LoggingMiddleware
from app.middleware.rate_limiter import RateLimitMiddleware

# Import logging setup
from app.core.logging_config import setup_logging

# Setup logging (do this FIRST, before creating app)
setup_logging(log_level="INFO", log_dir="logs")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Retail Analytics API",
    description="Production-ready retail data analytics system with JWT authentication and observability",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add logging middleware (add FIRST - so it wraps everything)
app.add_middleware(LoggingMiddleware)

# Add Rate Limiting (50 requests per minute sliding window)
app.add_middleware(RateLimitMiddleware, max_requests=50, window_seconds=60)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(analytics_router)
app.include_router(upload_router)


@app.on_event("startup")
async def startup_event():
    """Run on application startup"""
    logger.info("Application starting up", extra={"version": "1.0.0"})


@app.on_event("shutdown")
async def shutdown_event():
    """Run on application shutdown"""
    logger.info("Application shutting down")

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Graceful degradation: intercepts catastrophic 500 errors to hide stack traces"""
    logger.error(f"Catastrophic failure intercepted: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal Processing Issue. Engineering team has been notified."}
    )


@app.get("/")
def read_root():
    """Root endpoint - API status"""
    logger.debug("Root endpoint accessed")
    return {
        "message": "Retail Analytics API",
        "status": "operational",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat(),
        "docs": "/docs",
        "authentication": "JWT Bearer token required for /analytics endpoints"
    }


@app.get("/health")
def health_check():
    """Health check endpoint for monitoring"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat()
    }