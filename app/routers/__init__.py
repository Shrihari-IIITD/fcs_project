"""
Routers package - exports all API routers
"""
from app.routers.auth import router as auth_router, require_auth, require_admin, get_current_user
from app.routers.profile import router as profile_router
from app.routers.resume import router as resume_router
from app.routers.admin import router as admin_router

__all__ = [
    "auth_router",
    "profile_router",
    "resume_router",
    "admin_router",
    "require_auth",
    "require_admin",
    "get_current_user",
]
