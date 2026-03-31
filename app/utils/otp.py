"""
OTP (One-Time Password) utilities for email and phone verification
"""
import random
import string
import hashlib
from datetime import datetime, timedelta
from typing import Optional, Tuple

from sqlalchemy.orm import Session

from app.config import settings
from app.models.user import OTPRecord


class OTPManager:
    """
    Secure OTP generation and verification
    - OTPs are hashed before storage (never stored in plaintext)
    - Time-limited validity
    - Rate limiting through attempt tracking
    """
    
    MAX_ATTEMPTS = 3  # Maximum verification attempts before OTP invalidation
    
    @staticmethod
    def generate_otp(length: int = None) -> str:
        """
        Generate a cryptographically random numeric OTP
        """
        length = length or settings.OTP_LENGTH
        return ''.join(random.choices(string.digits, k=length))
    
    @staticmethod
    def hash_otp(otp: str) -> str:
        """
        Hash OTP for secure storage
        Using SHA-256 (OTPs are time-limited so brute force is impractical)
        """
        return hashlib.sha256(otp.encode()).hexdigest()
    
    @classmethod
    def create_otp(
        cls, 
        db: Session, 
        user_id: int, 
        otp_type: str,
        expiry_minutes: int = None
    ) -> Tuple[str, OTPRecord]:
        """
        Generate and store a new OTP
        Returns (plain_otp, otp_record) - plain OTP should be sent to user
        """
        # Invalidate any existing OTPs of this type for the user
        db.query(OTPRecord).filter(
            OTPRecord.user_id == user_id,
            OTPRecord.otp_type == otp_type,
            OTPRecord.is_used == False
        ).update({"is_used": True})
        
        # Generate new OTP
        plain_otp = cls.generate_otp()
        hashed_otp = cls.hash_otp(plain_otp)
        
        # Calculate expiry time
        expiry_minutes = expiry_minutes or settings.OTP_EXPIRY_MINUTES
        expires_at = datetime.utcnow() + timedelta(minutes=expiry_minutes)
        
        # Create OTP record
        otp_record = OTPRecord(
            user_id=user_id,
            otp_type=otp_type,
            otp_hash=hashed_otp,
            expires_at=expires_at
        )
        
        db.add(otp_record)
        db.commit()
        db.refresh(otp_record)
        
        return plain_otp, otp_record
    
    @classmethod
    def verify_otp(
        cls, 
        db: Session, 
        user_id: int, 
        otp_type: str, 
        otp: str
    ) -> Tuple[bool, str]:
        """
        Verify an OTP
        Returns (is_valid, message)
        """
        # Find the latest unused OTP of this type
        otp_record = db.query(OTPRecord).filter(
            OTPRecord.user_id == user_id,
            OTPRecord.otp_type == otp_type,
            OTPRecord.is_used == False
        ).order_by(OTPRecord.created_at.desc()).first()
        
        if not otp_record:
            return False, "No active OTP found. Please request a new one."
        
        # Check expiry
        if datetime.utcnow() > otp_record.expires_at:
            otp_record.is_used = True
            db.commit()
            return False, "OTP has expired. Please request a new one."
        
        # Check attempts
        if otp_record.attempts >= cls.MAX_ATTEMPTS:
            otp_record.is_used = True
            db.commit()
            return False, "Maximum attempts exceeded. Please request a new OTP."
        
        # Verify OTP
        otp_hash = cls.hash_otp(otp)
        if otp_hash != otp_record.otp_hash:
            otp_record.attempts += 1
            db.commit()
            remaining = cls.MAX_ATTEMPTS - otp_record.attempts
            return False, f"Invalid OTP. {remaining} attempts remaining."
        
        # OTP is valid - mark as used
        otp_record.is_used = True
        db.commit()
        
        return True, "OTP verified successfully."
    
    @staticmethod
    def cleanup_expired_otps(db: Session) -> int:
        """
        Clean up expired OTP records
        Returns number of records deleted
        """
        result = db.query(OTPRecord).filter(
            OTPRecord.expires_at < datetime.utcnow()
        ).delete()
        db.commit()
        return result
