"""
Security utilities - Password hashing, JWT tokens, and AES encryption
"""
from datetime import datetime, timedelta
from typing import Optional
import os
import hashlib

from passlib.context import CryptContext
from jose import JWTError, jwt
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import padding

from app.config import settings


# Password hashing context using bcrypt with automatic salting
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


class PasswordManager:
    """
    Secure password management using bcrypt
    - Automatic salting (bcrypt includes salt in hash)
    - Configurable work factor for future-proofing
    """
    
    @staticmethod
    def hash_password(password: str) -> str:
        """
        Hash a password using bcrypt with automatic salt
        Returns the hashed password (includes salt)
        """
        return pwd_context.hash(password)
    
    @staticmethod
    def verify_password(plain_password: str, hashed_password: str) -> bool:
        """
        Verify a password against its hash
        Returns True if password matches, False otherwise
        """
        return pwd_context.verify(plain_password, hashed_password)
    
    @staticmethod
    def check_password_strength(password: str) -> dict:
        """
        Check password strength requirements
        Returns dict with is_valid and any error messages
        """
        errors = []
        
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long")
        if not any(c.isupper() for c in password):
            errors.append("Password must contain at least one uppercase letter")
        if not any(c.islower() for c in password):
            errors.append("Password must contain at least one lowercase letter")
        if not any(c.isdigit() for c in password):
            errors.append("Password must contain at least one digit")
        if not any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
            errors.append("Password must contain at least one special character")
        
        return {
            "is_valid": len(errors) == 0,
            "errors": errors
        }


class TokenManager:
    """
    JWT token management for authentication
    """
    
    @staticmethod
    def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
        """
        Create a JWT access token
        """
        to_encode = data.copy()
        expire = datetime.utcnow() + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))
        to_encode.update({"exp": expire})
        encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
        return encoded_jwt
    
    @staticmethod
    def verify_token(token: str) -> Optional[dict]:
        """
        Verify and decode a JWT token
        Returns payload if valid, None if invalid
        """
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            return payload
        except JWTError:
            return None


class AESEncryption:
    """
    AES-256 encryption for sensitive document storage (resumes)
    Uses CBC mode with PKCS7 padding
    """
    
    def __init__(self, key: bytes = None):
        """
        Initialize with encryption key
        Key should be 32 bytes for AES-256
        """
        if key is None:
            # Derive key from settings
            key = hashlib.sha256(settings.RESUME_ENCRYPTION_KEY.encode()).digest()
        self.key = key
    
    def encrypt(self, plaintext: bytes) -> tuple:
        """
        Encrypt data using AES-256-CBC
        Returns (ciphertext, iv)
        """
        # Generate random IV
        iv = os.urandom(16)
        
        # Pad the plaintext
        padder = padding.PKCS7(128).padder()
        padded_data = padder.update(plaintext) + padder.finalize()
        
        # Encrypt
        cipher = Cipher(algorithms.AES(self.key), modes.CBC(iv), backend=default_backend())
        encryptor = cipher.encryptor()
        ciphertext = encryptor.update(padded_data) + encryptor.finalize()
        
        return ciphertext, iv
    
    def decrypt(self, ciphertext: bytes, iv: bytes) -> bytes:
        """
        Decrypt data using AES-256-CBC
        Returns plaintext
        """
        # Decrypt
        cipher = Cipher(algorithms.AES(self.key), modes.CBC(iv), backend=default_backend())
        decryptor = cipher.decryptor()
        padded_data = decryptor.update(ciphertext) + decryptor.finalize()
        
        # Unpad
        unpadder = padding.PKCS7(128).unpadder()
        plaintext = unpadder.update(padded_data) + unpadder.finalize()
        
        return plaintext


def compute_file_hash(file_data: bytes) -> str:
    """
    Compute SHA-256 hash of file data for integrity verification
    """
    return hashlib.sha256(file_data).hexdigest()
