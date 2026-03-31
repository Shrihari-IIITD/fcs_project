"""
Profile model for user profile management with privacy controls
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Enum as SQLEnum, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
import enum

from app.database import Base


class PrivacyLevel(enum.Enum):
    """Privacy levels for profile fields"""
    PUBLIC = "public"
    CONNECTIONS = "connections"
    PRIVATE = "private"


class Profile(Base):
    """
    User profile with field-level privacy controls
    """
    __tablename__ = "profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    
    # Basic information
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    headline = Column(String(255), nullable=True)
    bio = Column(Text, nullable=True)
    location = Column(String(255), nullable=True)
    profile_picture = Column(String(500), nullable=True)  # URL or path
    
    # Professional information
    current_company = Column(String(255), nullable=True)
    current_position = Column(String(255), nullable=True)
    
    # Education and Skills (stored as JSON for flexibility)
    education = Column(JSON, nullable=True)  # List of education entries
    experience = Column(JSON, nullable=True)  # List of experience entries
    skills = Column(JSON, nullable=True)  # List of skills
    
    # Privacy settings for each field type
    email_privacy = Column(SQLEnum(PrivacyLevel), default=PrivacyLevel.CONNECTIONS)
    phone_privacy = Column(SQLEnum(PrivacyLevel), default=PrivacyLevel.PRIVATE)
    location_privacy = Column(SQLEnum(PrivacyLevel), default=PrivacyLevel.PUBLIC)
    education_privacy = Column(SQLEnum(PrivacyLevel), default=PrivacyLevel.PUBLIC)
    experience_privacy = Column(SQLEnum(PrivacyLevel), default=PrivacyLevel.PUBLIC)
    
    # Profile viewer settings
    show_profile_views = Column(SQLEnum(PrivacyLevel), default=PrivacyLevel.CONNECTIONS)
    profile_view_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    user = relationship("User", back_populates="profile")

    def __repr__(self):
        return f"<Profile {self.first_name} {self.last_name}>"


class ProfileView(Base):
    """
    Track profile views for recent viewers feature
    """
    __tablename__ = "profile_views"

    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("profiles.id"), nullable=False)
    viewer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    viewed_at = Column(DateTime, default=datetime.utcnow)

    def __repr__(self):
        return f"<ProfileView profile={self.profile_id} by user={self.viewer_id}>"
