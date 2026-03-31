"""
Admin Router - Admin dashboard for user management and audit logs
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from typing import Optional
from datetime import datetime, timedelta

from app.database import get_db
from app.models.user import User, UserRole
from app.models.profile import Profile
from app.models.resume import Resume
from app.models.audit_log import AuditLog
from app.schemas.user import UserResponse, UserListResponse
from app.routers.auth import require_auth, require_admin
from app.utils.audit import AuditLogger

router = APIRouter(prefix="/admin", tags=["Admin Dashboard"])


# ============= Dashboard Statistics =============

@router.get("/dashboard")
async def get_dashboard_stats(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Get dashboard statistics for admin overview
    """
    # User statistics
    total_users = db.query(func.count(User.id)).scalar()
    active_users = db.query(func.count(User.id)).filter(User.is_active == True).scalar()
    verified_users = db.query(func.count(User.id)).filter(User.is_verified == True).scalar()
    
    # User role breakdown
    regular_users = db.query(func.count(User.id)).filter(User.role == UserRole.USER).scalar()
    recruiters = db.query(func.count(User.id)).filter(User.role == UserRole.RECRUITER).scalar()
    admins = db.query(func.count(User.id)).filter(User.role == UserRole.ADMIN).scalar()
    
    # Profile statistics
    total_profiles = db.query(func.count(Profile.id)).scalar()
    
    # Resume statistics
    total_resumes = db.query(func.count(Resume.id)).filter(Resume.is_active == True).scalar()
    
    # Recent registrations (last 7 days)
    week_ago = datetime.utcnow() - timedelta(days=7)
    recent_registrations = db.query(func.count(User.id)).filter(
        User.created_at >= week_ago
    ).scalar()
    
    # Recent logins (last 24 hours)
    day_ago = datetime.utcnow() - timedelta(hours=24)
    recent_logins = db.query(func.count(User.id)).filter(
        User.last_login >= day_ago
    ).scalar()
    
    return {
        "users": {
            "total": total_users,
            "active": active_users,
            "verified": verified_users,
            "recent_registrations": recent_registrations,
            "recent_logins": recent_logins
        },
        "roles": {
            "regular_users": regular_users,
            "recruiters": recruiters,
            "admins": admins
        },
        "content": {
            "total_profiles": total_profiles,
            "total_resumes": total_resumes
        }
    }


# ============= User Management =============

