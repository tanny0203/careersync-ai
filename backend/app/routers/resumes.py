"""Resume upload, parsing, editable review, transparent analysis, version history, comparison, restore & export."""
from __future__ import annotations

import os
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import Response
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import (
    Certification,
    Education,
    Experience,
    Project,
    Resume,
    ResumeAnalysisReport,
    ResumeVersion,
    Skill,
    User,
)
from ..schemas import AnalyzeResumeRequest, ResumeParsedUpdate, ResumeTextCreate
from ..security import get_current_user
from ..services.resume_analyzer import analyze_resume
from ..services.resume_exporter import export_resume_docx, export_resume_pdf
from ..services.resume_parser import (
    extract_resume_text,
    parse_resume_structured,
    structured_to_text,
)
from .helpers import ensure_profile, log_activity, notify, to_dict

router = APIRouter(prefix="/api/resumes", tags=["Resumes"])

ALLOWED_EXTS = {"pdf", "docx", "txt"}


def _safe_filename(name: str) -> str:
    base = Path(name or "resume").name
    cleaned = re.sub(r"[^a-zA-Z0-9._\- ]+", "_", base)
    return cleaned[:100] or "resume"


def _create_resume_and_master_version(
    db: Session,
    user: User,
    title: str,
    raw_text: str,
    original_filename: str,
    file_type: str,
    storage_path: str,
    extraction_status: str,
    warnings: list[str],
    is_master: bool = True,
    career_profile_id: int | None = None,
) -> Resume:
    parsed = parse_resume_structured(raw_text) if extraction_status != "failed" else {}
    resume = Resume(
        user_id=user.id,
        career_profile_id=career_profile_id,
        title=title.strip()[:200],
        original_filename=original_filename,
        file_type=file_type,
        storage_path=storage_path,
        raw_text=raw_text,
        parsed_data=parsed,
        parsing_warnings=warnings,
        extraction_status=extraction_status,
        is_master=is_master,
    )
    db.add(resume)
    db.flush()

    if extraction_status != "failed":
        analysis = analyze_resume(raw_text, parsed, target_field="Software Engineer")
        version = ResumeVersion(
            user_id=user.id,
            resume_id=resume.id,
            version_number=1,
            label="Original Master Resume" if is_master else f"{title} (Original)",
            version_type="master",
            structured_content=parsed,
            rendered_text=raw_text,
            estimated_score=analysis["overall_score"],
            source_origin="extracted",
            is_master_snapshot=True,
        )
        db.add(version)
        db.flush()

        report = ResumeAnalysisReport(
            user_id=user.id,
            resume_id=resume.id,
            resume_version_id=version.id,
            **analysis,
        )
        db.add(report)
        notify(
            db,
            user.id,
            "Resume parsed & analyzed",
            f"'{resume.title}' scored {analysis['overall_score']}/100 (transparent estimate). Review each rule and fix in Resume Analyzer.",
            kind="success",
            link="/analyzer",
        )
    log_activity(db, user.id, f"Uploaded resume: {resume.title}", "resume", resume.id, f"status={extraction_status}")
    return resume


