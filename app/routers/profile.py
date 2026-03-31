"""
Profile Router - User profile management with privacy controls
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from typing import List

from app.database import get_db
from app.models.user import User
from app.models.profile import Profile, ProfileView, PrivacyLevel
from app.schemas.profile import (
    ProfileCreateRequest,
    ProfileUpdateRequest,
    PrivacySettingsUpdate,
    ProfileResponse,
    ProfilePublicResponse,
    ProfileListResponse,
)
from app.routers.auth import require_auth
from app.utils.audit import AuditLogger

router = APIRouter(prefix="/profile", tags=["Profile Management"])


# ============= Profile CRUD =============

@router.post("/", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_profile(
    request: Request,
    profile_data: ProfileCreateRequest,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    Create user profile
    Each user can have only one profile
    """
    # Check if profile already exists
    existing_profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    if existing_profile:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Profile already exists. Use PUT to update."
        )
    
    # Create profile
    profile = Profile(
        user_id=user.id,
        first_name=profile_data.first_name,
        last_name=profile_data.last_name,
        headline=profile_data.headline,
        bio=profile_data.bio,
        location=profile_data.location,
        current_company=profile_data.current_company,
        current_position=profile_data.current_position,
        skills=profile_data.skills,
        education=[edu.model_dump() for edu in profile_data.education] if profile_data.education else None,
        experience=[exp.model_dump() for exp in profile_data.experience] if profile_data.experience else None,
    )
    
    db.add(profile)
    db.commit()
    db.refresh(profile)
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_PROFILE_CREATE,
        category=AuditLogger.CATEGORY_PROFILE,
        description=f"Profile created for user {user.email}",
        user_id=user.id,
        user_email=user.email,
        request=request
    )
    
    return profile


@router.get("/me", response_model=ProfileResponse)
async def get_my_profile(
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    Get current user's profile (full access)
    """
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found. Please create a profile first."
        )
    
    return profile


@router.put("/me", response_model=ProfileResponse)
async def update_my_profile(
    request: Request,
    profile_data: ProfileUpdateRequest,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    Update current user's profile
    """
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found. Please create a profile first."
        )
    
    # Update only provided fields
    update_data = profile_data.model_dump(exclude_unset=True)
    
    # Handle nested objects
    if "education" in update_data and update_data["education"]:
        update_data["education"] = [edu.model_dump() if hasattr(edu, 'model_dump') else edu for edu in update_data["education"]]
    if "experience" in update_data and update_data["experience"]:
        update_data["experience"] = [exp.model_dump() if hasattr(exp, 'model_dump') else exp for exp in update_data["experience"]]
    
    for field, value in update_data.items():
        setattr(profile, field, value)
    
    db.commit()
    db.refresh(profile)
    
    # Audit log
    AuditLogger.log(
        db=db,
        action=AuditLogger.ACTION_PROFILE_UPDATE,
        category=AuditLogger.CATEGORY_PROFILE,
        description=f"Profile updated for user {user.email}",
        user_id=user.id,
        user_email=user.email,
        request=request,
        extra_data={"updated_fields": list(update_data.keys())}
    )
    
    return profile


# ============= Privacy Settings =============