@router.get("/users", response_model=UserListResponse)
async def list_users(
    request: Request,
    page: int = Query(1, ge=1),
    per_page: int = Query(20, ge=1, le=100),
    search: Optional[str] = None,
    role: Optional[str] = None,
    is_active: Optional[bool] = None,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    List all users with filtering and pagination
    """
    query = db.query(User)
    
    # Apply filters
    if search:
        search_term = f"%{search}%"
        query = query.filter(
            (User.email.ilike(search_term)) |
            (User.phone.ilike(search_term))
        )
    
    if role:
        try:
            role_enum = UserRole(role)
            query = query.filter(User.role == role_enum)
        except ValueError:
            pass
    
    if is_active is not None:
        query = query.filter(User.is_active == is_active)
    
    # Get total count
    total = query.count()
    
    # Paginate
    users = query.order_by(User.created_at.desc()).offset(
        (page - 1) * per_page
    ).limit(per_page).all()
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_ADMIN_USER_VIEW,
        category=AuditLogger.CATEGORY_ADMIN,
        description=f"Admin viewed user list (page {page})",
        user_id=admin.id,
        user_email=admin.email,
        user_role=admin.role.value,
        request=request
    )
    
    return UserListResponse(
        users=[UserResponse.model_validate(u) for u in users],
        total=total,
        page=page,
        per_page=per_page
    )


@router.get("/users/{user_id}", response_model=UserResponse)
async def get_user_details(
    user_id: int,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Get detailed information about a specific user
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_ADMIN_USER_VIEW,
        category=AuditLogger.CATEGORY_ADMIN,
        description=f"Admin viewed user details: {user.email}",
        user_id=admin.id,
        user_email=admin.email,
        user_role=admin.role.value,
        request=request,
        extra_data={"viewed_user_id": user_id}
    )
    
    return user


@router.put("/users/{user_id}/suspend")
async def suspend_user(
    user_id: int,
    request: Request,
    reason: str = "",
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Suspend a user account
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if user.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot suspend your own account"
        )
    
    if user.role == UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot suspend another admin"
        )
    
    user.is_active = False
    db.commit()
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_ADMIN_USER_SUSPEND,
        category=AuditLogger.CATEGORY_ADMIN,
        description=f"Admin suspended user: {user.email}",
        user_id=admin.id,
        user_email=admin.email,
        user_role=admin.role.value,
        request=request,
        extra_data={"suspended_user_id": user_id, "reason": reason}
    )
    
    return {"message": f"User {user.email} has been suspended", "user_id": user_id}


@router.put("/users/{user_id}/activate")
async def activate_user(
    user_id: int,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Activate a suspended user account
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    user.is_active = True
    db.commit()
    
    # Audit log
    AuditLogger.log(
        db=db,
        action="admin_user_activate",
        category=AuditLogger.CATEGORY_ADMIN,
        description=f"Admin activated user: {user.email}",
        user_id=admin.id,
        user_email=admin.email,
        user_role=admin.role.value,
        request=request,
        extra_data={"activated_user_id": user_id}
    )
    
    return {"message": f"User {user.email} has been activated", "user_id": user_id}


@router.delete("/users/{user_id}")
async def delete_user(
    user_id: int,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Delete a user account (soft delete by deactivating)
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    if user.id == admin.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete your own account"
        )
    
    if user.role == UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot delete another admin"
        )
    
    # Soft delete
    user.is_active = False
    user.email = f"deleted_{user.id}_{user.email}"  # Anonymize email
    db.commit()
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_ADMIN_USER_DELETE,
        category=AuditLogger.CATEGORY_ADMIN,
        description=f"Admin deleted user: {user_id}",
        user_id=admin.id,
        user_email=admin.email,
        user_role=admin.role.value,
        request=request,
        extra_data={"deleted_user_id": user_id}
    )
    
    return {"message": "User has been deleted", "user_id": user_id}


@router.put("/users/{user_id}/role")
async def change_user_role(
    user_id: int,
    new_role: str,
    request: Request,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Change a user's role (RBAC)
    """
    user = db.query(User).filter(User.id == user_id).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    try:
        role_enum = UserRole(new_role)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid role. Must be one of: {[r.value for r in UserRole]}"
        )
    
    old_role = user.role.value
    user.role = role_enum
    db.commit()
    
    # Audit log
    AuditLogger.log(
        db=db,
        action="admin_role_change",
        category=AuditLogger.CATEGORY_ADMIN,
        description=f"Admin changed user role: {user.email} from {old_role} to {new_role}",
        user_id=admin.id,
        user_email=admin.email,
        user_role=admin.role.value,
        request=request,
        extra_data={"target_user_id": user_id, "old_role": old_role, "new_role": new_role}
    )
    
    return {
        "message": f"User role changed from {old_role} to {new_role}",
        "user_id": user_id,
        "new_role": new_role
    }


# ============= Audit Logs =============

@router.get("/audit-logs")
async def get_audit_logs(
    request: Request,
    page: int = Query(1, ge=1),
    per_page: int = Query(50, ge=1, le=200),
    category: Optional[str] = None,
    action: Optional[str] = None,
    user_id: Optional[int] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Get audit logs with filtering
    """
    query = db.query(AuditLog)
    
    # Apply filters
    if category:
        query = query.filter(AuditLog.action_category == category)
    
    if action:
        query = query.filter(AuditLog.action == action)
    
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    
    if start_date:
        query = query.filter(AuditLog.created_at >= start_date)
    
    if end_date:
        query = query.filter(AuditLog.created_at <= end_date)
    
    # Get total count
    total = query.count()
    
    # Paginate
    logs = query.order_by(AuditLog.created_at.desc()).offset(
        (page - 1) * per_page
    ).limit(per_page).all()
    
    return {
        "logs": [
            {
                "id": log.id,
                "action": log.action,
                "category": log.action_category,
                "description": log.description,
                "user_id": log.user_id,
                "user_email": log.user_email,
                "ip_address": log.ip_address,
                "created_at": log.created_at,
                "extra_data": log.extra_data
            }
            for log in logs
        ],
        "total": total,
        "page": page,
        "per_page": per_page
    }


@router.get("/audit-logs/verify-integrity")
async def verify_audit_log_integrity(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Verify the integrity of the audit log chain
    Detects any tampering with log entries
    """
    result = AuditLogger.verify_integrity(db)
    
    return {
        "integrity_valid": result["valid"],
        "total_logs": result["total_logs"],
        "message": result["message"],
        "invalid_entries": result.get("invalid_logs", [])
    }


# ============= System Health =============

@router.get("/system/health")
async def system_health(
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Get system health status
    """
    # Test database connectivity
    try:
        db.execute("SELECT 1")
        db_status = "healthy"
    except Exception as e:
        db_status = f"unhealthy: {str(e)}"
    
    return {
        "status": "healthy" if db_status == "healthy" else "degraded",
        "components": {
            "database": db_status,
            "application": "healthy"
        },
        "timestamp": datetime.utcnow()
    }
