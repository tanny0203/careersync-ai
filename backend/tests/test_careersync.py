"""Comprehensive automated tests for CareerSync AI backend API and core differentiators."""
from __future__ import annotations

import io
import os
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Point tests at an isolated temporary SQLite DB before importing app
_TMP_DIR = tempfile.mkdtemp(prefix="careersync_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{Path(_TMP_DIR, 'test.db').as_posix()}"
os.environ["UPLOAD_DIR"] = str(Path(_TMP_DIR, "uploads"))
os.environ["JWT_SECRET_KEY"] = "test-secret-key-for-careersync-ai-suite-123456"
os.environ["LLM_PROVIDER"] = "none"
os.environ["DEV_RETURN_RESET_TOKEN"] = "true"

BACKEND_ROOT = Path(__file__).resolve().parent.parent
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.database import init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.services.evidence_guard import check_evidence  # noqa: E402

SAMPLE_RESUME_TEXT = """Aarav Sharma
aarav.sharma@example.com | +91 9876543210 | Bengaluru, India | github.com/aaravsharma | linkedin.com/in/aaravsharma

SUMMARY
Final-year Computer Science student focused on Python backend APIs and React web apps. Built practical academic projects with FastAPI and SQL.

SKILLS
Python, FastAPI, SQL, PostgreSQL, React, Git, Docker, REST APIs

EXPERIENCE
Software Engineering Intern | BrightStack Labs | May 2026 - Jul 2026
- Worked on backend endpoints using Python and FastAPI for internal ticket routing.
- Responsible for writing unit tests and SQL queries to fetch active tickets.

PROJECTS
Campus Placement Portal | Python, FastAPI, PostgreSQL, React
- Built REST APIs with JWT authentication for 200+ student profiles.
- Designed PostgreSQL schema with foreign keys and query pagination.

EDUCATION
B.Tech in Computer Science | PES University | 2027 | CGPA: 8.7/10

CERTIFICATIONS
- Postman API Fundamentals Student Expert | Postman | 2026
"""

SAMPLE_JD = """Job Title: Backend Developer (Fresher)
Company: FinLedger Technologies
Location: Bengaluru, India

Responsibilities:
- Design and build REST APIs using Python and FastAPI.
- Write clean SQL queries and maintain PostgreSQL schemas.

Requirements:
- Python, FastAPI, SQL, PostgreSQL, REST APIs, Git
- Docker containerization basics
- Kubernetes deployment experience

Preferred Qualifications:
- Redis caching
- AWS cloud fundamentals
"""


def _make_docx_bytes(text: str) -> bytes:
    from docx import Document

    doc = Document()
    for line in text.splitlines():
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _make_pdf_bytes(text: str) -> bytes:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas

    buf = io.BytesIO()
    c = canvas.Canvas(buf, pagesize=letter)
    y = 760
    for line in text.splitlines():
        if y < 50:
            c.showPage()
            y = 760
        c.drawString(40, y, line[:105])
        y -= 14
    c.save()
    return buf.getvalue()


@pytest.fixture(scope="module")
def client():
    init_db()
    with TestClient(app) as tc:
        yield tc


def _register_and_headers(client: TestClient, email: str, name: str) -> dict:
    r = client.post("/api/auth/register", json={"email": email, "full_name": name, "password": "StrongPassword123!"})
    assert r.status_code == 201, r.text
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_status(client: TestClient):
    assert client.get("/api/health").status_code == 200
    st = client.get("/api/settings/status").json()
    assert st["llm_enabled"] is False
    assert "deterministic" in st["llm_provider"].lower()


def test_auth_and_password_reset(client: TestClient):
    h = _register_and_headers(client, "aarav@test.local", "Aarav Sharma")
    # Duplicate blocked
    dup = client.post("/api/auth/register", json={"email": "aarav@test.local", "full_name": "Aarav Dup", "password": "StrongPassword123!"})
    assert dup.status_code == 409
    # Me works
    assert client.get("/api/auth/me", headers=h).json()["email"] == "aarav@test.local"
    # Unauthorized rejected
    assert client.get("/api/auth/me").status_code == 401
    # Forgot + reset flow
    fg = client.post("/api/auth/forgot-password", json={"email": "aarav@test.local"})
    assert fg.status_code == 200
    dev_tok = fg.json().get("dev_reset_token")
    assert dev_tok
    rst = client.post("/api/auth/reset-password", json={"token": dev_tok, "new_password": "NewPassword456!"})
    assert rst.status_code == 200
    # Login with new password succeeds
    login = client.post("/api/auth/login", json={"email": "aarav@test.local", "password": "NewPassword456!"})
    assert login.status_code == 200


def test_evidence_guard_blocks_invented_metrics_and_skills():
    source = "Built REST APIs using Python and FastAPI for campus portal."
    bad_metric = "Built REST APIs using Python and FastAPI, reducing latency by 45% for 10,000 users."
    res = check_evidence(bad_metric, source)
    assert res["evidence_status"] == "needs_confirmation"
    flagged_vals = " ".join(f["value"] for f in res["flagged_items"])
    assert "45%" in flagged_vals

    bad_skill = "Built REST APIs using Python, FastAPI, and Kubernetes clusters."
    res2 = check_evidence(bad_skill, source)
    assert res2["evidence_status"] == "needs_confirmation"
    assert any(f["type"] == "skill" and f["value"] == "Kubernetes" for f in res2["flagged_items"])

    clean = "Designed REST APIs using Python and FastAPI for the campus portal."
    res3 = check_evidence(clean, source)
    assert res3["evidence_status"] == "clean"


def test_end_to_end_pipeline_and_isolation(client: TestClient):
    h_a = _register_and_headers(client, "usera@test.local", "User A")
    h_b = _register_and_headers(client, "userb@test.local", "User B")

    # 1. Empty / corrupted file upload fails explicitly
    bad_empty = client.post("/api/resumes/upload", headers=h_a, files={"file": ("empty.pdf", b"", "application/pdf")})
    assert bad_empty.status_code == 400
    bad_corrupt = client.post("/api/resumes/upload", headers=h_a, files={"file": ("corrupt.pdf", b"not a real pdf" * 20, "application/pdf")})
    assert bad_corrupt.status_code == 422

    # 2. Real DOCX upload & parsing
    docx_bytes = _make_docx_bytes(SAMPLE_RESUME_TEXT)
    up_docx = client.post(
        "/api/resumes/upload",
        headers=h_a,
        files={"file": ("aarav_resume.docx", docx_bytes, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )
    assert up_docx.status_code == 200, up_docx.text
    resume_id = up_docx.json()["resume"]["id"]
    analysis = up_docx.json()["latest_analysis"]
    assert 0 <= analysis["overall_score"] <= 100
    assert len(analysis["category_scores"]) == 10
    for cat in analysis["category_scores"]:
        assert cat["rule"] and cat["evidence"] and cat["fix"] and cat["why_it_matters"]

    # 3. Real PDF upload & parsing
    pdf_bytes = _make_pdf_bytes(SAMPLE_RESUME_TEXT)
    up_pdf = client.post(
        "/api/resumes/upload",
        headers=h_a,
        files={"file": ("aarav_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert up_pdf.status_code == 200, up_pdf.text

    # 4. Strict User Isolation: User B cannot access User A's resume
    assert client.get(f"/api/resumes/{resume_id}", headers=h_b).status_code == 404
    assert client.delete(f"/api/resumes/{resume_id}", headers=h_b).status_code == 404

    # 5. Parse JD & run Proven / Claimed / Missing match
    jd_res = client.post("/api/jobs", headers=h_a, json={"raw_text": SAMPLE_JD})
    assert jd_res.status_code == 200
    jd_id = jd_res.json()["id"]

    match_res = client.post("/api/jobs/match", headers=h_a, json={"resume_id": resume_id, "job_description_id": jd_id})
    assert match_res.status_code == 200
    m = match_res.json()["match"]
    proven_names = {p["skill"] for p in m["proven_skills"]}
    claimed_names = {c["skill"] for c in m["claimed_skills"]}
    missing_names = {x["skill"] for x in m["missing_skills"]}
    assert "Python" in proven_names
    assert "FastAPI" in proven_names
    assert "Docker" in claimed_names        # listed in SKILLS, NOT in project/exp bullets!
    assert "Kubernetes" in missing_names    # absent from resume, never assumed!

    # Skill gap toggle works
    gap_id = match_res.json()["skill_gap"]["id"]
    first_skill = match_res.json()["skill_gap"]["roadmap"][0]["skill"]
    tg = client.patch(f"/api/jobs/skill-gaps/{gap_id}/toggle", headers=h_a, json={"skill": first_skill, "completed": True})
    assert tg.status_code == 200 and tg.json()["progress_percent"] > 0

    # 6. Tailoring + Evidence Guard enforcement
    gen = client.post("/api/tailor/generate", headers=h_a, json={"resume_id": resume_id, "job_description_id": jd_id})
    assert gen.status_code == 200
    sugs = gen.json()["suggestions"]
    assert len(sugs) >= 2
    batch_id = gen.json()["batch_id"]

    # Find a flagged suggestion and confirm API blocks blind accept with 409
    flagged = next((s for s in sugs if s["evidence_status"] == "needs_confirmation"), None)
    if flagged:
        blocked = client.patch(f"/api/tailor/suggestions/{flagged['id']}", headers=h_a, json={"status": "accepted"})
        assert blocked.status_code == 409
        # Now accept with explicit confirmation
        ok = client.patch(
            f"/api/tailor/suggestions/{flagged['id']}",
            headers=h_a,
            json={"status": "accepted", "edited_content": "Built REST APIs using Python and FastAPI covering 6 endpoints.", "confirm_evidence": True},
        )
        assert ok.status_code == 200 and ok.json()["evidence_status"] == "confirmed"

    # Accept clean suggestions
    clean_sugs = [s for s in sugs if s["evidence_status"] == "clean"]
    assert clean_sugs
    for cs in clean_sugs[:2]:
        r = client.patch(f"/api/tailor/suggestions/{cs['id']}", headers=h_a, json={"status": "accepted"})
        assert r.status_code == 200

    # Commit as NEW version (master untouched)
    commit = client.post(
        "/api/tailor/commit",
        headers=h_a,
        json={"resume_id": resume_id, "job_description_id": jd_id, "batch_id": batch_id, "label": "FinLedger Backend"},
    )
    assert commit.status_code == 200, commit.text
    ver_id = commit.json()["version"]["id"]
    assert commit.json()["version"]["version_number"] >= 2

    # Export PDF & DOCX
    pdf_exp = client.get(f"/api/resumes/versions/{ver_id}/export?format=pdf", headers=h_a)
    assert pdf_exp.status_code == 200 and pdf_exp.content.startswith(b"%PDF")
    docx_exp = client.get(f"/api/resumes/versions/{ver_id}/export?format=docx", headers=h_a)
    assert docx_exp.status_code == 200 and len(docx_exp.content) > 2000

    # Restore copy
    rest = client.post(f"/api/resumes/versions/{ver_id}/restore", headers=h_a)
    assert rest.status_code == 200

    # 7. Claim-grounded interview generation + mock answer evaluation
    iq = client.post(
        "/api/interviews/generate",
        headers=h_a,
        json={"resume_id": resume_id, "resume_version_id": ver_id, "job_description_id": jd_id, "count_per_category": 2},
    )
    assert iq.status_code == 200
    qs = iq.json()
    assert len(qs) >= 5
    sess = client.post("/api/interviews/sessions", headers=h_a, json={"question_ids": [qs[0]["id"], qs[1]["id"]]}).json()
    ans = client.post(
        f"/api/interviews/sessions/{sess['session']['id']}/answer",
        headers=h_a,
        json={
            "question_id": qs[0]["id"],
            "answer_text": "First, in the Campus Placement Portal project I designed REST APIs using FastAPI and PostgreSQL. Then I added JWT authentication and tested invalid inputs so students could access profiles safely. As a result, we avoided unauthorized access and documented trade-offs clearly.",
        },
    )
    assert ans.status_code == 200
    assert 0 <= ans.json()["response"]["overall_score"] <= 100

    # 8. Application tracking linked to resume version + version outcome analytics
    app_rec = client.post(
        "/api/applications",
        headers=h_a,
        json={"company_name": "FinLedger", "job_role": "Backend Developer", "status": "Interview", "resume_version_id": ver_id},
    )
    assert app_rec.status_code == 200
    apps_list = client.get("/api/applications", headers=h_a).json()
    assert apps_list["summary"]["interviews"] == 1
    assert apps_list["version_performance"][0]["version_id"] == ver_id

    # 9. Dashboard, recommendations, assistant & export-data
    assert client.get("/api/dashboard", headers=h_a).status_code == 200
    assert len(client.get("/api/recommendations", headers=h_a).json()["recommendations"]) >= 3
    chat = client.post("/api/assistant/chat", headers=h_a, json={"message": "Why is my score low?"})
    assert chat.status_code == 200 and chat.json()["role"] == "assistant"
    exported = client.get("/api/auth/export-data", headers=h_a).json()
    assert exported["user"]["email"] == "usera@test.local"

