"""
Audit Log model with tamper-evident hash chaining
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, JSON
from datetime import datetime
import hashlib
import json

from app.database import Base


class AuditLog(Base):
    """
    Tamper-evident audit log with hash chaining
    Each log entry includes a hash of the previous entry to detect tampering
    """
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    
    # Action details
    action = Column(String(100), nullable=False)  # login, logout, profile_update, resume_upload, etc.
    action_category = Column(String(50), nullable=False)  # auth, profile, resume, admin
    description = Column(Text, nullable=True)
    
    # Actor information
    user_id = Column(Integer, nullable=True)  # Can be null for system actions
    user_email = Column(String(255), nullable=True)
    user_role = Column(String(50), nullable=True)
    
    # Request metadata
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    request_method = Column(String(10), nullable=True)
    request_path = Column(String(500), nullable=True)
    
    # Additional data (JSON for flexibility)
    extra_data = Column(JSON, nullable=True)
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Hash chaining for tamper evidence
    previous_hash = Column(String(64), nullable=True)  # Hash of previous log entry
    current_hash = Column(String(64), nullable=False)  # Hash of this entry

    def __repr__(self):
        return f"<AuditLog {self.action} by user {self.user_id}>"
    
    @staticmethod
    def compute_hash(log_data: dict, previous_hash: str = None) -> str:
        """
        Compute SHA-256 hash for the log entry
        Includes previous hash for chain integrity
        """
        data_string = json.dumps(log_data, sort_keys=True, default=str)
        if previous_hash:
            data_string = previous_hash + data_string
        return hashlib.sha256(data_string.encode()).hexdigest()
    
    @staticmethod
    def verify_chain(logs: list) -> bool:
        """
        Verify the integrity of the audit log chain
        Returns True if chain is intact, False if tampering detected
        """
        for i, log in enumerate(logs):
            # Reconstruct the expected hash
            log_data = {
                "action": log.action,
                "action_category": log.action_category,
                "user_id": log.user_id,
                "ip_address": log.ip_address,
                "created_at": log.created_at.isoformat() if log.created_at else None,
            }
            
            expected_hash = AuditLog.compute_hash(log_data, log.previous_hash)
            if expected_hash != log.current_hash:
                return False
        
        return True
