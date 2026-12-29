"""Claim-grounded Interview Prep, Mock Interview Sessions, Feedback & Readiness Score endpoints."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..config import get_settings
from ..database import get_db
from ..models import (
    InterviewQuestionBank,
    InterviewResponse,
    InterviewSession,
    JobDescription,
    JobMatchResult,
    Resume,
    ResumeVersion,
    User,
)
from ..schemas import GenerateQuestionsRequest, StartSessionRequest, SubmitAnswerRequest
from ..security import get_current_user
from ..services.interview_engine import (
    compute_readiness_score,
    evaluate_interview_answer,
    generate_interview_questions,
)
from ..services.resume_parser import parse_resume_structured
from .helpers import log_activity, notify, to_dict

router = APIRouter(prefix="/api/interviews", tags=["Interview Preparation"])


@router.post("/generate")
def generate_questions(
    payload: GenerateQuestionsRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    resume = db.query(Resume).filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")

    parsed = resume.parsed_data or parse_resume_structured(resume.raw_text)
    if payload.resume_version_id:
        ver = db.query(ResumeVersion).filter(
            ResumeVersion.id == payload.resume_version_id,
            ResumeVersion.user_id == current_user.id,
        ).first()
        if not ver:
            raise HTTPException(status_code=404, detail="Resume version not found.")
        parsed = ver.structured_content or parsed

    jd_extracted = None
    if payload.job_description_id:
        jd = db.query(JobDescription).filter(
            JobDescription.id == payload.job_description_id,
            JobDescription.user_id == current_user.id,
        ).first()
        if not jd:
            raise HTTPException(status_code=404, detail="Job description not found.")
        jd_extracted = jd.extracted_data or {}

    qs = generate_interview_questions(
        parsed_resume=parsed,
        jd_extracted=jd_extracted,
        difficulty=payload.difficulty,
        categories=payload.categories,
        count_per_category=payload.count_per_category,
        prompt_version=settings.PROMPT_VERSION_INTERVIEW,
    )

    saved = []
    for q in qs:
        row = InterviewQuestionBank(
            user_id=current_user.id,
            resume_id=resume.id,
            resume_version_id=payload.resume_version_id,
            job_description_id=payload.job_description_id,
            **q,
        )
        db.add(row)
        saved.append(row)

    log_activity(db, current_user.id, f"Generated {len(saved)} claim-grounded interview question(s)", "interview", resume.id)
    db.commit()
    for row in saved:
        db.refresh(row)
    return [to_dict(r) for r in saved]


@router.get("/questions")
def list_questions(
    category: str | None = Query(None),
    difficulty: str | None = Query(None),
    job_description_id: int | None = Query(None),
    resume_version_id: int | None = Query(None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(InterviewQuestionBank).filter(InterviewQuestionBank.user_id == current_user.id)
    if category:
        q = q.filter(InterviewQuestionBank.category == category)
    if difficulty:
        q = q.filter(InterviewQuestionBank.difficulty == difficulty)
    if job_description_id is not None:
        q = q.filter(InterviewQuestionBank.job_description_id == job_description_id)
    if resume_version_id is not None:
        q = q.filter(InterviewQuestionBank.resume_version_id == resume_version_id)
    return [to_dict(r) for r in q.order_by(InterviewQuestionBank.id.desc()).limit(100).all()]


@router.post("/sessions")
def start_session(
    payload: StartSessionRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q_ids = payload.question_ids
    if q_ids:
        valid = [
            r.id for r in db.query(InterviewQuestionBank)
            .filter(InterviewQuestionBank.user_id == current_user.id, InterviewQuestionBank.id.in_(q_ids))
            .all()
        ]
        q_ids = valid
    else:
        q_ids = [
            r.id for r in db.query(InterviewQuestionBank)
            .filter(InterviewQuestionBank.user_id == current_user.id)
            .order_by(InterviewQuestionBank.id.desc())
            .limit(8)
            .all()
        ]
    if not q_ids:
        raise HTTPException(status_code=400, detail="Generate interview questions first before starting a mock session.")

    sess = InterviewSession(
        user_id=current_user.id,
        resume_version_id=payload.resume_version_id,
        job_description_id=payload.job_description_id,
        title=payload.title.strip()[:200],
        mode=payload.mode,
        difficulty=payload.difficulty,
        question_ids=q_ids,
        status="in_progress",
    )
    db.add(sess)
    log_activity(db, current_user.id, f"Started interview session: {sess.title}", "interview_session")
    db.commit()
    db.refresh(sess)
    questions = db.query(InterviewQuestionBank).filter(InterviewQuestionBank.id.in_(q_ids)).all()
    q_map = {q.id: to_dict(q) for q in questions}
    return {
        "session": to_dict(sess),
        "questions": [q_map[i] for i in q_ids if i in q_map],
        "responses": [],
    }


@router.get("/sessions")
def list_sessions(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(InterviewSession)
        .filter(InterviewSession.user_id == current_user.id)
        .order_by(InterviewSession.created_at.desc())
        .all()
    )
    out = []
    for s in rows:
        d = to_dict(s)
        d["answered_count"] = db.query(InterviewResponse).filter(InterviewResponse.session_id == s.id).count()
        d["total_questions"] = len(s.question_ids or [])
        out.append(d)
    return out


@router.get("/sessions/{session_id}")
def get_session(session_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    sess = db.query(InterviewSession).filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found.")
    q_ids = sess.question_ids or []
    questions = db.query(InterviewQuestionBank).filter(InterviewQuestionBank.id.in_(q_ids)).all() if q_ids else []
    q_map = {q.id: to_dict(q) for q in questions}
    responses = db.query(InterviewResponse).filter(InterviewResponse.session_id == sess.id).order_by(InterviewResponse.id.asc()).all()
    return {
        "session": to_dict(sess),
        "questions": [q_map[i] for i in q_ids if i in q_map],
        "responses": [to_dict(r) for r in responses],
    }


@router.post("/sessions/{session_id}/answer")
def submit_answer(
    session_id: int,
    payload: SubmitAnswerRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    sess = db.query(InterviewSession).filter(InterviewSession.id == session_id, InterviewSession.user_id == current_user.id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Interview session not found.")
    q = db.query(InterviewQuestionBank).filter(
        InterviewQuestionBank.id == payload.question_id,
        InterviewQuestionBank.user_id == current_user.id,
    ).first()
    if not q:
        raise HTTPException(status_code=404, detail="Question not found.")

    eval_data = evaluate_interview_answer(
        question_text=q.question,
        answer_text=payload.answer_text,
        expected_keywords=q.expected_keywords or [],
        category=q.category,
        source_claim=q.source_claim,
    )

    resp = InterviewResponse(
        user_id=current_user.id,
        session_id=sess.id,
        question_id=q.id,
        answer_text=payload.answer_text.strip(),
        **eval_data,
    )
    db.add(resp)
    db.flush()

    all_resps = db.query(InterviewResponse).filter(InterviewResponse.session_id == sess.id).all()
    avg_score = round(sum(r.overall_score for r in all_resps) / max(1, len(all_resps)), 1)
    sess.average_score = avg_score

    # Pull latest JD match compatibility for readiness computation
    match_score = 55.0
    if sess.job_description_id:
        mr = (
            db.query(JobMatchResult)
            .filter(
                JobMatchResult.user_id == current_user.id,
                JobMatchResult.job_description_id == sess.job_description_id,
            )
            .order_by(JobMatchResult.id.desc())
            .first()
        )
        if mr:
            match_score = mr.compatibility_score

    readiness = compute_readiness_score(match_score, avg_score, len(all_resps), len(sess.question_ids or []))
    sess.readiness_score = readiness["readiness_score"]

    if len(set(r.question_id for r in all_resps)) >= len(sess.question_ids or []):
        sess.status = "completed"
        sess.completed_at = datetime.now(timezone.utc)
        notify(
            db,
            current_user.id,
            "Mock interview completed",
            f"Average practice score: {avg_score}/100. Practice readiness estimate: {readiness['readiness_score']}/100.",
            kind="success",
            link="/interview",
        )

    db.commit()
    db.refresh(resp)
    return {
        "response": to_dict(resp),
        "session": to_dict(sess),
        "readiness": readiness,
    }


@router.get("/readiness")
def get_readiness(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    resps = db.query(InterviewResponse).filter(InterviewResponse.user_id == current_user.id).all()
    total_qs = db.query(InterviewQuestionBank).filter(InterviewQuestionBank.user_id == current_user.id).count()
    avg = round(sum(r.overall_score for r in resps) / len(resps), 1) if resps else 0.0
    latest_match = (
        db.query(JobMatchResult)
        .filter(JobMatchResult.user_id == current_user.id)
        .order_by(JobMatchResult.id.desc())
        .first()
    )
    comp = latest_match.compatibility_score if latest_match else 0.0
    return compute_readiness_score(comp, avg, len(resps), total_qs)

