"""AI Resume Tailoring, Evidence Guard Enforcement, Approval Workflow & Version Commit endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import (
    JobDescription,
    JobMatchResult,
    Resume,
    ResumeAnalysisReport,
    ResumeSuggestion,
    ResumeVersion,
    User,
)
from ..schemas import (
    CommitVersionRequest,
    GenerateSuggestionsRequest,
    SuggestionActionRequest,
)
from ..security import get_current_user
from ..services.evidence_guard import check_evidence
from ..services.resume_analyzer import analyze_resume
from ..services.resume_parser import parse_resume_structured, structured_to_text
from ..services.resume_tailor import apply_accepted_suggestions, generate_tailoring_suggestions
from .helpers import log_activity, notify, to_dict

router = APIRouter(prefix="/api/tailor", tags=["Resume Tailoring"])


@router.post("/generate")
def generate_suggestions(
    payload: GenerateSuggestionsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    jd_extracted = None
    match_result = None
    if payload.job_description_id:
        jd = db.query(JobDescription).filter(
            JobDescription.id == payload.job_description_id,
            JobDescription.user_id == current_user.id,
        ).first()
        if not jd:
            raise HTTPException(status_code=404, detail="Job description not found.")
        jd_extracted = jd.extracted_data or {}
        mr = (
            db.query(JobMatchResult)
            .filter(
                JobMatchResult.user_id == current_user.id,
                JobMatchResult.resume_id == resume.id,
                JobMatchResult.job_description_id == jd.id,
            )
            .order_by(JobMatchResult.id.desc())
            .first()
        )
        if mr:
            match_result = to_dict(mr)

    parsed = resume.parsed_data or parse_resume_structured(resume.raw_text)
    batch_id, suggestions, source, notice = generate_tailoring_suggestions(
        parsed_resume=parsed,
        raw_resume_text=resume.raw_text,
        jd_extracted=jd_extracted,
        match_result=match_result,
        levels=payload.levels,
        use_llm=payload.use_llm,
        prompt_version=settings.PROMPT_VERSION_TAILOR,
    )

    saved = []
    for sug in suggestions:
        row = ResumeSuggestion(
            user_id=current_user.id,
            resume_id=resume.id,
            job_description_id=payload.job_description_id,
            batch_id=batch_id,
            section=sug["section"],
            target_key=sug.get("target_key", ""),
            level=sug["level"],
            title=sug.get("title", ""),
            original_content=sug["original_content"],
            suggested_content=sug["suggested_content"],
            reason=sug["reason"],
            expected_benefit=sug["expected_benefit"],
            evidence_status=sug["evidence_status"],
            flagged_items=sug["flagged_items"],
            prompt_version=sug["prompt_version"],
            generation_source=sug.get("generation_source", "rule_based"),
            status="pending",
            source_origin="ai_suggested",
        )
        db.add(row)
        saved.append(row)

    log_activity(db, current_user.id, f"Generated {len(saved)} tailoring suggestion(s)", "tailor", resume.id, f"source={source}")
    db.commit()
    for row in saved:
        db.refresh(row)

    return {
        "batch_id": batch_id,
        "generation_source": source,
        "notice": notice,
        "flagged_count": sum(1 for s in saved if s.evidence_status == "needs_confirmation"),
        "suggestions": [to_dict(s) for s in saved],
    }


@router.get("/suggestions")
def list_suggestions(
    resume_id: int = Query(...),
    job_description_id: int | None = Query(None),
    batch_id: str | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(ResumeSuggestion).filter(
        ResumeSuggestion.user_id == current_user.id,
        ResumeSuggestion.resume_id == resume_id,
    )
    if job_description_id is not None:
        q = q.filter(ResumeSuggestion.job_description_id == job_description_id)
    if batch_id:
        q = q.filter(ResumeSuggestion.batch_id == batch_id)
    rows = q.order_by(ResumeSuggestion.created_at.desc(), ResumeSuggestion.id.asc()).limit(60).all()
    return [to_dict(r) for r in rows]


@router.patch("/suggestions/{suggestion_id}")
def update_suggestion(
    suggestion_id: int,
    payload: SuggestionActionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Accept, reject, or manually edit a suggestion — Evidence Guard blocks unverified new facts!"""
    sug = db.query(ResumeSuggestion).filter(
        ResumeSuggestion.id == suggestion_id,
        ResumeSuggestion.user_id == current_user.id,
    ).first()
    if not sug:
        raise HTTPException(status_code=404, detail="Suggestion not found.")

    resume = db.query(Resume).filter(Resume.id == sug.resume_id, Resume.user_id == current_user.id).first()
    source_text = f"{resume.raw_text}\n{structured_to_text(resume.parsed_data or {})}" if resume else ""

    text_to_check = payload.edited_content if payload.edited_content is not None else sug.suggested_content
    guard = check_evidence(text_to_check, source_evidence_text=source_text, original_text=sug.original_content)

    # Hard guardrail: refuse accepting flagged items unless user explicitly confirms them!
    if payload.status == "accepted" and guard["evidence_status"] == "needs_confirmation" and not payload.confirm_evidence:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "EVIDENCE_CONFIRMATION_REQUIRED",
                "message": "Evidence Guard blocked this change because it introduces unverified numbers, placeholders, skills, or claims. Edit it to match your real facts or explicitly confirm it is true.",
                "flagged_items": guard["flagged_items"],
            },
        )

    if payload.edited_content is not None:
        sug.edited_content = payload.edited_content
    sug.flagged_items = guard["flagged_items"]

    if guard["evidence_status"] == "needs_confirmation" and payload.confirm_evidence:
        sug.evidence_status = "confirmed"
        sug.confirmation_note = payload.confirmation_note.strip()[:500] or "User confirmed this claim is factual and defensible."
    else:
        sug.evidence_status = guard["evidence_status"]

    sug.status = payload.status
    sug.source_origin = "user_approved" if payload.status == "accepted" else sug.source_origin
    db.commit()
    db.refresh(sug)
    return to_dict(sug)


