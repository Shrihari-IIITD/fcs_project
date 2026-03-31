"""
Pydantic schemas for Profile-related requests and responses
"""
from pydantic import BaseModel, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum


class PrivacyLevel(str, Enum):
    PUBLIC = "public"
    CONNECTIONS = "connections"
    PRIVATE = "private"


# ============= Education & Experience Schemas =============

class EducationEntry(BaseModel):
    """Schema for education entry"""
    institution: str
    degree: str
    field_of_study: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    grade: Optional[str] = None
    description: Optional[str] = None


class ExperienceEntry(BaseModel):
    """Schema for work experience entry"""
    company: str
    title: str
    location: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    is_current: bool = False
    description: Optional[str] = None


# ============= Profile Create/Update Schemas =============

class ProfileCreateRequest(BaseModel):
    """Schema for creating a user profile"""
    first_name: str
    last_name: str
    headline: Optional[str] = None
    bio: Optional[str] = None
    location: Optional[str] = None
    current_company: Optional[str] = None
    current_position: Optional[str] = None
    skills: Optional[List[str]] = None
    education: Optional[List[EducationEntry]] = None
    experience: Optional[List[ExperienceEntry]] = None
    
    @field_validator('first_name', 'last_name')
    @classmethod
    def validate_name(cls, v):
        if len(v) < 1 or len(v) > 100:
            raise ValueError('Name must be between 1 and 100 characters')
        return v.strip()
    
    @field_validator('headline')
    @classmethod
    def validate_headline(cls, v):
        if v and len(v) > 255:
            raise ValueError('Headline must not exceed 255 characters')
        return v


class ProfileUpdateRequest(BaseModel):
    """Schema for updating a user profile"""
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    headline: Optional[str] = None
    bio: Optional[str] = None
    location: Optional[str] = None
    current_company: Optional[str] = None
    current_position: Optional[str] = None
    skills: Optional[List[str]] = None
    education: Optional[List[EducationEntry]] = None
    experience: Optional[List[ExperienceEntry]] = None


# ============= Privacy Settings Schema =============

class PrivacySettingsUpdate(BaseModel):
    """Schema for updating privacy settings"""
    email_privacy: Optional[PrivacyLevel] = None
    phone_privacy: Optional[PrivacyLevel] = None
    location_privacy: Optional[PrivacyLevel] = None
    education_privacy: Optional[PrivacyLevel] = None
    experience_privacy: Optional[PrivacyLevel] = None
    show_profile_views: Optional[PrivacyLevel] = None


# ============= Profile Response Schemas =============

class ProfileResponse(BaseModel):
    """Full profile response for owner"""
    id: int
    user_id: int
    first_name: str
    last_name: str
    headline: Optional[str] = None
    bio: Optional[str] = None
    location: Optional[str] = None
    profile_picture: Optional[str] = None
    current_company: Optional[str] = None
    current_position: Optional[str] = None
    skills: Optional[List[str]] = None
    education: Optional[List[Dict[str, Any]]] = None
    experience: Optional[List[Dict[str, Any]]] = None
    email_privacy: PrivacyLevel
    phone_privacy: PrivacyLevel
    location_privacy: PrivacyLevel
    education_privacy: PrivacyLevel
    experience_privacy: PrivacyLevel
    show_profile_views: PrivacyLevel
    profile_view_count: int
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class ProfilePublicResponse(BaseModel):
    """Public profile response (respects privacy settings)"""
    id: int
    first_name: str
    last_name: str
    headline: Optional[str] = None
    location: Optional[str] = None  # Shown based on privacy
    profile_picture: Optional[str] = None
    current_company: Optional[str] = None
    current_position: Optional[str] = None
    skills: Optional[List[str]] = None
    education: Optional[List[Dict[str, Any]]] = None  # Shown based on privacy
    experience: Optional[List[Dict[str, Any]]] = None  # Shown based on privacy
    
    class Config:
        from_attributes = True


class ProfileListResponse(BaseModel):
    """List of profiles for search results"""
    profiles: List[ProfilePublicResponse]
    total: int
    page: int
    per_page: int
