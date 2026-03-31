"""
Secure Audit Logging with hash chaining for tamper evidence
"""
import logging
from datetime import datetime
from typing import Optional
import json
import hashlib

from sqlalchemy.orm import Session
from fastapi import Request

from app.models.audit_log import AuditLog


logger = logging.getLogger(__name__)


class AuditLogger:
    """
    Tamper-evident audit logging system
    Uses SHA-256 hash chaining to detect any modifications to log entries
    """
    
    # Action categories
    CATEGORY_AUTH = "auth"
    CATEGORY_PROFILE = "profile"
    CATEGORY_RESUME = "resume"
    CATEGORY_ADMIN = "admin"
    CATEGORY_JOB = "job"
    CATEGORY_SYSTEM = "system"
    
    # Common actions
    ACTION_LOGIN = "login"
    ACTION_LOGOUT = "logout"
    ACTION_REGISTER = "register"
    ACTION_PASSWORD_RESET = "password_reset"
    ACTION_PROFILE_CREATE = "profile_create"
    ACTION_PROFILE_UPDATE = "profile_update"
    ACTION_RESUME_UPLOAD = "resume_upload"
    ACTION_RESUME_DOWNLOAD = "resume_download"
    ACTION_RESUME_DELETE = "resume_delete"
    ACTION_ADMIN_USER_VIEW = "admin_user_view"
    ACTION_ADMIN_USER_SUSPEND = "admin_user_suspend"
    ACTION_ADMIN_USER_DELETE = "admin_user_delete"
    ACTION_OTP_GENERATED = "otp_generated"
    ACTION_OTP_VERIFIED = "otp_verified"
    
    @staticmethod
    def _get_previous_hash(db: Session) -> Optional[str]:
        """
        Get the hash of the most recent log entry
        """
        last_log = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
        return last_log.current_hash if last_log else None
    
    @staticmethod
    def _compute_hash(log_data: dict, previous_hash: Optional[str] = None) -> str:
        """
        Compute SHA-256 hash for the log entry
        """
        data_string = json.dumps(log_data, sort_keys=True, default=str)
        if previous_hash:
            data_string = previous_hash + data_string
        return hashlib.sha256(data_string.encode()).hexdigest()
    
    @classmethod
    def log(
        cls,
        db: Session,
        action: str,
        category: str,
        description: str = None,
        user_id: int = None,
        user_email: str = None,
        user_role: str = None,
        request: Request = None,
        extra_data: dict = None
    ) -> AuditLog:
        """
        Create a new audit log entry with hash chaining
        """
        # Extract request metadata if available
        ip_address = None
        user_agent = None
        request_method = None
        request_path = None
        
        if request:
            ip_address = request.client.host if request.client else None
            user_agent = request.headers.get("user-agent")
            request_method = request.method
            request_path = str(request.url.path)
        
        # Get previous hash for chain
        previous_hash = cls._get_previous_hash(db)
        
        # Prepare log data for hashing
        created_at = datetime.utcnow()
        log_data = {
            "action": action,
            "action_category": category,
            "user_id": user_id,
            "ip_address": ip_address,
            "created_at": created_at.isoformat(),
        }
        
        # Compute hash
        current_hash = cls._compute_hash(log_data, previous_hash)
        
        # Create log entry
        audit_log = AuditLog(
            action=action,
            action_category=category,
            description=description,
            user_id=user_id,
            user_email=user_email,
            user_role=user_role,
            ip_address=ip_address,
            user_agent=user_agent,
            request_method=request_method,
            request_path=request_path,
            extra_data=extra_data,
            created_at=created_at,
            previous_hash=previous_hash,
            current_hash=current_hash
        )
        
        db.add(audit_log)
        db.commit()
        db.refresh(audit_log)
        
        logger.info(f"Audit log: {action} by user {user_id} - {description}")
        
        return audit_log
    
    @classmethod
    def verify_integrity(cls, db: Session) -> dict:
        """
        Verify the integrity of the entire audit log chain
        Returns verification results
        """
        logs = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
        
        if not logs:
            return {"valid": True, "message": "No logs to verify", "total_logs": 0}
        
        invalid_logs = []
        previous_hash = None
        
        for i, log in enumerate(logs):
            # Verify chain continuity
            if log.previous_hash != previous_hash:
                invalid_logs.append({
                    "id": log.id,
                    "issue": "Chain break - previous hash mismatch",
                    "expected": previous_hash,
                    "found": log.previous_hash
                })
            
            # Verify hash integrity
            log_data = {
                "action": log.action,
                "action_category": log.action_category,
                "user_id": log.user_id,
                "ip_address": log.ip_address,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            expected_hash = cls._compute_hash(log_data, log.previous_hash)
            
            if expected_hash != log.current_hash:
                invalid_logs.append({
                    "id": log.id,
                    "issue": "Hash mismatch - possible tampering",
                    "expected": expected_hash,
                    "found": log.current_hash
                })
            
            previous_hash = log.current_hash
        
        return {
            "valid": len(invalid_logs) == 0,
            "total_logs": len(logs),
            "invalid_logs": invalid_logs,
            "message": "Log chain integrity verified" if len(invalid_logs) == 0 else "Tampering detected!"
        }
    
    @classmethod
    def get_logs_by_user(cls, db: Session, user_id: int, limit: int = 100) -> list:
        """
        Get audit logs for a specific user
        """
        return db.query(AuditLog).filter(
            AuditLog.user_id == user_id
        ).order_by(AuditLog.created_at.desc()).limit(limit).all()
    
    @classmethod
    def get_logs_by_category(cls, db: Session, category: str, limit: int = 100) -> list:
        """
        Get audit logs by category
        """
        return db.query(AuditLog).filter(
            AuditLog.action_category == category
        ).order_by(AuditLog.created_at.desc()).limit(limit).all()


# Create singleton instance
audit_logger = AuditLogger()
