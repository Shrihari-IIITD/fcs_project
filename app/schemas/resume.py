"""
Pydantic schemas for Resume-related requests and responses
"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# ============= Resume Response Schemas =============

class ResumeResponse(BaseModel):
    """Resume metadata response"""
    id: int
    user_id: int
    original_filename: str
    file_type: str
    file_size: int
    is_primary: bool
    is_active: bool
    uploaded_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ResumeListResponse(BaseModel):
    """List of resumes"""
    resumes: List[ResumeResponse]
    total: int


class ResumeUploadResponse(BaseModel):
    """Response after resume upload"""
    success: bool
    message: str
    resume: Optional[ResumeResponse] = None


class ResumeDeleteResponse(BaseModel):
    """Response after resume deletion"""
    success: bool
    message: str


# ============= Resume Access Log Schema =============

class ResumeAccessLogResponse(BaseModel):
    """Resume access log entry"""
    id: int
    resume_id: int
    accessed_by: int
    access_type: str
    ip_address: Optional[str] = None
    accessed_at: datetime
    
    class Config:
        from_attributes = True


class ResumeAccessLogsResponse(BaseModel):
    """List of resume access logs"""
    logs: List[ResumeAccessLogResponse]
    total: int
