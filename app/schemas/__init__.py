"""
Schemas package - exports all Pydantic schemas
"""
from app.schemas.user import (
    UserRole,
    UserRegisterRequest,
    UserRegisterResponse,
    UserLoginRequest,
    UserLoginResponse,
    OTPRequestSchema,
    OTPVerifySchema,
    OTPResponse,
    PasswordResetRequest,
    PasswordResetConfirm,
    UserResponse,
    UserListResponse,
)

from app.schemas.profile import (
    PrivacyLevel,
    EducationEntry,
    ExperienceEntry,
    ProfileCreateRequest,
    ProfileUpdateRequest,
    PrivacySettingsUpdate,
    ProfileResponse,
    ProfilePublicResponse,
    ProfileListResponse,
)

from app.schemas.resume import (
    ResumeResponse,
    ResumeListResponse,
    ResumeUploadResponse,
    ResumeDeleteResponse,
    ResumeAccessLogResponse,
    ResumeAccessLogsResponse,
)

__all__ = [
    # User schemas
    "UserRole",
    "UserRegisterRequest",
    "UserRegisterResponse",
    "UserLoginRequest",
    "UserLoginResponse",
    "OTPRequestSchema",
    "OTPVerifySchema",
    "OTPResponse",
    "PasswordResetRequest",
    "PasswordResetConfirm",
    "UserResponse",
    "UserListResponse",
    # Profile schemas
    "PrivacyLevel",
    "EducationEntry",
    "ExperienceEntry",
    "ProfileCreateRequest",
    "ProfileUpdateRequest",
    "PrivacySettingsUpdate",
    "ProfileResponse",
    "ProfilePublicResponse",
    "ProfileListResponse",
    # Resume schemas
    "ResumeResponse",
    "ResumeListResponse",
    "ResumeUploadResponse",
    "ResumeDeleteResponse",
    "ResumeAccessLogResponse",
    "ResumeAccessLogsResponse",
]
