"""Dashboard overview, notifications, recommendations, AI assistant chat, and system settings status."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import (
    ApplicationRecord,
    AssistantMessage,
    Education,
    Experience,
    JobDescription,
    JobMatchResult,
    Notification,
    Project,
    Resume,
    ResumeAnalysisReport,
    ResumeVersion,
    Skill,
    SkillGapReport,
    User,
    UserActivityHistory,
)
from ..schemas import AssistantChatRequest
from ..security import get_current_user
from ..services.assistant import answer_assistant_question
from ..services.recommender import recommend_roles
from .helpers import compute_profile_completion, ensure_profile, to_dict

router = APIRouter(prefix="/api", tags=["Dashboard & Intelligence"])


@router.get("/dashboard")
def get_dashboard(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prof = ensure_profile(db, current_user)
    completion = compute_profile_completion(db, current_user)

    resumes_count = db.query(Resume).filter(Resume.user_id == current_user.id).count()
    versions_count = db.query(ResumeVersion).filter(ResumeVersion.user_id == current_user.id).count()
    recent_analyses = (
        db.query(ResumeAnalysisReport)
        .filter(ResumeAnalysisReport.user_id == current_user.id)
        .order_by(ResumeAnalysisReport.created_at.desc())
        .limit(5)
        .all()
    )
    recent_matches = (
        db.query(JobMatchResult)
        .filter(JobMatchResult.user_id == current_user.id)
        .order_by(JobMatchResult.created_at.desc())
        .limit(5)
        .all()
    )
    matches_out = []
    for m in recent_matches:
        jd = db.query(JobDescription).filter(JobDescription.id == m.job_description_id).first()
        matches_out.append({
            "id": m.id,
            "job_description_id": m.job_description_id,
            "job_title": jd.title if jd else "Role",
            "company": jd.company if jd else "",
            "compatibility_score": m.compatibility_score,
            "proven_count": len(m.proven_skills or []),
            "claimed_count": len(m.claimed_skills or []),
            "missing_count": len(m.missing_skills or []),
            "created_at": m.created_at.isoformat(),
        })

    saved_jobs = (
        db.query(JobDescription)
        .filter(JobDescription.user_id == current_user.id, JobDescription.is_saved.is_(True))
        .order_by(JobDescription.created_at.desc())
        .limit(5)
        .all()
    )
    apps = db.query(ApplicationRecord).filter(ApplicationRecord.user_id == current_user.id).all()
    upcoming_interviews = [
        to_dict(a)
        for a in apps
        if a.interview_date and a.status not in {"Selected", "Rejected"}
    ]
    app_overview = {
        "total": len(apps),
        "applied": sum(1 for a in apps if a.status in {"Applied", "Assessment", "Interview", "Selected", "Rejected"}),
        "interviews": sum(1 for a in apps if a.status in {"Assessment", "Interview"}),
        "selected": sum(1 for a in apps if a.status == "Selected"),
        "pending_follow_ups": sum(1 for a in apps if a.follow_up_date and a.status not in {"Selected", "Rejected"}),
    }

    gaps = db.query(SkillGapReport).filter(SkillGapReport.user_id == current_user.id).all()
    avg_skill_progress = round(sum(g.progress_percent for g in gaps) / len(gaps), 1) if gaps else 0.0

    activities = (
        db.query(UserActivityHistory)
        .filter(UserActivityHistory.user_id == current_user.id)
        .order_by(UserActivityHistory.created_at.desc())
        .limit(8)
        .all()
    )
    unread_notifs = db.query(Notification).filter(Notification.user_id == current_user.id, Notification.is_read.is_(False)).count()

    return {
        "user": to_dict(current_user, exclude={"password_hash"}),
        "profile_completion": completion,
        "latest_score": recent_analyses[0].overall_score if recent_analyses else None,
        "latest_score_field": recent_analyses[0].target_field if recent_analyses else None,
        "resumes_count": resumes_count,
        "versions_count": versions_count,
        "recent_analyses": [
            {
                "id": a.id,
                "resume_id": a.resume_id,
                "target_field": a.target_field,
                "overall_score": a.overall_score,
                "created_at": a.created_at.isoformat(),
            }
            for a in recent_analyses
        ],
        "recent_matches": matches_out,
        "saved_jobs": [{"id": j.id, "title": j.title, "company": j.company, "location": j.location} for j in saved_jobs],
        "applications_overview": app_overview,
        "upcoming_interviews": upcoming_interviews[:5],
        "skill_progress": avg_skill_progress,
        "activities": [to_dict(a) for a in activities],
        "unread_notifications": unread_notifs,
        "headline": prof.headline,
        "experience_level": prof.experience_level,
    }


@router.get("/recommendations")
def get_role_recommendations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    prof = ensure_profile(db, current_user)
    skill_names = [s.name for s in db.query(Skill).filter(Skill.user_id == current_user.id).all()]
    latest_resume = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.is_master.desc(), Resume.id.desc()).first()
    if latest_resume and latest_resume.parsed_data:
        skill_names = list(set(skill_names + [str(s) for s in (latest_resume.parsed_data.get("skills") or [])]))
    edu_fields = [f"{e.degree} {e.field_of_study}" for e in db.query(Education).filter(Education.user_id == current_user.id).all()]
    exp_count = db.query(Experience).filter(Experience.user_id == current_user.id).count()
    proj_count = db.query(Project).filter(Project.user_id == current_user.id).count()
    if latest_resume and latest_resume.parsed_data:
        exp_count = max(exp_count, len(latest_resume.parsed_data.get("experience") or []))
        proj_count = max(proj_count, len(latest_resume.parsed_data.get("projects") or []))

    return {
        "recommendations": recommend_roles(
            user_skills=skill_names,
            education_fields=edu_fields,
            experience_level=prof.experience_level,
            experience_count=exp_count,
            project_count=proj_count,
            preferred_roles=prof.preferred_roles or [],
            preferred_locations=prof.preferred_locations or [],
            career_interests=prof.career_interests or [],
        )
    }


@router.get("/notifications")
def list_notifications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(20)
        .all()
    )
    return [to_dict(r) for r in rows]


@router.post("/notifications/{notif_id}/read")
def mark_notification_read(notif_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).filter(Notification.id == notif_id, Notification.user_id == current_user.id).first()
    if not n:
        raise HTTPException(status_code=404, detail="Notification not found.")
    n.is_read = True
    db.commit()
    return {"ok": True}


@router.post("/notifications/read-all")
def mark_all_notifications_read(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(Notification).filter(Notification.user_id == current_user.id).update({"is_read": True})
    db.commit()
    return {"ok": True}


@router.get("/assistant/history")
def assistant_history(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    msgs = (
        db.query(AssistantMessage)
        .filter(AssistantMessage.user_id == current_user.id)
        .order_by(AssistantMessage.id.asc())
        .limit(40)
        .all()
    )
    return [to_dict(m) for m in msgs]


@router.post("/assistant/chat")
def assistant_chat(payload: AssistantChatRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = None
    if payload.resume_id:
        resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        resume = db.query(Resume).filter(Resume.user_id == current_user.id).order_by(Resume.is_master.desc(), Resume.id.desc()).first()

    jd = None
    if payload.job_description_id:
        jd = db.query(JobDescription).filter(JobDescription.id == payload.job_description_id, JobDescription.user_id == current_user.id).first()
    if not jd:
        jd = db.query(JobDescription).filter(JobDescription.user_id == current_user.id).order_by(JobDescription.id.desc()).first()

    latest_analysis = None
    if resume:
        ar = db.query(ResumeAnalysisReport).filter(ResumeAnalysisReport.resume_id == resume.id, ResumeAnalysisReport.user_id == current_user.id).order_by(ResumeAnalysisReport.id.desc()).first()
        latest_analysis = to_dict(ar) if ar else None

    latest_match = None
    if resume and jd:
        mr = db.query(JobMatchResult).filter(
            JobMatchResult.user_id == current_user.id,
            JobMatchResult.resume_id == resume.id,
            JobMatchResult.job_description_id == jd.id,
        ).order_by(JobMatchResult.id.desc()).first()
        latest_match = to_dict(mr) if mr else None

    db.add(AssistantMessage(
        user_id=current_user.id,
        resume_id=resume.id if resume else None,
        job_description_id=jd.id if jd else None,
        role="user",
        content=payload.message.strip(),
    ))

    reply_text, source = answer_assistant_question(
        user_message=payload.message,
        resume_parsed=resume.parsed_data if resume else None,
        latest_analysis=latest_analysis,
        latest_match=latest_match,
        jd_extracted=jd.extracted_data if jd else None,
    )

    msg = AssistantMessage(
        user_id=current_user.id,
        resume_id=resume.id if resume else None,
        job_description_id=jd.id if jd else None,
        role="assistant",
        content=reply_text,
        meta={"source": source, "used_resume": bool(resume), "used_jd": bool(jd)},
    )
    db.add(msg)
    db.commit()
    db.refresh(msg)
    return to_dict(msg)


@router.get("/settings/status")
def system_status():
    settings = get_settings()
    return {
        "app_name": settings.APP_NAME,
        "tagline": settings.APP_TAGLINE,
        "database_dialect": "postgresql" if "postgres" in settings.DATABASE_URL.lower() else "sqlite",
        "llm_enabled": settings.llm_enabled,
        "llm_provider": settings.LLM_PROVIDER if settings.llm_enabled else "none (deterministic rule-based mode)",
        "llm_model": settings.LLM_MODEL if settings.llm_enabled else None,
        "smtp_configured": bool(settings.SMTP_HOST),
        "prompt_versions": {
            "analyzer": settings.PROMPT_VERSION_ANALYZER,
            "tailor": settings.PROMPT_VERSION_TAILOR,
            "interview": settings.PROMPT_VERSION_INTERVIEW,
            "assistant": settings.PROMPT_VERSION_ASSISTANT,
        },
        "trust_guarantees": [
            "Every score point shows the rule, the evidence found, and the fix.",
            "No 'pass every ATS' claims — scores are transparent estimates.",
            "Evidence Guard blocks invented numbers, skills, or claims until you confirm them.",
            "Job requirements are separated into Proven, Claimed, and Missing.",
            "Original master resume is never overwritten without explicit approval.",
            "Your account data can be exported as JSON or permanently deleted anytime.",
        ],
    }

