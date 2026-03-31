"""
Pydantic schemas for User-related requests and responses
"""
from pydantic import BaseModel, EmailStr, field_validator
from typing import Optional
from datetime import datetime
from enum import Enum


class UserRole(str, Enum):
    USER = "user"
    RECRUITER = "recruiter"
    ADMIN = "admin"


# ============= Registration Schemas =============

class UserRegisterRequest(BaseModel):
    """Schema for user registration"""
    email: EmailStr
    password: str
    phone: Optional[str] = None
    
    @field_validator('password')
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        if not any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in v):
            raise ValueError('Password must contain at least one special character')
        return v
    
    @field_validator('phone')
    @classmethod
    def validate_phone(cls, v):
        if v and len(v) < 10:
            raise ValueError('Phone number must be at least 10 digits')
        return v


class UserRegisterResponse(BaseModel):
    """Response after successful registration"""
    message: str
    user_id: int
    email: str
    verification_required: bool = True


# ============= Login Schemas =============

class UserLoginRequest(BaseModel):
    """Schema for user login"""
    email: EmailStr
    password: str


class UserLoginResponse(BaseModel):
    """Response after successful login"""
    access_token: str
    token_type: str = "bearer"
    user_id: int
    email: str
    role: UserRole
    is_verified: bool


# ============= OTP Schemas =============

class OTPRequestSchema(BaseModel):
    """Schema for requesting OTP"""
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    purpose: str = "verification"  # verification, password_reset, etc.


class OTPVerifySchema(BaseModel):
    """Schema for OTP verification"""
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    otp: str
    purpose: str = "verification"
    
    @field_validator('otp')
    @classmethod
    def validate_otp(cls, v):
        if not v.isdigit() or len(v) != 6:
            raise ValueError('OTP must be a 6-digit number')
        return v


class OTPResponse(BaseModel):
    """Response for OTP operations"""
    success: bool
    message: str


# ============= Password Reset Schemas =============

class PasswordResetRequest(BaseModel):
    """Schema for password reset request"""
    email: EmailStr


class PasswordResetConfirm(BaseModel):
    """Schema for password reset confirmation"""
    email: EmailStr
    otp: str
    new_password: str
    
    @field_validator('new_password')
    @classmethod
    def validate_password(cls, v):
        if len(v) < 8:
            raise ValueError('Password must be at least 8 characters long')
        if not any(c.isupper() for c in v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not any(c.islower() for c in v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not any(c.isdigit() for c in v):
            raise ValueError('Password must contain at least one digit')
        if not any(c in '!@#$%^&*()_+-=[]{}|;:,.<>?' for c in v):
            raise ValueError('Password must contain at least one special character')
        return v


# ============= User Response Schemas =============

class UserResponse(BaseModel):
    """Public user information"""
    id: int
    email: str
    phone: Optional[str] = None
    role: UserRole
    is_active: bool
    is_verified: bool
    email_verified: bool
    phone_verified: bool
    created_at: datetime
    last_login: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class UserListResponse(BaseModel):
    """List of users for admin dashboard"""
    users: list[UserResponse]
    total: int
    page: int
    per_page: int