@router.post("/upload")
async def upload_resume(
    file: UploadFile = File(...),
    title: str = Form(""),
    is_master: bool = Form(True),
    career_profile_id: int | None = Form(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    orig_name = _safe_filename(file.filename or "resume.pdf")
    ext = orig_name.rsplit(".", 1)[-1].lower() if "." in orig_name else ""
    if ext not in ALLOWED_EXTS:
        raise HTTPException(
            status_code=400,
            detail="Unsupported file format. Please upload a PDF, DOCX, or TXT resume.",
        )

    data = await file.read()
    max_bytes = settings.MAX_UPLOAD_MB * 1024 * 1024
    if len(data) == 0:
        raise HTTPException(status_code=400, detail="Uploaded file is empty.")
    if len(data) > max_bytes:
        raise HTTPException(status_code=400, detail=f"File exceeds {settings.MAX_UPLOAD_MB} MB limit.")

    # Save file securely with random UUID prefix
    user_dir = settings.upload_path / f"user_{current_user.id}"
    user_dir.mkdir(parents=True, exist_ok=True)
    stored_path = user_dir / f"{uuid.uuid4().hex}_{orig_name}"
    stored_path.write_bytes(data)

    raw_text, file_type, extraction_status, warnings = extract_resume_text(orig_name, data)
    resume_title = title.strip() or Path(orig_name).stem.replace("_", " ").replace("-", " ").title()

    if extraction_status == "failed":
        # Explicitly inform the user rather than silently producing inaccurate results!
        raise HTTPException(
            status_code=422,
            detail={
                "message": "Could not extract readable text from this file.",
                "warnings": warnings,
                "suggestion": "Please upload a text-based PDF or DOCX file (not a scanned image), or paste your resume text directly.",
            },
        )

    resume = _create_resume_and_master_version(
        db=db,
        user=current_user,
        title=resume_title,
        raw_text=raw_text,
        original_filename=orig_name,
        file_type=file_type,
        storage_path=str(stored_path),
        extraction_status=extraction_status,
        warnings=warnings,
        is_master=is_master,
        career_profile_id=career_profile_id,
    )
    db.commit()
    db.refresh(resume)

    latest_report = (
        db.query(ResumeAnalysisReport)
        .filter(ResumeAnalysisReport.resume_id == resume.id, ResumeAnalysisReport.user_id == current_user.id)
        .order_by(ResumeAnalysisReport.id.desc())
        .first()
    )
    return {
        "resume": to_dict(resume, exclude={"storage_path"}),
        "latest_analysis": to_dict(latest_report) if latest_report else None,
    }


@router.post("/from-text")
def create_resume_from_text(
    payload: ResumeTextCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    raw_text = payload.raw_text.strip()
    if len(raw_text) < 30:
        raise HTTPException(status_code=400, detail="Resume text is too short to parse accurately.")
    resume = _create_resume_and_master_version(
        db=db,
        user=current_user,
        title=payload.title,
        raw_text=raw_text,
        original_filename="",
        file_type="text",
        storage_path="",
        extraction_status="success",
        warnings=[],
        is_master=payload.is_master,
        career_profile_id=payload.career_profile_id,
    )
    db.commit()
    db.refresh(resume)
    latest_report = (
        db.query(ResumeAnalysisReport)
        .filter(ResumeAnalysisReport.resume_id == resume.id, ResumeAnalysisReport.user_id == current_user.id)
        .order_by(ResumeAnalysisReport.id.desc())
        .first()
    )
    return {
        "resume": to_dict(resume, exclude={"storage_path"}),
        "latest_analysis": to_dict(latest_report) if latest_report else None,
    }


@router.get("")
def list_resumes(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.is_master.desc(), Resume.updated_at.desc())
        .all()
    )
    out = []
    for r in resumes:
        latest = (
            db.query(ResumeAnalysisReport)
            .filter(ResumeAnalysisReport.resume_id == r.id, ResumeAnalysisReport.user_id == current_user.id)
            .order_by(ResumeAnalysisReport.id.desc())
            .first()
        )
        v_count = db.query(ResumeVersion).filter(ResumeVersion.resume_id == r.id, ResumeVersion.user_id == current_user.id).count()
        d = to_dict(r, exclude={"storage_path"})
        d["latest_score"] = latest.overall_score if latest else None
        d["version_count"] = v_count
        out.append(d)
    return out


@router.get("/versions/all")
def list_all_versions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    versions = (
        db.query(ResumeVersion)
        .filter(ResumeVersion.user_id == current_user.id)
        .order_by(ResumeVersion.created_at.desc())
        .all()
    )
    return [to_dict(v) for v in versions]


@router.get("/versions/compare")
def compare_versions(
    version_a_id: int = Query(...),
    version_b_id: int = Query(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    va = db.query(ResumeVersion).filter(ResumeVersion.id == version_a_id, ResumeVersion.user_id == current_user.id).first()
    vb = db.query(ResumeVersion).filter(ResumeVersion.id == version_b_id, ResumeVersion.user_id == current_user.id).first()
    if not va or not vb:
        raise HTTPException(status_code=404, detail="One or both resume versions were not found.")

    sa = va.structured_content or {}
    sb = vb.structured_content or {}
    skills_a = set(str(s) for s in (sa.get("skills") or []))
    skills_b = set(str(s) for s in (sb.get("skills") or []))

    return {
        "version_a": to_dict(va),
        "version_b": to_dict(vb),
        "summary_changed": (sa.get("summary") or "") != (sb.get("summary") or ""),
        "skills_added": sorted(skills_b - skills_a),
        "skills_removed": sorted(skills_a - skills_b),
        "score_delta": round((vb.estimated_score or 0) - (va.estimated_score or 0), 1),
        "word_count_a": len((va.rendered_text or "").split()),
        "word_count_b": len((vb.rendered_text or "").split()),
        "section_order_a": sa.get("section_order") or [],
        "section_order_b": sb.get("section_order") or [],
    }


@router.post("/versions/{version_id}/restore")
def restore_version(
    version_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Restore an earlier version as a NEW snapshot (never overwrites original master)."""
    src = db.query(ResumeVersion).filter(ResumeVersion.id == version_id, ResumeVersion.user_id == current_user.id).first()
    if not src:
        raise HTTPException(status_code=404, detail="Resume version not found.")
    max_num = (
        db.query(ResumeVersion)
        .filter(ResumeVersion.resume_id == src.resume_id, ResumeVersion.user_id == current_user.id)
        .count()
    )
    restored = ResumeVersion(
        user_id=current_user.id,
        resume_id=src.resume_id,
        job_description_id=src.job_description_id,
        version_number=max_num + 1,
        label=f"Restored from v{src.version_number}: {src.label}",
        version_type="restored",
        target_company=src.target_company,
        target_role=src.target_role,
        structured_content=src.structured_content,
        rendered_text=src.rendered_text,
        estimated_score=src.estimated_score,
        source_origin="user_approved",
        parent_version_id=src.id,
        is_master_snapshot=False,
    )
    db.add(restored)
    log_activity(db, current_user.id, f"Restored resume version v{src.version_number}", "resume_version", src.id)
    db.commit()
    db.refresh(restored)
    return to_dict(restored)


@router.get("/versions/{version_id}/export")
def export_version(
    version_id: int,
    format: str = Query("pdf", pattern="^(pdf|docx)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    ver = db.query(ResumeVersion).filter(ResumeVersion.id == version_id, ResumeVersion.user_id == current_user.id).first()
    if not ver:
        raise HTTPException(status_code=404, detail="Resume version not found.")
    slug = re.sub(r"[^a-zA-Z0-9_\-]+", "_", ver.label).strip("_")[:50] or "careersync_resume"
    if format == "docx":
        blob = export_resume_docx(ver.structured_content or {}, title=ver.label)
        return Response(
            content=blob,
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={"Content-Disposition": f'attachment; filename="{slug}.docx"'},
        )
    blob = export_resume_pdf(ver.structured_content or {}, title=ver.label)
    return Response(
        content=blob,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{slug}.pdf"'},
    )


@router.get("/{resume_id}")
def get_resume(resume_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    analyses = (
        db.query(ResumeAnalysisReport)
        .filter(ResumeAnalysisReport.resume_id == resume.id, ResumeAnalysisReport.user_id == current_user.id)
        .order_by(ResumeAnalysisReport.id.desc())
        .all()
    )
    versions = (
        db.query(ResumeVersion)
        .filter(ResumeVersion.resume_id == resume.id, ResumeVersion.user_id == current_user.id)
        .order_by(ResumeVersion.version_number.desc())
        .all()
    )
    return {
        "resume": to_dict(resume, exclude={"storage_path"}),
        "latest_analysis": to_dict(analyses[0]) if analyses else None,
        "analyses": [to_dict(a) for a in analyses],
        "versions": [to_dict(v) for v in versions],
    }


@router.put("/{resume_id}/parsed")
def update_parsed_resume(
    resume_id: int,
    payload: ResumeParsedUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Save user edits to extracted resume fields and optionally sync verified data into master profile."""
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    if payload.title and payload.title.strip():
        resume.title = payload.title.strip()[:200]
    resume.parsed_data = payload.parsed_data
    resume.raw_text = structured_to_text(payload.parsed_data) or resume.raw_text

    if payload.sync_to_profile:
        prof = ensure_profile(db, current_user)
        contact = payload.parsed_data.get("contact") or {}
        if contact.get("phone"):
            prof.phone = str(contact["phone"])
        if contact.get("location"):
            prof.location = str(contact["location"])
        if contact.get("linkedin"):
            prof.linkedin_url = str(contact["linkedin"])
        if contact.get("github"):
            prof.github_url = str(contact["github"])
        if payload.parsed_data.get("summary"):
            prof.summary = str(payload.parsed_data["summary"])

        existing_skills = {s.name.lower() for s in db.query(Skill).filter(Skill.user_id == current_user.id).all()}
        for s in payload.parsed_data.get("skills") or []:
            sname = str(s).strip()
            if sname and sname.lower() not in existing_skills:
                db.add(Skill(user_id=current_user.id, name=sname, source_origin="extracted"))
                existing_skills.add(sname.lower())

        # Only add new entries that aren't already duplicated by title/company
        existing_projs = {p.title.lower() for p in db.query(Project).filter(Project.user_id == current_user.id).all()}
        for p in payload.parsed_data.get("projects") or []:
            ptitle = str(p.get("title", "")).strip()
            if ptitle and ptitle.lower() not in existing_projs:
                db.add(Project(
                    user_id=current_user.id,
                    title=ptitle,
                    tech_stack=p.get("tech_stack") or [],
                    description=str(p.get("description", "")),
                    bullets=p.get("bullets") or [],
                    source_origin="extracted",
                ))
                existing_projs.add(ptitle.lower())

        existing_exps = {(e.company.lower(), e.role.lower()) for e in db.query(Experience).filter(Experience.user_id == current_user.id).all()}
        for e in payload.parsed_data.get("experience") or []:
            comp = str(e.get("company", "")).strip()
            role = str(e.get("role", "")).strip()
            if (comp or role) and (comp.lower(), role.lower()) not in existing_exps:
                db.add(Experience(
                    user_id=current_user.id,
                    company=comp or "Organization",
                    role=role or "Role",
                    start_date=str(e.get("date_range", "")),
                    bullets=e.get("bullets") or [],
                    source_origin="extracted",
                ))
                existing_exps.add((comp.lower(), role.lower()))

        existing_edus = {ed.degree.lower() for ed in db.query(Education).filter(Education.user_id == current_user.id).all()}
        for ed in payload.parsed_data.get("education") or []:
            deg = str(ed.get("degree", "")).strip()
            if deg and deg.lower() not in existing_edus:
                db.add(Education(
                    user_id=current_user.id,
                    institution=str(ed.get("institution", "") or "Institution"),
                    degree=deg,
                    grade=str(ed.get("grade", "")),
                    end_year=str(ed.get("year", "")),
                    source_origin="extracted",
                ))
                existing_edus.add(deg.lower())

        existing_certs = {c.name.lower() for c in db.query(Certification).filter(Certification.user_id == current_user.id).all()}
        for c in payload.parsed_data.get("certifications") or []:
            cname = (c if isinstance(c, str) else str(c.get("name", ""))).strip()
            if cname and cname.lower() not in existing_certs:
                db.add(Certification(user_id=current_user.id, name=cname, source_origin="extracted"))
                existing_certs.add(cname.lower())

    log_activity(db, current_user.id, f"Edited parsed resume: {resume.title}", "resume", resume.id)
    db.commit()
    db.refresh(resume)
    return to_dict(resume, exclude={"storage_path"})


@router.post("/{resume_id}/analyze")
def run_analysis(
    resume_id: int,
    payload: AnalyzeResumeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    text = resume.raw_text
    parsed = resume.parsed_data or parse_resume_structured(text)
    if payload.resume_version_id:
        ver = db.query(ResumeVersion).filter(
            ResumeVersion.id == payload.resume_version_id,
            ResumeVersion.user_id == current_user.id,
        ).first()
        if not ver:
            raise HTTPException(status_code=404, detail="Resume version not found.")
        parsed = ver.structured_content or parsed
        text = ver.rendered_text or structured_to_text(parsed)

    result = analyze_resume(text, parsed, target_field=payload.target_field)
    report = ResumeAnalysisReport(
        user_id=current_user.id,
        resume_id=resume.id,
        resume_version_id=payload.resume_version_id,
        **result,
    )
    db.add(report)
    log_activity(db, current_user.id, f"Analyzed resume ({payload.target_field}): {result['overall_score']}/100", "analysis", resume.id)
    db.commit()
    db.refresh(report)
    return to_dict(report)


@router.delete("/{resume_id}")
def delete_resume(resume_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resume = db.query(Resume).filter(Resume.id == resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    if resume.storage_path and os.path.exists(resume.storage_path):
        try:
            os.remove(resume.storage_path)
        except OSError:
            pass
    db.delete(resume)
    log_activity(db, current_user.id, f"Deleted resume: {resume.title}", "resume", resume_id)
    db.commit()
    return {"deleted": resume_id}

