"""Job Description Analyzer, Proven/Claimed/Missing Matching & Skill Gap Roadmap endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import (
    JobDescription,
    JobMatchResult,
    Resume,
    ResumeVersion,
    Skill,
    SkillGapReport,
    User,
)
from ..schemas import JobDescriptionCreate, JobMatchRequest, SkillGapToggleRequest
from ..security import get_current_user
from ..services.jd_parser import parse_job_description
from ..services.job_matcher import match_resume_to_job
from ..services.resume_parser import extract_resume_text, parse_resume_structured, structured_to_text
from ..services.skill_gap import build_skill_gap_report
from .helpers import log_activity, notify, to_dict

router = APIRouter(prefix="/api/jobs", tags=["Jobs & Matching"])


@router.post("")
def create_job_description(
    payload: JobDescriptionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    extracted = parse_job_description(
        payload.raw_text,
        title_override=payload.title,
        company_override=payload.company,
        location_override=payload.location,
    )
    jd = JobDescription(
        user_id=current_user.id,
        title=extracted["title"][:250],
        company=extracted["company"][:200],
        location=extracted["location"][:200],
        source_url=(payload.source_url or "").strip()[:500],
        raw_text=payload.raw_text.strip(),
        extracted_data=extracted,
        is_saved=payload.is_saved,
    )
    db.add(jd)
    db.flush()
    log_activity(db, current_user.id, f"Added job description: {jd.title}", "job_description", jd.id)
    db.commit()
    db.refresh(jd)
    return to_dict(jd)


@router.post("/upload")
async def upload_job_description(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    data = await file.read()
    raw_text, _ft, status, warnings = extract_resume_text(file.filename or "jd.txt", data)
    if status == "failed":
        raise HTTPException(status_code=422, detail={"message": "Could not extract JD text.", "warnings": warnings})
    extracted = parse_job_description(raw_text)
    jd = JobDescription(
        user_id=current_user.id,
        title=extracted["title"][:250],
        company=extracted["company"][:200],
        location=extracted["location"][:200],
        raw_text=raw_text,
        extracted_data=extracted,
        is_saved=True,
    )
    db.add(jd)
    db.flush()
    log_activity(db, current_user.id, f"Uploaded job description: {jd.title}", "job_description", jd.id)
    db.commit()
    db.refresh(jd)
    return to_dict(jd)


@router.get("")
def list_jobs(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jobs = (
        db.query(JobDescription)
        .filter(JobDescription.user_id == current_user.id)
        .order_by(JobDescription.created_at.desc())
        .all()
    )
    out = []
    for j in jobs:
        latest_match = (
            db.query(JobMatchResult)
            .filter(JobMatchResult.job_description_id == j.id, JobMatchResult.user_id == current_user.id)
            .order_by(JobMatchResult.id.desc())
            .first()
        )
        d = to_dict(j)
        d["latest_match"] = to_dict(latest_match) if latest_match else None
        out.append(d)
    return out


@router.post("/match")
def match_job(
    payload: JobMatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    jd = db.query(JobDescription).filter(JobDescription.id == payload.job_description_id, JobDescription.user_id == current_user.id).first()
    if not jd:
        raise HTTPException(status_code=404, detail="Job description not found.")

    parsed = resume.parsed_data or parse_resume_structured(resume.raw_text)
    raw_text = resume.raw_text
    if payload.resume_version_id:
        ver = db.query(ResumeVersion).filter(
            ResumeVersion.id == payload.resume_version_id,
            ResumeVersion.user_id == current_user.id,
        ).first()
        if not ver:
            raise HTTPException(status_code=404, detail="Resume version not found.")
        parsed = ver.structured_content or parsed
        raw_text = ver.rendered_text or structured_to_text(parsed)

    profile_skills = [s.name for s in db.query(Skill).filter(Skill.user_id == current_user.id).all()]
    match_data = match_resume_to_job(
        parsed_resume=parsed,
        raw_resume_text=raw_text,
        profile_skills=profile_skills,
        jd_extracted=jd.extracted_data or {},
        jd_raw_text=jd.raw_text,
    )

    match_row = JobMatchResult(
        user_id=current_user.id,
        resume_id=resume.id,
        resume_version_id=payload.resume_version_id,
        job_description_id=jd.id,
        **match_data,
    )
    db.add(match_row)

    # Also refresh/create the Skill Gap Report automatically!
    gap_data = build_skill_gap_report(match_data)
    existing_gap = (
        db.query(SkillGapReport)
        .filter(
            SkillGapReport.user_id == current_user.id,
            SkillGapReport.job_description_id == jd.id,
        )
        .order_by(SkillGapReport.id.desc())
        .first()
    )
    if existing_gap:
        # Preserve completed toggles
        prev_done = {r["skill"]: r.get("completed", False) for r in (existing_gap.roadmap or [])}
        for r in gap_data["roadmap"]:
            if r["skill"] in prev_done:
                r["completed"] = prev_done[r["skill"]]
        done_count = sum(1 for r in gap_data["roadmap"] if r["completed"])
        gap_data["progress_percent"] = round((done_count / max(1, len(gap_data["roadmap"]))) * 100.0, 1) if gap_data["roadmap"] else 100.0
        for k, v in gap_data.items():
            setattr(existing_gap, k, v)
        existing_gap.resume_id = resume.id
        gap_row = existing_gap
    else:
        gap_row = SkillGapReport(
            user_id=current_user.id,
            resume_id=resume.id,
            job_description_id=jd.id,
            **gap_data,
        )
        db.add(gap_row)

    notify(
        db,
        current_user.id,
        f"Job match complete: {match_data['compatibility_score']}%",
        f"{jd.title}: {len(match_data['proven_skills'])} proven, {len(match_data['claimed_skills'])} claimed-only, {len(match_data['missing_skills'])} missing.",
        kind="info",
        link="/matcher",
    )
    log_activity(db, current_user.id, f"Matched resume to '{jd.title}' ({match_data['compatibility_score']}%)", "job_match", jd.id)
    db.commit()
    db.refresh(match_row)
    db.refresh(gap_row)

    return {
        "match": to_dict(match_row),
        "skill_gap": to_dict(gap_row),
        "job": to_dict(jd),
    }


@router.get("/skill-gaps")
def list_skill_gaps(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reports = (
        db.query(SkillGapReport)
        .filter(SkillGapReport.user_id == current_user.id)
        .order_by(SkillGapReport.updated_at.desc())
        .all()
    )
    out = []
    for g in reports:
        jd = db.query(JobDescription).filter(JobDescription.id == g.job_description_id).first()
        d = to_dict(g)
        d["job_title"] = jd.title if jd else "Target Role"
        d["company"] = jd.company if jd else ""
        out.append(d)
    return out


@router.patch("/skill-gaps/{gap_id}/toggle")
def toggle_skill_gap_item(
    gap_id: int,
    payload: SkillGapToggleRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    gap = db.query(SkillGapReport).filter(SkillGapReport.id == gap_id, SkillGapReport.user_id == current_user.id).first()
    if not gap:
        raise HTTPException(status_code=404, detail="Skill gap report not found.")
    roadmap = [dict(r) for r in (gap.roadmap or [])]
    for r in roadmap:
        if r.get("skill", "").lower() == payload.skill.strip().lower():
            r["completed"] = payload.completed
    gap.roadmap = roadmap
    done = sum(1 for r in roadmap if r.get("completed"))
    gap.progress_percent = round((done / max(1, len(roadmap))) * 100.0, 1) if roadmap else 100.0
    db.commit()
    db.refresh(gap)
    return to_dict(gap)


@router.get("/matches")
def list_matches(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(JobMatchResult)
        .filter(JobMatchResult.user_id == current_user.id)
        .order_by(JobMatchResult.created_at.desc())
        .limit(30)
        .all()
    )
    out = []
    for m in rows:
        jd = db.query(JobDescription).filter(JobDescription.id == m.job_description_id).first()
        d = to_dict(m)
        d["job_title"] = jd.title if jd else "Job"
        d["company"] = jd.company if jd else ""
        out.append(d)
    return out


@router.delete("/{job_id}")
def delete_job(job_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    jd = db.query(JobDescription).filter(JobDescription.id == job_id, JobDescription.user_id == current_user.id).first()
    if not jd:
        raise HTTPException(status_code=404, detail="Job description not found.")
    db.delete(jd)
    db.commit()
    return {"deleted": job_id}

