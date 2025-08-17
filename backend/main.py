"""
VoIP System Main Application
"""
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import structlog
import uvicorn
import asyncio

from backend.config.settings import settings
from backend.core.database import DatabaseManager
from backend.core.sip import sip_server
from backend.core.call_manager import CallManager
from backend.apps.accounts.routers import router as accounts_router
from backend.apps.devices.routers import router as devices_router
from backend.apps.calls.routers import router as calls_router
from backend.apps.billing.routers import router as billing_router


# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Global call manager instance
call_manager = CallManager(sip_server)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    logger.info("Starting VoIP System application", version=settings.APP_VERSION)
    
    # Check database connection
    if not DatabaseManager.check_connection():
        logger.error("Database connection failed")
        raise RuntimeError("Database connection failed")
    
    # Check Redis connection
    if not DatabaseManager.check_redis_connection():
        logger.error("Redis connection failed")
        raise RuntimeError("Redis connection failed")
    
    # Create database tables
    try:
        DatabaseManager.create_tables()
        logger.info("Database initialization completed")
    except Exception as e:
        logger.error("Database initialization failed", error=str(e))
        raise
    
    # Start call manager (includes SIP server)
    try:
        await call_manager.start()
        logger.info("Call manager started successfully")
    except Exception as e:
        logger.error("Failed to start call manager", error=str(e))
        raise
    
    logger.info("Application startup completed")
    yield
    
    # Shutdown
    logger.info("Shutting down VoIP System application")
    
    # Stop call manager
    try:
        await call_manager.stop()
        logger.info("Call manager stopped")
    except Exception as e:
        logger.error("Error stopping call manager", error=str(e))
    
    logger.info("Application shutdown completed")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    description="A modern VoIP system inspired by VOS3000",
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
    lifespan=lifespan
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
    allow_methods=settings.CORS_ALLOW_METHODS,
    allow_headers=settings.CORS_ALLOW_HEADERS,
)

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"] if settings.DEBUG else ["localhost", "127.0.0.1"]
)


# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(
        "Unhandled exception occurred",
        path=request.url.path,
        method=request.method,
        error=str(exc),
        exc_info=True
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


# Health check endpoint
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    db_status = DatabaseManager.check_connection()
    redis_status = DatabaseManager.check_redis_connection()
    sip_status = sip_server.running
    
    return {
        "status": "healthy" if db_status and redis_status and sip_status else "unhealthy",
        "database": "connected" if db_status else "disconnected",
        "redis": "connected" if redis_status else "disconnected",
        "sip_server": "running" if sip_status else "stopped",
        "version": settings.APP_VERSION,
        "active_calls": len(call_manager.active_calls),
        "registrations": len(sip_server.registrations)
    }


# System status endpoint
@app.get("/status")
async def system_status():
    """Detailed system status"""
    return {
        "sip_server": {
            "running": sip_server.running,
            "host": sip_server.host,
            "port": sip_server.port,
            "transport": sip_server.transport,
            "active_transactions": len(sip_server.transactions),
            "active_dialogs": len(sip_server.dialogs),
            "registrations": len(sip_server.registrations)
        },
        "call_manager": {
            "active_calls": len(call_manager.active_calls),
            "call_ids": list(call_manager.active_calls.keys())
        },
        "database": {
            "connected": DatabaseManager.check_connection()
        },
        "redis": {
            "connected": DatabaseManager.check_redis_connection()
        }
    }


# API Routes
app.include_router(
    accounts_router,
    prefix="/api/v1/accounts",
    tags=["accounts"]
)

app.include_router(
    devices_router,
    prefix="/api/v1/devices",
    tags=["devices"]
)

app.include_router(
    calls_router,
    prefix="/api/v1/calls",
    tags=["calls"]
)

app.include_router(
    billing_router,
    prefix="/api/v1/billing",
    tags=["billing"]
)


# Root endpoint
@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": f"Welcome to {settings.APP_NAME}",
        "version": settings.APP_VERSION,
        "docs": "/docs",
        "health": "/health",
        "status": "/status",
        "sip_server": {
            "host": sip_server.host,
            "port": sip_server.port,
            "transport": sip_server.transport
        }
    }


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )