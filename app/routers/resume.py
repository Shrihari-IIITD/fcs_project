"""
Resume Router - Secure resume upload with AES-256 encryption at rest
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from typing import List
import os
import io
import uuid

from app.database import get_db
from app.models.user import User, UserRole
from app.models.resume import Resume, ResumeAccessLog
from app.schemas.resume import (
    ResumeResponse,
    ResumeListResponse,
    ResumeUploadResponse,
    ResumeDeleteResponse,
    ResumeAccessLogsResponse,
    ResumeAccessLogResponse,
)
from app.routers.auth import require_auth
from app.utils.security import AESEncryption, compute_file_hash
from app.utils.audit import AuditLogger
from app.config import settings

router = APIRouter(prefix="/resume", tags=["Resume Management"])


# Initialize encryption
aes_encryption = AESEncryption()


def get_file_extension(filename: str) -> str:
    """Get file extension from filename"""
    return os.path.splitext(filename)[1].lower()


def validate_file_type(content_type: str, filename: str) -> bool:
    """Validate that the file is a PDF or DOCX"""
    allowed_types = ["application/pdf", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"]
    allowed_extensions = [".pdf", ".docx"]
    
    ext = get_file_extension(filename)
    return content_type in allowed_types or ext in allowed_extensions


# ============= Resume Upload =============

@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    request: Request,
    file: UploadFile = File(...),
    is_primary: bool = False,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    Upload and encrypt a resume
    
    Security measures:
    - File type validation (PDF/DOCX only)
    - File size limit (5MB)
    - AES-256 encryption at rest
    - SHA-256 hash for integrity
    - Access control (owner only by default)
    - Audit logging
    """
    # Validate file type
    if not validate_file_type(file.content_type, file.filename):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid file type. Only PDF and DOCX files are allowed."
        )
    
    # Read file content
    file_content = await file.read()
    
    # Validate file size
    if len(file_content) > settings.MAX_RESUME_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size is {settings.MAX_RESUME_SIZE // (1024*1024)}MB."
        )
    
    # Compute hash for integrity verification
    file_hash = compute_file_hash(file_content)
    
    # Encrypt the file
    encrypted_content, iv = aes_encryption.encrypt(file_content)
    
    # Generate unique filename for encrypted storage
    unique_filename = f"{uuid.uuid4().hex}.enc"
    encrypted_file_path = os.path.join(settings.UPLOAD_DIR, str(user.id), unique_filename)
    
    # Ensure directory exists
    os.makedirs(os.path.dirname(encrypted_file_path), exist_ok=True)
    
    # Save encrypted file
    with open(encrypted_file_path, "wb") as f:
        f.write(encrypted_content)
    
    # If setting as primary, unset other primary resumes
    if is_primary:
        db.query(Resume).filter(
            Resume.user_id == user.id,
            Resume.is_primary == True
        ).update({"is_primary": False})
    
    # Create resume record
    resume = Resume(
        user_id=user.id,
        original_filename=file.filename,
        file_type=file.content_type or "application/octet-stream",
        file_size=len(file_content),
        encrypted_file_path=encrypted_file_path,
        encryption_iv=iv,
        file_hash=file_hash,
        is_primary=is_primary
    )
    
    db.add(resume)
    db.commit()
    db.refresh(resume)
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_RESUME_UPLOAD,
        category=AuditLogger.CATEGORY_RESUME,
        description=f"Resume uploaded: {file.filename}",
        user_id=user.id,
        user_email=user.email,
        request=request,
        extra_data={
            "resume_id": resume.id,
            "filename": file.filename,
            "file_size": len(file_content),
            "file_hash": file_hash
        }
    )
    
    return ResumeUploadResponse(
        success=True,
        message="Resume uploaded and encrypted successfully",
        resume=ResumeResponse.model_validate(resume)
    )


# ============= Resume List =============

@router.get("/", response_model=ResumeListResponse)
async def list_my_resumes(
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    List all resumes uploaded by the current user
    """
    resumes = db.query(Resume).filter(
        Resume.user_id == user.id,
        Resume.is_active == True
    ).order_by(Resume.uploaded_at.desc()).all()
    
    return ResumeListResponse(
        resumes=[ResumeResponse.model_validate(r) for r in resumes],
        total=len(resumes)
    )


# ============= Resume Download =============

@router.get("/{resume_id}/download")
async def download_resume(
    resume_id: int,
    request: Request,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    Download a resume (decrypted)
    
    Access control:
    - Owner can always download
    - Admin can download (for moderation)
    - Recruiters with explicit access can download
    """
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    # Access control check
    if resume.user_id != user.id and user.role != UserRole.ADMIN:
        # TODO: Add recruiter access check when job applications are implemented
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. You can only download your own resumes."
        )
    
    # Read encrypted file
    try:
        with open(resume.encrypted_file_path, "rb") as f:
            encrypted_content = f.read()
    except FileNotFoundError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume file not found on server"
        )
    
    # Decrypt the file
    decrypted_content = aes_encryption.decrypt(encrypted_content, resume.encryption_iv)
    
    # Verify integrity
    computed_hash = compute_file_hash(decrypted_content)
    if computed_hash != resume.file_hash:
        AuditLogger.log(
            db=db,
            action="resume_integrity_failure",
            category=AuditLogger.CATEGORY_RESUME,
            description=f"Resume integrity check failed for resume {resume_id}",
            user_id=user.id,
            user_email=user.email,
            request=request,
            extra_data={"resume_id": resume_id, "expected_hash": resume.file_hash, "computed_hash": computed_hash}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Resume integrity check failed. File may be corrupted."
        )
    
    # Log access
    access_log = ResumeAccessLog(
        resume_id=resume.id,
        accessed_by=user.id,
        access_type="download",
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent")
    )
    db.add(access_log)
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_RESUME_DOWNLOAD,
        category=AuditLogger.CATEGORY_RESUME,
        description=f"Resume downloaded: {resume.original_filename}",
        user_id=user.id,
        user_email=user.email,
        request=request,
        extra_data={"resume_id": resume.id, "owner_id": resume.user_id}
    )
    
    db.commit()
    
    # Return decrypted file
    return StreamingResponse(
        io.BytesIO(decrypted_content),
        media_type=resume.file_type,
        headers={
            "Content-Disposition": f"attachment; filename=\"{resume.original_filename}\""
        }
    )


# ============= Resume Delete =============

@router.delete("/{resume_id}", response_model=ResumeDeleteResponse)
async def delete_resume(
    resume_id: int,
    request: Request,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    Delete a resume
    Only the owner can delete their resume
    """
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    if resume.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied. You can only delete your own resumes."
        )
    
    # Soft delete
    resume.is_active = False
    
    # Optionally: Delete physical file
    # os.remove(resume.encrypted_file_path)
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_RESUME_DELETE,
        category=AuditLogger.CATEGORY_RESUME,
        description=f"Resume deleted: {resume.original_filename}",
        user_id=user.id,
        user_email=user.email,
        request=request,
        extra_data={"resume_id": resume.id}
    )
    
    db.commit()
    
    return ResumeDeleteResponse(
        success=True,
        message="Resume deleted successfully"
    )


# ============= Set Primary Resume =============

@router.put("/{resume_id}/set-primary", response_model=ResumeResponse)
async def set_primary_resume(
    resume_id: int,
    request: Request,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    Set a resume as the primary resume for job applications
    """
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    if resume.user_id != user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    # Unset other primary resumes
    db.query(Resume).filter(
        Resume.user_id == user.id,
        Resume.is_primary == True
    ).update({"is_primary": False})
    
    # Set this as primary
    resume.is_primary = True
    db.commit()
    db.refresh(resume)
    
    return resume


# ============= Resume Access Logs =============

@router.get("/{resume_id}/access-logs", response_model=ResumeAccessLogsResponse)
async def get_resume_access_logs(
    resume_id: int,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    Get access logs for a resume (owner or admin only)
    """
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    
    if not resume:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Resume not found"
        )
    
    if resume.user_id != user.id and user.role != UserRole.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied"
        )
    
    logs = db.query(ResumeAccessLog).filter(
        ResumeAccessLog.resume_id == resume_id
    ).order_by(ResumeAccessLog.accessed_at.desc()).all()
    
    return ResumeAccessLogsResponse(
        logs=[ResumeAccessLogResponse.model_validate(log) for log in logs],
        total=len(logs)
    )
