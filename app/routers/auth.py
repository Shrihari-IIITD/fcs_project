"""
Authentication Router - Secure registration, login, and OTP verification
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import Optional

from app.database import get_db
from app.models.user import User, UserRole, OTPRecord
from app.schemas.user import (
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
)
from app.utils.security import PasswordManager, TokenManager
from app.utils.otp import OTPManager
from app.utils.email import email_service, sms_service
from app.utils.audit import AuditLogger

router = APIRouter(prefix="/auth", tags=["Authentication"])
security = HTTPBearer(auto_error=False)


# ============= Dependencies =============

async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> Optional[User]:
    """
    Dependency to get the current authenticated user from JWT token
    """
    if not credentials:
        return None
    
    token = credentials.credentials
    payload = TokenManager.verify_token(token)
    
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    
    user = db.query(User).filter(User.id == int(user_id)).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )
    
    return user


async def require_auth(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: Session = Depends(get_db)
) -> User:
    """
    Dependency that requires authentication
    """
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    user = await get_current_user(credentials, db)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    return user


async def require_admin(user: User = Depends(require_auth)) -> User:
    """
    Dependency that requires admin role
    """
    if user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required",
        )
    return user


# ============= Registration Endpoints =============

@router.post("/register", response_model=UserRegisterResponse, status_code=status.HTTP_201_CREATED)
async def register_user(
    request: Request,
    user_data: UserRegisterRequest,
    db: Session = Depends(get_db)
):
    """
    Register a new user account
    
    Security measures:
    - Password strength validation
    - Password hashing with bcrypt (automatic salting)
    - Email verification required
    - Audit logging
    """
    # Check if email already exists
    existing_user = db.query(User).filter(User.email == user_data.email).first()
    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )
    
    # Check if phone already exists (if provided)
    if user_data.phone:
        existing_phone = db.query(User).filter(User.phone == user_data.phone).first()
        if existing_phone:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Phone number already registered"
            )
    
    # Validate password strength
    password_check = PasswordManager.check_password_strength(user_data.password)
    if not password_check["is_valid"]:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail={"message": "Weak password", "errors": password_check["errors"]}
        )
    
    # Hash password using bcrypt (includes automatic salt)
    hashed_password = PasswordManager.hash_password(user_data.password)
    
    # Create user
    new_user = User(
        email=user_data.email,
        phone=user_data.phone,
        hashed_password=hashed_password,
        is_active=False,  # Will be activated after email verification
        is_verified=False,
        role=UserRole.USER
    )
    
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    
    # Generate and send email OTP
    otp, _ = OTPManager.create_otp(db, new_user.id, "email_verification")
    await email_service.send_otp_email(user_data.email, otp, "email verification")
    
    # If phone provided, also send phone OTP
    if user_data.phone:
        phone_otp, _ = OTPManager.create_otp(db, new_user.id, "phone_verification")
        await sms_service.send_otp_sms(user_data.phone, phone_otp)
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_REGISTER,
        category=AuditLogger.CATEGORY_AUTH,
        description=f"New user registration: {user_data.email}",
        user_id=new_user.id,
        user_email=user_data.email,
        request=request
    )
    
    return UserRegisterResponse(
        message="Registration successful. Please verify your email.",
        user_id=new_user.id,
        email=new_user.email,
        verification_required=True
    )


# ============= OTP Verification Endpoints =============

@router.post("/verify-otp", response_model=OTPResponse)
async def verify_otp(
    request: Request,
    otp_data: OTPVerifySchema,
    db: Session = Depends(get_db)
):
    """
    Verify OTP for email or phone verification
    """
    # Find user by email or phone
    user = None
    if otp_data.email:
        user = db.query(User).filter(User.email == otp_data.email).first()
    elif otp_data.phone:
        user = db.query(User).filter(User.phone == otp_data.phone).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Determine OTP type
    otp_type = f"{otp_data.purpose}_verification" if otp_data.email else "phone_verification"
    
    # Verify OTP
    is_valid, message = OTPManager.verify_otp(db, user.id, otp_type, otp_data.otp)
    
    if is_valid:
        # Update user verification status
        if otp_data.email and otp_data.purpose == "email":
            user.email_verified = True
            user.is_active = True  # Activate account after email verification
            user.is_verified = True
        elif otp_data.phone or otp_data.purpose == "phone":
            user.phone_verified = True
        
        db.commit()
        
        # Audit log
        AuditLogger.log(
            db=db,
            action=AuditLogger.ACTION_OTP_VERIFIED,
            category=AuditLogger.CATEGORY_AUTH,
            description=f"OTP verified for {otp_type}",
            user_id=user.id,
            user_email=user.email,
            request=request
        )
    
    return OTPResponse(success=is_valid, message=message)


@router.post("/resend-otp", response_model=OTPResponse)
async def resend_otp(
    request: Request,
    otp_request: OTPRequestSchema,
    db: Session = Depends(get_db)
):
    """
    Resend OTP for verification
    """
    # Find user
    user = None
    if otp_request.email:
        user = db.query(User).filter(User.email == otp_request.email).first()
    elif otp_request.phone:
        user = db.query(User).filter(User.phone == otp_request.phone).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Generate and send new OTP
    if otp_request.email:
        otp, _ = OTPManager.create_otp(db, user.id, f"{otp_request.purpose}_verification")
        await email_service.send_otp_email(otp_request.email, otp, otp_request.purpose)
    elif otp_request.phone:
        otp, _ = OTPManager.create_otp(db, user.id, "phone_verification")
        await sms_service.send_otp_sms(otp_request.phone, otp)
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_OTP_GENERATED,
        category=AuditLogger.CATEGORY_AUTH,
        description=f"OTP resent for {otp_request.purpose}",
        user_id=user.id,
        user_email=user.email,
        request=request
    )
    
    return OTPResponse(
        success=True,
        message="OTP sent successfully"
    )


# ============= Login Endpoints =============

@router.post("/login", response_model=UserLoginResponse)
async def login(
    request: Request,
    login_data: UserLoginRequest,
    db: Session = Depends(get_db)
):
    """
    Authenticate user and return JWT token
    
    Security measures:
    - Password verification using bcrypt
    - Account lockout after failed attempts
    - Audit logging
    """
    # Find user by email
    user = db.query(User).filter(User.email == login_data.email).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if account is locked
    if user.locked_until and user.locked_until > datetime.utcnow():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account locked. Try again later."
        )
    
    # Verify password
    if not PasswordManager.verify_password(login_data.password, user.hashed_password):
        # Increment failed attempts
        user.failed_login_attempts += 1
        
        # Lock account after 5 failed attempts
        if user.failed_login_attempts >= 5:
            user.locked_until = datetime.utcnow() + timedelta(minutes=15)
            db.commit()
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account locked due to too many failed attempts. Try again in 15 minutes."
            )
        
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password"
        )
    
    # Check if account is active
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account not activated. Please verify your email."
        )
    
    # Reset failed attempts on successful login
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login = datetime.utcnow()
    db.commit()
    
    # Create JWT token
    access_token = TokenManager.create_access_token(
        data={"sub": str(user.id), "email": user.email, "role": user.role.value}
    )
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_LOGIN,
        category=AuditLogger.CATEGORY_AUTH,
        description=f"User login: {user.email}",
        user_id=user.id,
        user_email=user.email,
        user_role=user.role.value,
        request=request
    )
    
    return UserLoginResponse(
        access_token=access_token,
        token_type="bearer",
        user_id=user.id,
        email=user.email,
        role=user.role,
        is_verified=user.is_verified
    )


@router.post("/logout")
async def logout(
    request: Request,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    Logout user (client should discard token)
    Server-side audit logging for security
    """
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_LOGOUT,
        category=AuditLogger.CATEGORY_AUTH,
        description=f"User logout: {user.email}",
        user_id=user.id,
        user_email=user.email,
        request=request
    )
    
    return {"message": "Logged out successfully"}


