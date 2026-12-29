"""Master Career Profile, Career Direction Profiles & CRUD for Education, Skills, Experience, Projects, Certifications."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    CareerProfile,
    Certification,
    Education,
    Experience,
    Project,
    Skill,
    User,
)
from ..schemas import (
    CareerProfileIn,
    CertificationIn,
    EducationIn,
    ExperienceIn,
    ProjectIn,
    SkillIn,
    UserProfileUpdate,
)
from ..security import get_current_user
from .helpers import compute_profile_completion, ensure_profile, log_activity, to_dict

router = APIRouter(prefix="/api/profile", tags=["Profile"])


@router.get("")
def get_full_profile(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prof = ensure_profile(db, current_user)
    db.commit()
    return {
        "user": to_dict(current_user, exclude={"password_hash"}),
        "profile": to_dict(prof),
        "completion_percent": compute_profile_completion(db, current_user),
        "career_profiles": [to_dict(x) for x in db.query(CareerProfile).filter(CareerProfile.user_id == current_user.id).order_by(CareerProfile.id.desc()).all()],
        "education": [to_dict(x) for x in db.query(Education).filter(Education.user_id == current_user.id).order_by(Education.id.desc()).all()],
        "skills": [to_dict(x) for x in db.query(Skill).filter(Skill.user_id == current_user.id).order_by(Skill.category, Skill.name).all()],
        "experience": [to_dict(x) for x in db.query(Experience).filter(Experience.user_id == current_user.id).order_by(Experience.id.desc()).all()],
        "projects": [to_dict(x) for x in db.query(Project).filter(Project.user_id == current_user.id).order_by(Project.id.desc()).all()],
        "certifications": [to_dict(x) for x in db.query(Certification).filter(Certification.user_id == current_user.id).order_by(Certification.id.desc()).all()],
    }


@router.put("")
def update_profile(
    payload: UserProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    prof = ensure_profile(db, current_user)
    if payload.full_name and payload.full_name.strip():
        current_user.full_name = payload.full_name.strip()
    prof.phone = payload.phone.strip()
    prof.location = payload.location.strip()
    prof.headline = payload.headline.strip()
    prof.summary = payload.summary.strip()
    prof.linkedin_url = payload.linkedin_url.strip()
    prof.github_url = payload.github_url.strip()
    prof.portfolio_url = payload.portfolio_url.strip()
    prof.experience_level = payload.experience_level.strip() or "Fresher / Student"
    prof.preferred_roles = [r.strip() for r in payload.preferred_roles if r.strip()]
    prof.preferred_locations = [l.strip() for l in payload.preferred_locations if l.strip()]
    prof.career_interests = [c.strip() for c in payload.career_interests if c.strip()]
    prof.source_origin = "user_supplied"
    log_activity(db, current_user.id, "Updated master profile", "profile", prof.id)
    db.commit()
    return {"profile": to_dict(prof), "completion_percent": compute_profile_completion(db, current_user)}


# --- Career Direction Profiles (Premium A) ---
@router.post("/career-profiles")
def create_career_profile(payload: CareerProfileIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if payload.is_default:
        db.query(CareerProfile).filter(CareerProfile.user_id == current_user.id).update({"is_default": False})
    item = CareerProfile(user_id=current_user.id, **payload.model_dump())
    db.add(item)
    log_activity(db, current_user.id, f"Created career profile: {payload.name}", "career_profile")
    db.commit()
    db.refresh(item)
    return to_dict(item)


@router.delete("/career-profiles/{item_id}")
def delete_career_profile(item_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(CareerProfile).filter(CareerProfile.id == item_id, CareerProfile.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Career profile not found.")
    db.delete(item)
    db.commit()
    return {"deleted": item_id}


# --- Education ---
@router.post("/education")
def add_education(payload: EducationIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = Education(user_id=current_user.id, source_origin="user_supplied", **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return to_dict(item)


@router.delete("/education/{item_id}")
def delete_education(item_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(Education).filter(Education.id == item_id, Education.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Education record not found.")
    db.delete(item)
    db.commit()
    return {"deleted": item_id}


# --- Skills ---
@router.post("/skills")
def add_skill(payload: SkillIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    name = payload.name.strip()
    existing = db.query(Skill).filter(Skill.user_id == current_user.id, Skill.name == name).first()
    if existing:
        existing.category = payload.category
        existing.proficiency = payload.proficiency
        db.commit()
        db.refresh(existing)
        return to_dict(existing)
    item = Skill(user_id=current_user.id, name=name, category=payload.category, proficiency=payload.proficiency, source_origin="user_supplied")
    db.add(item)
    db.commit()
    db.refresh(item)
    return to_dict(item)


@router.delete("/skills/{item_id}")
def delete_skill(item_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(Skill).filter(Skill.id == item_id, Skill.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Skill not found.")
    db.delete(item)
    db.commit()
    return {"deleted": item_id}


# --- Experience ---
@router.post("/experience")
def add_experience(payload: ExperienceIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = Experience(user_id=current_user.id, source_origin="user_supplied", **payload.model_dump())
    db.add(item)
    log_activity(db, current_user.id, f"Added experience: {payload.role} @ {payload.company}", "experience")
    db.commit()
    db.refresh(item)
    return to_dict(item)


@router.delete("/experience/{item_id}")
def delete_experience(item_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(Experience).filter(Experience.id == item_id, Experience.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Experience record not found.")
    db.delete(item)
    db.commit()
    return {"deleted": item_id}


# --- Projects ---
@router.post("/projects")
def add_project(payload: ProjectIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = Project(user_id=current_user.id, source_origin="user_supplied", **payload.model_dump())
    db.add(item)
    log_activity(db, current_user.id, f"Added project: {payload.title}", "project")
    db.commit()
    db.refresh(item)
    return to_dict(item)


@router.delete("/projects/{item_id}")
def delete_project(item_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(Project).filter(Project.id == item_id, Project.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Project not found.")
    db.delete(item)
    db.commit()
    return {"deleted": item_id}


# --- Certifications ---
@router.post("/certifications")
def add_certification(payload: CertificationIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = Certification(user_id=current_user.id, source_origin="user_supplied", **payload.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    return to_dict(item)


@router.delete("/certifications/{item_id}")
def delete_certification(item_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(Certification).filter(Certification.id == item_id, Certification.user_id == current_user.id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Certification not found.")
    db.delete(item)
    db.commit()
    return {"deleted": item_id}

