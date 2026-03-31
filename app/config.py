"""
Configuration settings for Secure Job Search Platform
"""
from pydantic_settings import BaseSettings
from functools import lru_cache
import secrets


class Settings(BaseSettings):
    # Application
    APP_NAME: str = "Secure Job Search Platform"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    
    # Database
    # Note: Special characters in password must be URL-encoded (@ = %40, ! = %21)
    DATABASE_URL: str = "postgresql://securejob_user:SecureJob2026@localhost:5432/securejob_db"
    
    # Security
    SECRET_KEY: str = secrets.token_urlsafe(32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Encryption key for resumes (32 bytes for AES-256)
    RESUME_ENCRYPTION_KEY: str = secrets.token_urlsafe(32)
    
    # OTP Settings
    OTP_EXPIRY_MINUTES: int = 5
    OTP_LENGTH: int = 6
    
    # Email Settings (simulated for development)
    SMTP_HOST: str = "localhost"
    SMTP_PORT: int = 1025
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    EMAIL_FROM: str = "noreply@securejob.local"
    
    # File Upload
    UPLOAD_DIR: str = "/home/iiitd/securejob/uploads"
    MAX_RESUME_SIZE: int = 5 * 1024 * 1024  # 5MB
    ALLOWED_RESUME_TYPES: list = ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
    
    class Config:
        env_file = ".env"


@lru_cache()
def get_settings():
    return Settings()


settings = get_settings()
