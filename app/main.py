"""
Secure Job Search & Professional Networking Platform
Main FastAPI Application

Milestone 2 Features:
- Secure user registration with password hashing (bcrypt)
- Email and mobile OTP verification
- User profile management with privacy controls
- Secure resume upload with AES-256 encryption
- Basic admin dashboard with RBAC
- Tamper-evident audit logging with hash chaining
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import logging
import os

from app.config import settings
from app.database import init_db, engine
from app.routers import auth_router, profile_router, resume_router, admin_router


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan events
    """
    # Startup
    logger.info("Starting Secure Job Search Platform...")
    
    # Initialize database tables
    init_db()
    logger.info("Database initialized")
    
    # Create upload directory
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
    logger.info(f"Upload directory ready: {settings.UPLOAD_DIR}")
    
    yield
    
    # Shutdown
    logger.info("Shutting down Secure Job Search Platform...")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
    Secure Job Search & Professional Networking Platform API
    
    ## Features
    - **Secure Authentication**: bcrypt password hashing, JWT tokens, OTP verification
    - **User Profiles**: Professional profiles with field-level privacy controls
    - **Resume Management**: AES-256 encrypted storage, strict access control
    - **Admin Dashboard**: User management, role-based access control, audit logs
    
    ## Security
    - All passwords hashed with bcrypt (includes automatic salting)
    - Resumes encrypted at rest using AES-256
    - Tamper-evident audit logs with SHA-256 hash chaining
    - Rate limiting on authentication endpoints
    - Account lockout after failed login attempts
    """,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)


# ============= Middleware =============

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Trusted host middleware (security)
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"]  # Configure for production
)


# Security headers middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    """Add security headers to all responses"""
    response = await call_next(request)
    
    # Security headers
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
    
    # CSP: Allow Swagger UI CDN for /docs and /redoc pages
    if request.url.path in ["/docs", "/redoc", "/openapi.json"]:
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "img-src 'self' https://fastapi.tiangolo.com data:; "
            "font-src 'self' https://cdn.jsdelivr.net"
        )
    else:
        response.headers["Content-Security-Policy"] = "default-src 'self'"
    
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    
    return response


# ============= Exception Handlers =============

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Global exception handler for unhandled errors"""
    logger.error(f"Unhandled error: {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "detail": "An internal server error occurred",
            "error_type": type(exc).__name__
        }
    )


# ============= Include Routers =============

app.include_router(auth_router, prefix="/api/v1")
app.include_router(profile_router, prefix="/api/v1")
app.include_router(resume_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")


# ============= Root Endpoints =============

@app.get("/")
async def root():
    """Root endpoint - API status"""
    return {
        "message": "Secure Job Search Platform API",
        "version": settings.APP_VERSION,
        "status": "running",
        "docs": "/docs"
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


@app.get("/api/v1")
async def api_info():
    """API version info"""
    return {
        "api_version": "v1",
        "endpoints": {
            "auth": "/api/v1/auth",
            "profile": "/api/v1/profile",
            "resume": "/api/v1/resume",
            "admin": "/api/v1/admin"
        }
    }


# ============= Run Application =============

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