# ============= Password Reset Endpoints =============

@router.post("/password-reset/request", response_model=OTPResponse)
async def request_password_reset(
    request: Request,
    reset_request: PasswordResetRequest,
    db: Session = Depends(get_db)
):
    """
    Request password reset - sends OTP to email
    """
    user = db.query(User).filter(User.email == reset_request.email).first()
    
    # Don't reveal if email exists or not (security)
    if user:
        otp, _ = OTPManager.create_otp(db, user.id, "password_reset")
        await email_service.send_otp_email(reset_request.email, otp, "password reset")
        
        AuditLogger.log(
            db=db,
            action="password_reset_request",
            category=AuditLogger.CATEGORY_AUTH,
            description=f"Password reset requested for {reset_request.email}",
            user_id=user.id,
            user_email=user.email,
            request=request
        )
    
    return OTPResponse(
        success=True,
        message="If the email exists, a password reset OTP has been sent."
    )


@router.post("/password-reset/confirm", response_model=OTPResponse)
async def confirm_password_reset(
    request: Request,
    reset_data: PasswordResetConfirm,
    db: Session = Depends(get_db)
):
    """
    Confirm password reset with OTP and set new password
    """
    user = db.query(User).filter(User.email == reset_data.email).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Verify OTP
    is_valid, message = OTPManager.verify_otp(db, user.id, "password_reset", reset_data.otp)
    
    if not is_valid:
        return OTPResponse(success=False, message=message)
    
    # Update password
    user.hashed_password = PasswordManager.hash_password(reset_data.new_password)
    user.password_changed_at = datetime.utcnow()
    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_PASSWORD_RESET,
        category=AuditLogger.CATEGORY_AUTH,
        description=f"Password reset completed for {user.email}",
        user_id=user.id,
        user_email=user.email,
        request=request
    )
    
    return OTPResponse(
        success=True,
        message="Password reset successful. You can now login with your new password."
    )


# ============= User Info Endpoint =============

@router.get("/me", response_model=UserResponse)
async def get_current_user_info(user: User = Depends(require_auth)):
    """
    Get current authenticated user's information
    """
    return user
