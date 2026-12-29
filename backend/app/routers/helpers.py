"""Shared router helpers: serialization, activity logging, notifications, profile completion."""
from __future__ import annotations

from typing import Any, Dict

from sqlalchemy.orm import Session

from ..models import (
    Certification,
    Education,
    Experience,
    Notification,
    Project,
    Skill,
    User,
    UserActivityHistory,
    UserProfile,
)


def log_activity(db: Session, user_id: int, action: str, entity_type: str = "", entity_id: int | None = None, details: str = "") -> None:
    db.add(
        UserActivityHistory(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            details=details[:500],
        )
    )


def notify(db: Session, user_id: int, title: str, message: str, kind: str = "info", link: str = "") -> None:
    db.add(
        Notification(
            user_id=user_id,
            title=title[:200],
            message=message[:600],
            kind=kind,
            link=link,
        )
    )


def ensure_profile(db: Session, user: User) -> UserProfile:
    prof = db.query(UserProfile).filter(UserProfile.user_id == user.id).first()
    if not prof:
        prof = UserProfile(user_id=user.id)
        db.add(prof)
        db.flush()
    return prof


def compute_profile_completion(db: Session, user: User) -> int:
    prof = ensure_profile(db, user)
    score = 0
    if user.full_name:
        score += 10
    if prof.phone or prof.location:
        score += 10
    if prof.headline or prof.summary:
        score += 10
    if prof.preferred_roles:
        score += 10
    if prof.linkedin_url or prof.github_url or prof.portfolio_url:
        score += 10
    if db.query(Education).filter(Education.user_id == user.id).count() > 0:
        score += 12
    if db.query(Skill).filter(Skill.user_id == user.id).count() >= 3:
        score += 13
    if db.query(Project).filter(Project.user_id == user.id).count() > 0:
        score += 13
    if db.query(Experience).filter(Experience.user_id == user.id).count() > 0:
        score += 7
    if db.query(Certification).filter(Certification.user_id == user.id).count() > 0:
        score += 5
    return min(100, score)


def to_dict(obj: Any, exclude: set[str] | None = None) -> Dict[str, Any]:
    skip = exclude or set()
    data: Dict[str, Any] = {}
    for col in obj.__table__.columns:
        if col.name in skip:
            continue
        val = getattr(obj, col.name)
        if hasattr(val, "isoformat"):
            data[col.name] = val.isoformat()
        else:
            data[col.name] = val
    return data

