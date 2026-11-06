"""
HealthSphere 2.0 - Main Application Entry Point
FastAPI application factory with lifespan management.
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from sqlalchemy.exc import IntegrityError
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import structlog

from app.core.config import get_settings
from app.core.database import init_database, close_database, get_db_manager
from app.core.logging import configure_logging, get_logger
from app.services import start_notification_scheduler, stop_notification_scheduler

# Rate limiter (created in create_app to respect settings)
limiter = None

# Setup logging
configure_logging(get_settings())
logger = get_logger(__name__)

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager for startup/shutdown."""
    # Startup
    logger.info("Starting HealthSphere 2.0 application", version=settings.APP_VERSION, environment=settings.ENVIRONMENT)

    try:
        await init_database()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error("Failed to initialize database", error=str(e))
        raise

    # Initialize notification scheduler
    await start_notification_scheduler()


    yield

    # Shutdown
    logger.info("Shutting down HealthSphere 2.0 application")
    await stop_notification_scheduler()
    await close_database()
    logger.info("Database connections closed")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    global limiter
    # Create limiter with current settings (respects RATE_LIMIT_ENABLED)
    limiter = Limiter(key_func=get_remote_address, enabled=settings.RATE_LIMIT_ENABLED)

    app = FastAPI(
        title=settings.APP_NAME,
        version=settings.APP_VERSION,
        description="HealthSphere 2.0 - Healthcare Management Platform API",
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        openapi_url="/openapi.json" if settings.DEBUG else None,
        lifespan=lifespan,
        redirect_slashes=False,
    )

    # Rate limiter
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    # CORS Middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=settings.CORS_ALLOW_CREDENTIALS,
        allow_methods=settings.CORS_ALLOW_METHODS,
        allow_headers=settings.CORS_ALLOW_HEADERS,
    )

    # Request ID Middleware
    @app.middleware("http")
    async def add_request_id(request: Request, call_next):
        """Add request ID to all responses for tracing."""
        import uuid
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    # Security Headers Middleware
    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        """Add security headers to all responses."""
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["X-XSS-Protection"] = "1; mode=block"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        if not settings.DEBUG:
            response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        return response

    # Exception Handlers
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(request: Request, exc: RequestValidationError):
        """Handle validation errors with detailed response."""
        logger.warning("Validation error", path=request.url.path, errors=exc.errors(), request_id=request.state.request_id)

        # Convert errors to JSON-serializable format
        def serialize_error(err):
            """Recursively convert error to JSON-serializable format."""
            if isinstance(err, dict):
                return {k: serialize_error(v) for k, v in err.items()}
            elif isinstance(err, (list, tuple)):
                return [serialize_error(item) for item in err]
            elif isinstance(err, (ValueError, TypeError, Exception)):
                return str(err)
            else:
                return err

        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            content={
                "detail": "Validation error",
                "errors": serialize_error(exc.errors()),
                "request_id": getattr(request.state, "request_id", "unknown"),
            },
            headers={"Content-Type": "application/json"},
        )

    @app.exception_handler(IntegrityError)
    async def integrity_exception_handler(request: Request, exc: IntegrityError):
        """Handle database integrity errors."""
        logger.error("Database integrity error", path=request.url.path, error=str(exc), request_id=getattr(request.state, "request_id", "unknown"))
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT,
            content={
                "detail": "Data conflict - resource already exists or violates constraints",
                "request_id": getattr(request.state, "request_id", "unknown"),
            },
            headers={"Content-Type": "application/json"},
        )

    @app.exception_handler(Exception)
    async def general_exception_handler(request: Request, exc: Exception):
        """Handle unexpected errors."""
        logger.error("Unhandled exception", path=request.url.path, error=str(exc), exc_info=True, request_id=getattr(request.state, "request_id", "unknown"))
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content={
                "detail": "Internal server error" if not settings.DEBUG else str(exc),
                "request_id": getattr(request.state, "request_id", "unknown"),
            },
            headers={"Content-Type": "application/json"},
        )

    # Health Check Endpoints
    @app.get("/health", tags=["Health"])
    async def health_check(request: Request):
        """Basic health check endpoint."""
        db_manager = get_db_manager()
        db_healthy = await db_manager.health_check()

        health_status = {
            "status": "healthy" if db_healthy else "degraded",
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
            "database": "connected" if db_healthy else "disconnected",
        }

        return JSONResponse(
            content=health_status,
            status_code=status.HTTP_200_OK if db_healthy else status.HTTP_503_SERVICE_UNAVAILABLE,
        )

    @app.get("/health/ready", tags=["Health"])
    async def readiness_check(request: Request):
        """Readiness check for Kubernetes/load balancers."""
        db_manager = get_db_manager()
        db_healthy = await db_manager.health_check()

        if not db_healthy:
            return JSONResponse(
                content={"status": "not ready", "database": "disconnected"},
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            )

        return JSONResponse(content={"status": "ready"})

    @app.get("/health/live", tags=["Health"])
    async def liveness_check(request: Request):
        """Liveness check for Kubernetes."""
        return JSONResponse(content={"status": "alive"})

    # Include API routers
    from app.api.v1 import auth, user, family, medical, medication, document, symptom, wellness, appointment, emergency, notification, audit

    app.include_router(auth.router, prefix=f"{settings.API_PREFIX}/v1/auth", tags=["Authentication"])
    app.include_router(user.router, prefix=f"{settings.API_PREFIX}/v1/users", tags=["Users"])
    app.include_router(family.router, prefix=f"{settings.API_PREFIX}/v1/family", tags=["Family"])
    app.include_router(medical.router, prefix=f"{settings.API_PREFIX}/v1/medical", tags=["Medical Records"])
    # Include medication static router FIRST to avoid route conflicts with parameterized routes
    app.include_router(medication.static_router, prefix=f"{settings.API_PREFIX}/v1", tags=["Medications"])
    app.include_router(medication.router, prefix=f"{settings.API_PREFIX}/v1", tags=["Medications"])
    app.include_router(document.router, prefix=f"{settings.API_PREFIX}/v1/documents", tags=["Documents"])
    app.include_router(symptom.router, prefix=f"{settings.API_PREFIX}/v1/symptoms", tags=["Symptom Assessment"])
    app.include_router(wellness.router, prefix=f"{settings.API_PREFIX}/v1/wellness", tags=["Wellness Tracking"])
    app.include_router(appointment.router, prefix=f"{settings.API_PREFIX}/v1", tags=["Appointments"])
    app.include_router(emergency.router, prefix=f"{settings.API_PREFIX}/v1/emergency", tags=["Emergency"])
    app.include_router(notification.router, prefix=f"{settings.API_PREFIX}/v1/notifications", tags=["Notifications"])
    app.include_router(audit.router, prefix=f"{settings.API_PREFIX}/v1/audit", tags=["Audit & Compliance"])

    # Root endpoint
    @app.get("/", tags=["Root"])
    async def root():
        """Root endpoint with API information."""
        return {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "description": "HealthSphere 2.0 - Healthcare Management Platform API",
            "docs_url": "/docs" if settings.DEBUG else None,
            "health_check": "/health",
        }

    return app


# Create the application instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_config=None,  # Use structlog instead
    )