@router.post("/commit")
def commit_tailored_version(
    payload: CommitVersionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Build and save a NEW resume version from accepted suggestions. Never silently overwrites master!"""
    resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    if payload.override_master and not payload.explicit_master_approval:
        raise HTTPException(
            status_code=400,
            detail="Explicit user approval is required before updating your original master resume.",
        )

    q = db.query(ResumeSuggestion).filter(
        ResumeSuggestion.user_id == current_user.id,
        ResumeSuggestion.resume_id == resume.id,
        ResumeSuggestion.status == "accepted",
    )
    if payload.batch_id:
        q = q.filter(ResumeSuggestion.batch_id == payload.batch_id)
    elif payload.job_description_id is not None:
        q = q.filter(ResumeSuggestion.job_description_id == payload.job_description_id)

    accepted = q.order_by(ResumeSuggestion.id.asc()).all()
    if not accepted:
        raise HTTPException(status_code=400, detail="Accept at least one verified suggestion before saving a new version.")

    # Double-check none of the accepted items are still unconfirmed
    for s in accepted:
        if s.evidence_status == "needs_confirmation":
            raise HTTPException(
                status_code=409,
                detail=f"Suggestion '{s.title}' still requires Evidence Guard confirmation before saving.",
            )

    base = resume.parsed_data or parse_resume_structured(resume.raw_text)
    updated_structured = apply_accepted_suggestions(base, accepted)
    rendered = structured_to_text(updated_structured)
    analysis = analyze_resume(rendered, updated_structured, target_field=payload.target_role or "Software Engineer")

    version_count = db.query(ResumeVersion).filter(ResumeVersion.resume_id == resume.id, ResumeVersion.user_id == current_user.id).count()
    version = ResumeVersion(
        user_id=current_user.id,
        resume_id=resume.id,
        job_description_id=payload.job_description_id,
        version_number=version_count + 1,
        label=payload.label.strip()[:200],
        version_type=payload.version_type,
        target_company=payload.target_company.strip()[:200],
        target_role=payload.target_role.strip()[:200],
        structured_content=updated_structured,
        rendered_text=rendered,
        estimated_score=analysis["overall_score"],
        source_origin="user_approved",
        is_master_snapshot=bool(payload.override_master and payload.explicit_master_approval),
    )
    db.add(version)
    db.flush()

    db.add(
        ResumeAnalysisReport(
            user_id=current_user.id,
            resume_id=resume.id,
            resume_version_id=version.id,
            **analysis,
        )
    )

    if payload.override_master and payload.explicit_master_approval:
        resume.parsed_data = updated_structured
        resume.raw_text = rendered

    notify(
        db,
        current_user.id,
        f"Saved resume version v{version.version_number}",
        f"'{version.label}' saved with {len(accepted)} approved change(s). Estimated score: {analysis['overall_score']}/100.",
        kind="success",
        link="/history",
    )
    log_activity(db, current_user.id, f"Saved tailored version: {version.label}", "resume_version", version.id)
    db.commit()
    db.refresh(version)

    return {
        "version": to_dict(version),
        "analysis": analysis,
        "applied_count": len(accepted),
    }

