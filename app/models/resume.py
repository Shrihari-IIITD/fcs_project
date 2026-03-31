"""
Resume model with encryption at rest for secure document storage
"""
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, LargeBinary
from sqlalchemy.orm import relationship
from datetime import datetime

from app.database import Base


class Resume(Base):
    """
    Resume model with encrypted storage
    All resumes are encrypted using AES-256 at rest
    """
    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # File metadata
    original_filename = Column(String(255), nullable=False)
    file_type = Column(String(100), nullable=False)  # PDF or DOCX
    file_size = Column(Integer, nullable=False)  # Size in bytes
    
    # Encrypted file storage
    encrypted_file_path = Column(String(500), nullable=False)  # Path to encrypted file
    encryption_iv = Column(LargeBinary, nullable=False)  # Initialization vector for AES
    file_hash = Column(String(64), nullable=False)  # SHA-256 hash for integrity verification
    
    # Access control
    is_primary = Column(Boolean, default=False)  # Primary resume for applications
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    user = relationship("User", back_populates="resumes")
    access_logs = relationship("ResumeAccessLog", back_populates="resume", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Resume {self.original_filename} by user {self.user_id}>"


class ResumeAccessLog(Base):
    """
    Log all resume access for security audit
    """
    __tablename__ = "resume_access_logs"

    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=False)
    accessed_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    access_type = Column(String(50), nullable=False)  # view, download, share
    ip_address = Column(String(45), nullable=True)
    user_agent = Column(String(500), nullable=True)
    accessed_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationship
    resume = relationship("Resume", back_populates="access_logs")

    def __repr__(self):
        return f"<ResumeAccessLog resume={self.resume_id} by user={self.accessed_by}>"
