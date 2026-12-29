"""Application Tracker & Resume Version Outcome Analytics."""
from __future__ import annotations

from collections import defaultdict

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import ApplicationRecord, ResumeVersion, User
from ..schemas import ApplicationIn, ApplicationUpdate
from ..security import get_current_user
from .helpers import log_activity, notify, to_dict

router = APIRouter(prefix="/api/applications", tags=["Applications"])

VALID_STATUSES = {
    "Interested", "Preparing", "Applied", "Assessment", "Interview", "Selected", "Rejected", "On hold",
}


@router.get("")
def list_applications(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(ApplicationRecord)
        .filter(ApplicationRecord.user_id == current_user.id)
        .order_by(ApplicationRecord.updated_at.desc())
        .all()
    )
    versions = {v.id: v for v in db.query(ResumeVersion).filter(ResumeVersion.user_id == current_user.id).all()}

    items = []
    status_counts = defaultdict(int)
    version_stats: dict[int, dict] = {}
    pending_follow_ups = 0

    for a in rows:
        d = to_dict(a)
        ver = versions.get(a.resume_version_id) if a.resume_version_id else None
        d["resume_version_label"] = f"v{ver.version_number}: {ver.label}" if ver else None
        items.append(d)
        status_counts[a.status] += 1
        if a.follow_up_date and a.status not in {"Selected", "Rejected"}:
            pending_follow_ups += 1

        if ver:
            vs = version_stats.setdefault(
                ver.id,
                {
                    "version_id": ver.id,
                    "label": f"v{ver.version_number}: {ver.label}",
                    "applications": 0,
                    "interviews": 0,
                    "selected": 0,
                    "rejected": 0,
                },
            )
            vs["applications"] += 1
            if a.status in {"Assessment", "Interview", "Selected"}:
                vs["interviews"] += 1
            if a.status == "Selected":
                vs["selected"] += 1
            if a.status == "Rejected":
                vs["rejected"] += 1

    submitted = sum(v for k, v in status_counts.items() if k in {"Applied", "Assessment", "Interview", "Selected", "Rejected", "On hold"})
    interviews = status_counts["Interview"] + status_counts["Assessment"]
    selected = status_counts["Selected"]

    return {
        "applications": items,
        "summary": {
            "total": len(rows),
            "submitted": submitted,
            "interviews": interviews,
            "selected": selected,
            "rejected": status_counts["Rejected"],
            "pending_follow_ups": pending_follow_ups,
            "by_status": dict(status_counts),
        },
        "version_performance": sorted(version_stats.values(), key=lambda x: x["applications"], reverse=True),
    }


@router.post("")
def create_application(payload: ApplicationIn, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    st = payload.status if payload.status in VALID_STATUSES else "Interested"
    app_rec = ApplicationRecord(
        user_id=current_user.id,
        **{**payload.model_dump(), "status": st},
    )
    db.add(app_rec)
    db.flush()
    if payload.interview_date:
        notify(
            db,
            current_user.id,
            f"Interview scheduled: {payload.company_name}",
            f"{payload.job_role} interview date set to {payload.interview_date}. Practice claim-grounded questions in Interview Prep.",
            kind="reminder",
            link="/interview",
        )
    log_activity(db, current_user.id, f"Tracked application: {payload.job_role} @ {payload.company_name}", "application", app_rec.id)
    db.commit()
    db.refresh(app_rec)
    return to_dict(app_rec)


@router.put("/{app_id}")
def update_application(
    app_id: int,
    payload: ApplicationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_rec = db.query(ApplicationRecord).filter(ApplicationRecord.id == app_id, ApplicationRecord.user_id == current_user.id).first()
    if not app_rec:
        raise HTTPException(status_code=404, detail="Application not found.")
    data = payload.model_dump(exclude_unset=True)
    if "status" in data and data["status"] not in VALID_STATUSES:
        raise HTTPException(status_code=400, detail="Invalid application status.")
    for k, v in data.items():
        setattr(app_rec, k, v)
    log_activity(db, current_user.id, f"Updated application: {app_rec.company_name} → {app_rec.status}", "application", app_rec.id)
    db.commit()
    db.refresh(app_rec)
    return to_dict(app_rec)


@router.delete("/{app_id}")
def delete_application(app_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    app_rec = db.query(ApplicationRecord).filter(ApplicationRecord.id == app_id, ApplicationRecord.user_id == current_user.id).first()
    if not app_rec:
        raise HTTPException(status_code=404, detail="Application not found.")
    db.delete(app_rec)
    db.commit()
    return {"deleted": app_id}

