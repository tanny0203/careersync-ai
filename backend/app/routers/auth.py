"""Authentication, password reset, data export, and account deletion endpoints."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import (
    ApplicationRecord,
    Certification,
    Education,
    Experience,
    JobDescription,
    PasswordResetToken,
    Project,
    Resume,
    Skill,
    User,
    UserProfile,
)
from ..schemas import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    RegisterRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserOut,
)
from ..security import (
    create_access_token,
    generate_reset_token,
    get_current_user,
    hash_password,
    hash_reset_token,
    verify_password,
)
from .helpers import log_activity, notify, to_dict

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == email).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="An account with this email already exists.")

    user = User(
        email=email,
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
    )
    db.add(user)
    db.flush()

    db.add(UserProfile(user_id=user.id))
    notify(
        db,
        user.id,
        "Welcome to CareerSync AI",
        "Upload your master resume to get a transparent, rule-by-rule score and start tailoring defensible resumes.",
        kind="success",
        link="/analyzer",
    )
    log_activity(db, user.id, "Account created", "user", user.id)
    db.commit()
    db.refresh(user)

    token = create_access_token(user.id, user.email)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    if not user or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password.")

    log_activity(db, user.id, "Signed in", "user", user.id)
    db.commit()
    token = create_access_token(user.id, user.email)
    return TokenResponse(access_token=token, user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return UserOut.model_validate(current_user)


@router.post("/forgot-password")
def forgot_password(payload: ForgotPasswordRequest, db: Session = Depends(get_db)):
    settings = get_settings()
    email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == email, User.is_active.is_(True)).first()
    response = {
        "message": "If an account exists for that email, a password reset token has been generated.",
        "email_delivery": "smtp" if settings.SMTP_HOST else "not_configured_dev_mode",
    }
    if user:
        raw_token, token_hash = generate_reset_token()
        db.add(
            PasswordResetToken(
                user_id=user.id,
                token_hash=token_hash,
                expires_at=datetime.now(timezone.utc) + timedelta(minutes=30),
            )
        )
        log_activity(db, user.id, "Password reset requested", "user", user.id)
        db.commit()
        if settings.DEV_RETURN_RESET_TOKEN and not settings.SMTP_HOST:
            response["dev_reset_token"] = raw_token
            response["note"] = "SMTP is not configured in this local environment; use the dev_reset_token above to test password reset."
    return response


@router.post("/reset-password")
def reset_password(payload: ResetPasswordRequest, db: Session = Depends(get_db)):
    token_hash = hash_reset_token(payload.token.strip())
    record = (
        db.query(PasswordResetToken)
        .filter(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.used_at.is_(None),
        )
        .first()
    )
    if not record:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or already-used reset token.")
    exp = record.expires_at
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    if exp < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Reset token has expired.")

    user = db.query(User).filter(User.id == record.user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")

    user.password_hash = hash_password(payload.new_password)
    record.used_at = datetime.now(timezone.utc)
    log_activity(db, user.id, "Password reset completed", "user", user.id)
    db.commit()
    return {"message": "Password updated successfully. You can now sign in with your new password."}


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(payload.current_password, current_user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    current_user.password_hash = hash_password(payload.new_password)
    log_activity(db, current_user.id, "Password changed", "user", current_user.id)
    db.commit()
    return {"message": "Password changed successfully."}


@router.get("/export-data")
def export_my_data(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Trust feature: let users export all personal data in JSON format."""
    profile = db.query(UserProfile).filter(UserProfile.user_id == current_user.id).first()
    return {
        "user": to_dict(current_user, exclude={"password_hash"}),
        "profile": to_dict(profile) if profile else None,
        "education": [to_dict(x) for x in db.query(Education).filter(Education.user_id == current_user.id).all()],
        "skills": [to_dict(x) for x in db.query(Skill).filter(Skill.user_id == current_user.id).all()],
        "experience": [to_dict(x) for x in db.query(Experience).filter(Experience.user_id == current_user.id).all()],
        "projects": [to_dict(x) for x in db.query(Project).filter(Project.user_id == current_user.id).all()],
        "certifications": [to_dict(x) for x in db.query(Certification).filter(Certification.user_id == current_user.id).all()],
        "resumes": [to_dict(x, exclude={"storage_path"}) for x in db.query(Resume).filter(Resume.user_id == current_user.id).all()],
        "job_descriptions": [to_dict(x) for x in db.query(JobDescription).filter(JobDescription.user_id == current_user.id).all()],
        "applications": [to_dict(x) for x in db.query(ApplicationRecord).filter(ApplicationRecord.user_id == current_user.id).all()],
    }


@router.delete("/account")
def delete_account(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Trust rule: your data is fully deletable."""
    # Delete uploaded files belonging to this user
    import os
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).all()
    for r in resumes:
        if r.storage_path and os.path.exists(r.storage_path):
            try:
                os.remove(r.storage_path)
            except OSError:
                pass
    db.delete(current_user)
    db.commit()
    return {"message": "Your account and all associated data have been permanently deleted."}

