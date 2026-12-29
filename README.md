# CareerSync AI

> **“A resume you can defend.”**  
> Full-stack Resume Intelligence, Proven/Claimed/Missing Job Matching, Evidence-Guarded Tailoring, Interview Preparation & Application Tracking platform.

---

## Core Strategy & Trust Guarantees

1. **Transparent scoring (no ATS fear):** Every score point shows the exact **rule**, the **evidence** found in your text, the **fix**, and **why it matters**. No "pass every ATS" claims.
2. **Evidence Guard (no invented facts):** Any rewrite or suggestion that introduces a new number, percentage, placeholder, skill, or superlative claim not present in your verified resume/profile is **blocked (HTTP 409)** until you edit it or explicitly confirm it is true.
3. **Proven / Claimed / Missing job matching:** Every JD requirement is categorized as:
   - **Proven** — used inside a project, internship, work experience, or certification bullet.
   - **Claimed Only** — listed in your Skills section with no project/job evidence yet.
   - **Missing** — absent from your resume/profile (never assumed just because it appears in the JD).
4. **Projects count as evidence:** Designed for students and fresh graduates; skill gaps turn into small, buildable portfolio mini-projects.
5. **Claim-grounded interview prep:** Questions cite exact claims from the specific resume version you submitted.
6. **Version outcome tracking:** Every application links to the exact resume version sent, and your original master resume is never overwritten without explicit approval.
7. **Privacy & ownership:** Strict per-user database isolation, JSON data export, and permanent account deletion.

---

## Tech Stack

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, Lucide Icons, React Router
- **Backend:** Python, FastAPI, Pydantic v2, SQLAlchemy 2.0, Alembic migrations
- **Database:** SQLite locally (zero setup) → PostgreSQL in production via `DATABASE_URL`
- **Resume Processing:** `pypdf` (+ optional `PyMuPDF` when installed), `python-docx`, `ReportLab` PDF export
- **Security:** `bcrypt` password hashing, JWT bearer auth, security headers, untrusted-data prompt guards

---

## Project Structure

```text
careersync ai/
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entrypoint & middleware
│   │   ├── config.py            # Environment settings
│   │   ├── database.py          # SQLAlchemy engine (SQLite / PostgreSQL)
│   │   ├── models.py            # 20+ normalized ORM tables
│   │   ├── schemas.py           # Pydantic v2 request/response models
│   │   ├── security.py          # bcrypt + JWT + reset tokens
│   │   ├── services/            # Modular intelligence services
│   │   │   ├── skills_catalog.py
│   │   │   ├── llm_client.py    # Optional OpenAI / Gemini client w/ retry & fallback
│   │   │   ├── evidence_guard.py
│   │   │   ├── resume_parser.py
│   │   │   ├── resume_analyzer.py
│   │   │   ├── jd_parser.py
│   │   │   ├── job_matcher.py
│   │   │   ├── resume_tailor.py
│   │   │   ├── skill_gap.py
│   │   │   ├── interview_engine.py
│   │   │   ├── resume_exporter.py
│   │   │   ├── recommender.py
│   │   │   └── assistant.py
│   │   └── routers/             # REST API routers
│   ├── alembic/                 # Database migration setup
│   ├── tests/
│   │   └── test_careersync.py   # End-to-end pytest suite
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── api.ts, types.ts
    │   ├── context/AuthContext.tsx
    │   ├── components/          # Layout, ui, ResumePreview, AssistantDrawer
    │   └── pages/               # All 10 module pages + Auth
    └── package.json
```

---

## Quick Start (Local Development)

### 1. Backend (FastAPI)

```powershell
cd backend
copy .env.example .env
# Optional: edit backend/.env to add JWT_SECRET_KEY or an optional LLM key
python -m uvicorn app.main:app --reload --port 8000
```

- API docs (Swagger): http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/api/health

### 2. Frontend (React + Vite)

```powershell
cd frontend
npm install
npm run dev
```

- Open: http://localhost:5173 (proxies `/api` to `http://127.0.0.1:8000`)

---

## Optional External Services

CareerSync AI runs **100% locally with zero API keys** using deterministic, repeatable rule-based engines for parsing, scoring, Proven/Claimed/Missing matching, Evidence Guard, tailoring, skill gaps, interview prep, mock feedback, and the assistant.

If you want to enable optional LLM rewriting/feedback, set these in `backend/.env`:

```env
LLM_PROVIDER=openai            # or: gemini | openai_compatible | none
LLM_API_KEY=your_api_key_here
LLM_MODEL=gpt-4o-mini          # or: gemini-2.0-flash
```

Every LLM output still passes through **Evidence Guard** and falls back transparently if the API fails.

### PostgreSQL in Production

```env
DATABASE_URL=postgresql+psycopg2://user:password@host:5432/careersync
```

Run migrations with Alembic from `backend/`:

```powershell
alembic revision --autogenerate -m "initial schema"
alembic upgrade head
```

### Password Reset Email (SMTP)

By default locally, `DEV_RETURN_RESET_TOKEN=true` lets you test the forgot/reset flow without an email server. For production, set `DEV_RETURN_RESET_TOKEN=false` and configure `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, and `SMTP_FROM`.

---

## Running Tests & Production Build

```powershell
# Backend test suite
cd backend
python -m pytest -v

# Frontend TypeScript check + production build
cd frontend
npm run build
```