@router.put("/me/privacy", response_model=ProfileResponse)
async def update_privacy_settings(
    request: Request,
    privacy_data: PrivacySettingsUpdate,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    Update profile privacy settings
    """
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    
    # Update privacy settings
    update_data = privacy_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(profile, field, value)
    
    db.commit()
    db.refresh(profile)
    
    # Audit log
    AuditLogger.log(
        db=db,
        action="privacy_settings_update",
        category=AuditLogger.CATEGORY_PROFILE,
        description=f"Privacy settings updated for user {user.email}",
        user_id=user.id,
        user_email=user.email,
        request=request
    )
    
    return profile


# ============= View Other Profiles =============

@router.get("/{profile_id}", response_model=ProfilePublicResponse)
async def get_profile(
    profile_id: int,
    request: Request,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    View another user's profile (respects privacy settings)
    """
    profile = db.query(Profile).filter(Profile.id == profile_id).first()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    
    # If viewing own profile, return full data
    if profile.user_id == user.id:
        return profile
    
    # Record profile view
    if profile.show_profile_views != PrivacyLevel.PRIVATE:
        profile.profile_view_count += 1
        
        view_record = ProfileView(
            profile_id=profile.id,
            viewer_id=user.id
        )
        db.add(view_record)
        db.commit()
    
    # Build response based on privacy settings
    response_data = {
        "id": profile.id,
        "first_name": profile.first_name,
        "last_name": profile.last_name,
        "headline": profile.headline,
        "profile_picture": profile.profile_picture,
        "current_company": profile.current_company,
        "current_position": profile.current_position,
        "skills": profile.skills,
    }
    
    # Apply privacy filters
    if profile.location_privacy == PrivacyLevel.PUBLIC:
        response_data["location"] = profile.location
    
    if profile.education_privacy == PrivacyLevel.PUBLIC:
        response_data["education"] = profile.education
    
    if profile.experience_privacy == PrivacyLevel.PUBLIC:
        response_data["experience"] = profile.experience
    
    return ProfilePublicResponse(**response_data)


# ============= Profile Search =============

@router.get("/", response_model=ProfileListResponse)
async def search_profiles(
    request: Request,
    q: str = None,
    skills: str = None,
    location: str = None,
    page: int = 1,
    per_page: int = 20,
    user: User = Depends(require_auth),
    db: Session = Depends(get_db)
):
    """
    Search profiles by name, skills, or location
    """
    query = db.query(Profile)
    
    # Apply filters
    if q:
        search_term = f"%{q}%"
        query = query.filter(
            (Profile.first_name.ilike(search_term)) |
            (Profile.last_name.ilike(search_term)) |
            (Profile.headline.ilike(search_term))
        )
    
    if location:
        query = query.filter(Profile.location.ilike(f"%{location}%"))
    
    # Get total count
    total = query.count()
    
    # Paginate
    profiles = query.offset((page - 1) * per_page).limit(per_page).all()
    
    # Convert to public response format
    public_profiles = []
    for profile in profiles:
        public_data = {
            "id": profile.id,
            "first_name": profile.first_name,
            "last_name": profile.last_name,
            "headline": profile.headline,
            "profile_picture": profile.profile_picture,
            "current_company": profile.current_company,
            "current_position": profile.current_position,
            "skills": profile.skills,
        }
        
        if profile.location_privacy == PrivacyLevel.PUBLIC:
            public_data["location"] = profile.location
        
        public_profiles.append(ProfilePublicResponse(**public_data))
    
    return ProfileListResponse(
        profiles=public_profiles,
        total=total,
        page=page,
        per_page=per_page
    )


# ============= Profile Viewers =============

@router.get("/me/viewers")
async def get_profile_viewers(
    user: User = Depends(require_auth),
    db: Session = Depends(get_db),
    page: int = 1,
    per_page: int = 20
):
    """
    Get list of recent profile viewers
    """
    profile = db.query(Profile).filter(Profile.user_id == user.id).first()
    
    if not profile:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Profile not found"
        )
    
    # Get recent viewers
    views = db.query(ProfileView).filter(
        ProfileView.profile_id == profile.id
    ).order_by(ProfileView.viewed_at.desc()).offset(
        (page - 1) * per_page
    ).limit(per_page).all()
    
    # Get viewer profiles
    viewer_ids = [v.viewer_id for v in views]
    viewer_profiles = db.query(Profile).filter(Profile.user_id.in_(viewer_ids)).all()
    viewer_map = {p.user_id: p for p in viewer_profiles}
    
    viewers = []
    for view in views:
        viewer_profile = viewer_map.get(view.viewer_id)
        if viewer_profile:
            viewers.append({
                "viewer_id": view.viewer_id,
                "first_name": viewer_profile.first_name,
                "last_name": viewer_profile.last_name,
                "headline": viewer_profile.headline,
                "viewed_at": view.viewed_at
            })
    
    return {
        "viewers": viewers,
        "total_views": profile.profile_view_count,
        "page": page,
        "per_page": per_page
    }
