"""Pydantic v2 request and response schemas for CareerSync AI."""
from __future__ import annotations

import re
from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator

_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}$")


def _validate_email(val: str) -> str:
    cleaned = (val or "").strip().lower()
    if not _EMAIL_RE.match(cleaned):
        raise ValueError("Please enter a valid email address.")
    return cleaned


# ---------- Auth ----------
class RegisterRequest(BaseModel):
    email: str = Field(min_length=5, max_length=255)
    full_name: str = Field(min_length=2, max_length=200)
    password: str = Field(min_length=8, max_length=128)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        return _validate_email(v)


class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        return _validate_email(v)


class ForgotPasswordRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)

    @field_validator("email")
    @classmethod
    def check_email(cls, v: str) -> str:
        return _validate_email(v)


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=10)
    new_password: str = Field(min_length=8, max_length=128)


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str
    full_name: str
    created_at: datetime


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Profile ----------
class UserProfileUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: str = ""
    location: str = ""
    headline: str = ""
    summary: str = ""
    linkedin_url: str = ""
    github_url: str = ""
    portfolio_url: str = ""
    experience_level: str = "Fresher / Student"
    preferred_roles: list[str] = Field(default_factory=list)
    preferred_locations: list[str] = Field(default_factory=list)
    career_interests: list[str] = Field(default_factory=list)


class CareerProfileIn(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    target_role: str = ""
    priority_skills: list[str] = Field(default_factory=list)
    preferred_locations: list[str] = Field(default_factory=list)
    summary_focus: str = ""
    is_default: bool = False


class EducationIn(BaseModel):
    institution: str = Field(min_length=1, max_length=250)
    degree: str = Field(min_length=1, max_length=200)
    field_of_study: str = ""
    start_year: str = ""
    end_year: str = ""
    grade: str = ""
    highlights: str = ""


class SkillIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    category: str = "technical"
    proficiency: str = "intermediate"


class ExperienceIn(BaseModel):
    company: str = Field(min_length=1, max_length=200)
    role: str = Field(min_length=1, max_length=200)
    employment_type: str = "Internship"
    location: str = ""
    start_date: str = ""
    end_date: str = ""
    is_current: bool = False
    bullets: list[str] = Field(default_factory=list)
    skills_used: list[str] = Field(default_factory=list)


class ProjectIn(BaseModel):
    title: str = Field(min_length=1, max_length=220)
    tech_stack: list[str] = Field(default_factory=list)
    description: str = ""
    bullets: list[str] = Field(default_factory=list)
    repo_url: str = ""
    live_url: str = ""
    role: str = ""
    date_range: str = ""


class CertificationIn(BaseModel):
    name: str = Field(min_length=1, max_length=250)
    issuer: str = ""
    issue_date: str = ""
    credential_url: str = ""


# ---------- Resumes ----------
class ResumeTextCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    raw_text: str = Field(min_length=30)
    is_master: bool = True
    career_profile_id: Optional[int] = None


class ResumeParsedUpdate(BaseModel):
    title: Optional[str] = None
    parsed_data: dict[str, Any]
    sync_to_profile: bool = False


class AnalyzeResumeRequest(BaseModel):
    target_field: str = "Software Engineering"
    resume_version_id: Optional[int] = None


# ---------- Jobs ----------
class JobDescriptionCreate(BaseModel):
    title: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    source_url: Optional[str] = None
    raw_text: str = Field(min_length=30)
    is_saved: bool = True


class JobMatchRequest(BaseModel):
    resume_id: int
    job_description_id: int
    resume_version_id: Optional[int] = None


class SkillGapToggleRequest(BaseModel):
    skill: str
    completed: bool


# ---------- Tailoring ----------
class GenerateSuggestionsRequest(BaseModel):
    resume_id: int
    job_description_id: Optional[int] = None
    levels: list[str] = Field(default_factory=lambda: ["minor", "recommended", "advanced"])
    use_llm: bool = True


class SuggestionActionRequest(BaseModel):
    status: str = Field(pattern="^(pending|accepted|rejected)$")
    edited_content: Optional[str] = None
    confirm_evidence: bool = False
    confirmation_note: str = ""


class CommitVersionRequest(BaseModel):
    resume_id: int
    job_description_id: Optional[int] = None
    batch_id: Optional[str] = None
    label: str = Field(min_length=2, max_length=200)
    target_company: str = ""
    target_role: str = ""
    version_type: str = "job_specific"
    override_master: bool = False
    explicit_master_approval: bool = False


# ---------- Interviews ----------
class GenerateQuestionsRequest(BaseModel):
    resume_id: int
    resume_version_id: Optional[int] = None
    job_description_id: Optional[int] = None
    difficulty: str = "mixed"
    categories: list[str] = Field(
        default_factory=lambda: ["resume_based", "technical", "hr", "project_cross", "job_specific"]
    )
    count_per_category: int = Field(default=3, ge=1, le=6)


class StartSessionRequest(BaseModel):
    title: str = "Mock Interview Session"
    mode: str = "mock"
    difficulty: str = "mixed"
    resume_version_id: Optional[int] = None
    job_description_id: Optional[int] = None
    question_ids: list[int] = Field(default_factory=list)


class SubmitAnswerRequest(BaseModel):
    question_id: int
    answer_text: str = Field(min_length=5)


# ---------- Applications ----------
class ApplicationIn(BaseModel):
    company_name: str = Field(min_length=1, max_length=200)
    job_role: str = Field(min_length=1, max_length=200)
    job_description_id: Optional[int] = None
    resume_version_id: Optional[int] = None
    job_description_text: str = ""
    application_date: str = ""
    job_source_url: str = ""
    status: str = "Interested"
    interview_date: str = ""
    follow_up_date: str = ""
    notes: str = ""


class ApplicationUpdate(BaseModel):
    company_name: Optional[str] = None
    job_role: Optional[str] = None
    job_description_id: Optional[int] = None
    resume_version_id: Optional[int] = None
    job_description_text: Optional[str] = None
    application_date: Optional[str] = None
    job_source_url: Optional[str] = None
    status: Optional[str] = None
    interview_date: Optional[str] = None
    follow_up_date: Optional[str] = None
    notes: Optional[str] = None


# ---------- Assistant ----------
class AssistantChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=2000)
    resume_id: Optional[int] = None
    job_description_id: Optional[int] = None

