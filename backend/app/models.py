"""Normalized SQLAlchemy ORM models for CareerSync AI (SQLite & PostgreSQL compatible)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# 1. Users
class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    profile: Mapped[Optional["UserProfile"]] = relationship(back_populates="user", uselist=False, cascade="all, delete-orphan")
    career_profiles: Mapped[list["CareerProfile"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    education: Mapped[list["Education"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    skills: Mapped[list["Skill"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    experiences: Mapped[list["Experience"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    projects: Mapped[list["Project"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    certifications: Mapped[list["Certification"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    resumes: Mapped[list["Resume"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    job_descriptions: Mapped[list["JobDescription"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    applications: Mapped[list["ApplicationRecord"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    notifications: Mapped[list["Notification"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    activities: Mapped[list["UserActivityHistory"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    token_hash: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# 2. User profiles
class UserProfile(Base):
    __tablename__ = "user_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    phone: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    location: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    headline: Mapped[str] = mapped_column(String(250), default="", nullable=False)
    summary: Mapped[str] = mapped_column(Text, default="", nullable=False)
    linkedin_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    github_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    portfolio_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    experience_level: Mapped[str] = mapped_column(String(60), default="Fresher / Student", nullable=False)
    preferred_roles: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    preferred_locations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    career_interests: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    source_origin: Mapped[str] = mapped_column(String(30), default="user_supplied", nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="profile")


# Premium A: Multiple career direction profiles
class CareerProfile(Base):
    __tablename__ = "career_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    target_role: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    priority_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    preferred_locations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    summary_focus: Mapped[str] = mapped_column(Text, default="", nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="career_profiles")


# 3. Education
class Education(Base):
    __tablename__ = "education"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    institution: Mapped[str] = mapped_column(String(250), nullable=False)
    degree: Mapped[str] = mapped_column(String(200), nullable=False)
    field_of_study: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    start_year: Mapped[str] = mapped_column(String(30), default="", nullable=False)
    end_year: Mapped[str] = mapped_column(String(30), default="", nullable=False)
    grade: Mapped[str] = mapped_column(String(60), default="", nullable=False)
    highlights: Mapped[str] = mapped_column(Text, default="", nullable=False)
    source_origin: Mapped[str] = mapped_column(String(30), default="user_supplied", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="education")


# 4. Skills
class Skill(Base):
    __tablename__ = "skills"
    __table_args__ = (UniqueConstraint("user_id", "name", name="uq_user_skill_name"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category: Mapped[str] = mapped_column(String(60), default="technical", nullable=False)  # technical | soft | tool
    proficiency: Mapped[str] = mapped_column(String(40), default="intermediate", nullable=False)
    evidence_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    source_origin: Mapped[str] = mapped_column(String(30), default="user_supplied", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="skills")


# 5. Experience
class Experience(Base):
    __tablename__ = "experience"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    company: Mapped[str] = mapped_column(String(200), nullable=False)
    role: Mapped[str] = mapped_column(String(200), nullable=False)
    employment_type: Mapped[str] = mapped_column(String(60), default="Internship", nullable=False)
    location: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    start_date: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    end_date: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    is_current: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    bullets: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    skills_used: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    source_origin: Mapped[str] = mapped_column(String(30), default="user_supplied", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="experiences")


# 6. Projects
class Project(Base):
    __tablename__ = "projects"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(220), nullable=False)
    tech_stack: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    bullets: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    repo_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    live_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    role: Mapped[str] = mapped_column(String(150), default="", nullable=False)
    date_range: Mapped[str] = mapped_column(String(80), default="", nullable=False)
    source_origin: Mapped[str] = mapped_column(String(30), default="user_supplied", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="projects")


# 7. Certifications
class Certification(Base):
    __tablename__ = "certifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(250), nullable=False)
    issuer: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    issue_date: Mapped[str] = mapped_column(String(50), default="", nullable=False)
    credential_url: Mapped[str] = mapped_column(String(300), default="", nullable=False)
    source_origin: Mapped[str] = mapped_column(String(30), default="user_supplied", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="certifications")


# 8. Resumes
class Resume(Base):
    __tablename__ = "resumes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    career_profile_id: Mapped[Optional[int]] = mapped_column(ForeignKey("career_profiles.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    original_filename: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    file_type: Mapped[str] = mapped_column(String(20), default="text", nullable=False)  # pdf | docx | text
    storage_path: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    parsed_data: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    parsing_warnings: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    extraction_status: Mapped[str] = mapped_column(String(30), default="success", nullable=False)  # success | partial | failed
    is_master: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="resumes")
    versions: Mapped[list["ResumeVersion"]] = relationship(back_populates="resume", cascade="all, delete-orphan")
    analyses: Mapped[list["ResumeAnalysisReport"]] = relationship(back_populates="resume", cascade="all, delete-orphan")


# 9. Resume versions
class ResumeVersion(Base):
    __tablename__ = "resume_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True, nullable=False)
    job_description_id: Mapped[Optional[int]] = mapped_column(ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True)
    version_number: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    label: Mapped[str] = mapped_column(String(200), nullable=False)
    version_type: Mapped[str] = mapped_column(String(40), default="master", nullable=False)  # master | improved_master | job_specific | restored
    target_company: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    target_role: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    structured_content: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    rendered_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    estimated_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    source_origin: Mapped[str] = mapped_column(String(30), default="extracted", nullable=False)
    parent_version_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    is_master_snapshot: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    resume: Mapped["Resume"] = relationship(back_populates="versions")


# 10. Resume analysis reports
class ResumeAnalysisReport(Base):
    __tablename__ = "resume_analysis_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True, nullable=False)
    resume_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey("resume_versions.id", ondelete="SET NULL"), nullable=True)
    target_field: Mapped[str] = mapped_column(String(120), default="Software Engineering", nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, nullable=False)
    category_scores: Mapped[list] = mapped_column(JSON, default=list, nullable=False)  # [{key, label, score, max_score, rule, evidence, fix, why_it_matters}]
    strengths: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    weaknesses: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    missing_sections: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    weak_descriptions: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    spelling_grammar_issues: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    formatting_issues: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    repeated_content: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    recommendations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    scoring_method: Mapped[str] = mapped_column(String(80), default="rule-based-v1.0", nullable=False)
    disclaimer: Mapped[str] = mapped_column(
        String(400),
        default="Estimated score based on transparent rules and evidence in your resume. Not a guarantee of ATS or employer screening outcomes.",
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    resume: Mapped["Resume"] = relationship(back_populates="analyses")


# 11. Job descriptions
class JobDescription(Base):
    __tablename__ = "job_descriptions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(250), nullable=False)
    company: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    location: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    source_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    raw_text: Mapped[str] = mapped_column(Text, nullable=False)
    extracted_data: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    is_saved: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="job_descriptions")
    match_results: Mapped[list["JobMatchResult"]] = relationship(back_populates="job_description", cascade="all, delete-orphan")


# 12. Job match results (with Proven / Claimed / Missing)
class JobMatchResult(Base):
    __tablename__ = "job_match_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True, nullable=False)
    resume_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey("resume_versions.id", ondelete="SET NULL"), nullable=True)
    job_description_id: Mapped[int] = mapped_column(ForeignKey("job_descriptions.id", ondelete="CASCADE"), index=True, nullable=False)
    compatibility_score: Mapped[float] = mapped_column(Float, nullable=False)
    proven_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    claimed_ratio: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    proven_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)     # [{skill, category, evidence: [...], importance}]
    claimed_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)    # [{skill, category, reason, importance}]
    missing_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)    # [{skill, category, importance}]
    partially_matched: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    relevant_projects: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    relevant_experience: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    missing_keywords: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    qualification_gaps: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    requirements_breakdown: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)  # essential | preferred | additional
    recommendations: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    matching_method: Mapped[str] = mapped_column(String(80), default="evidence-rule-matcher-v1.0", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    job_description: Mapped["JobDescription"] = relationship(back_populates="match_results")


# 13. Resume suggestions (with Evidence Guard!)
class ResumeSuggestion(Base):
    __tablename__ = "resume_suggestions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True, nullable=False)
    job_description_id: Mapped[Optional[int]] = mapped_column(ForeignKey("job_descriptions.id", ondelete="SET NULL"), index=True, nullable=True)
    batch_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    section: Mapped[str] = mapped_column(String(60), nullable=False)  # summary | skills | experience | projects | ordering | repetition
    target_key: Mapped[str] = mapped_column(String(120), default="", nullable=False)
    level: Mapped[str] = mapped_column(String(30), default="recommended", nullable=False)  # minor | recommended | advanced
    title: Mapped[str] = mapped_column(String(220), default="", nullable=False)
    original_content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    suggested_content: Mapped[str] = mapped_column(Text, default="", nullable=False)
    edited_content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reason: Mapped[str] = mapped_column(Text, default="", nullable=False)
    expected_benefit: Mapped[str] = mapped_column(Text, default="", nullable=False)
    # Evidence Guard fields
    evidence_status: Mapped[str] = mapped_column(String(30), default="clean", nullable=False)  # clean | needs_confirmation | confirmed | blocked
    flagged_items: Mapped[list] = mapped_column(JSON, default=list, nullable=False)  # [{type: number|skill|claim, value, message}]
    confirmation_note: Mapped[str] = mapped_column(Text, default="", nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(60), default="tailor-v1.0-evidence-guarded", nullable=False)
    generation_source: Mapped[str] = mapped_column(String(40), default="rule_based", nullable=False)  # rule_based | llm_verified
    # Approval lifecycle
    status: Mapped[str] = mapped_column(String(30), default="pending", nullable=False)  # pending | accepted | rejected
    source_origin: Mapped[str] = mapped_column(String(30), default="ai_suggested", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


# 14. Skill gap reports
class SkillGapReport(Base):
    __tablename__ = "skill_gap_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False)
    job_description_id: Mapped[int] = mapped_column(ForeignKey("job_descriptions.id", ondelete="CASCADE"), index=True, nullable=False)
    possessed_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    needs_improvement: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    missing_skills: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    roadmap: Mapped[list] = mapped_column(JSON, default=list, nullable=False)  # [{skill, priority, status, topics, mini_project, certifications, resources, completed}]
    suggested_projects: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    certifications: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    progress_percent: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


# 15. Interview question banks
class InterviewQuestionBank(Base):
    __tablename__ = "interview_question_banks"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), nullable=False)
    resume_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey("resume_versions.id", ondelete="SET NULL"), nullable=True)
    job_description_id: Mapped[Optional[int]] = mapped_column(ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True)
    category: Mapped[str] = mapped_column(String(40), index=True, nullable=False)  # resume_based | technical | hr | project_cross | job_specific
    difficulty: Mapped[str] = mapped_column(String(30), default="intermediate", nullable=False)  # beginner | intermediate | advanced
    question: Mapped[str] = mapped_column(Text, nullable=False)
    source_claim: Mapped[str] = mapped_column(Text, default="", nullable=False)  # Exact resume/project/JD line being probed
    suggested_answer: Mapped[str] = mapped_column(Text, default="", nullable=False)
    explanation: Mapped[str] = mapped_column(Text, default="", nullable=False)
    expected_keywords: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    prompt_version: Mapped[str] = mapped_column(String(60), default="interview-v1.0-claim-grounded", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)


# 16. Interview sessions
class InterviewSession(Base):
    __tablename__ = "interview_sessions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    resume_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey("resume_versions.id", ondelete="SET NULL"), nullable=True)
    job_description_id: Mapped[Optional[int]] = mapped_column(ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True)
    title: Mapped[str] = mapped_column(String(200), default="Mock Interview Session", nullable=False)
    mode: Mapped[str] = mapped_column(String(30), default="practice", nullable=False)  # practice | mock
    difficulty: Mapped[str] = mapped_column(String(30), default="mixed", nullable=False)
    status: Mapped[str] = mapped_column(String(30), default="in_progress", nullable=False)  # in_progress | completed
    question_ids: Mapped[list] = mapped_column(JSON, default=list, nullable=False)
    average_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    readiness_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    completed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)

    responses: Mapped[list["InterviewResponse"]] = relationship(back_populates="session", cascade="all, delete-orphan")


# 17. Interview responses
class InterviewResponse(Base):
    __tablename__ = "interview_responses"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    session_id: Mapped[int] = mapped_column(ForeignKey("interview_sessions.id", ondelete="CASCADE"), index=True, nullable=False)
    question_id: Mapped[int] = mapped_column(ForeignKey("interview_question_banks.id", ondelete="CASCADE"), nullable=False)
    answer_text: Mapped[str] = mapped_column(Text, nullable=False)
    overall_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    communication_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    structure_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    technical_score: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    feedback: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)  # {summary, strengths, improvements, communication_feedback, technical_feedback, model_tip, evaluation_source}
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    session: Mapped["InterviewSession"] = relationship(back_populates="responses")


# 18. Application records
class ApplicationRecord(Base):
    __tablename__ = "application_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    job_description_id: Mapped[Optional[int]] = mapped_column(ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True)
    resume_version_id: Mapped[Optional[int]] = mapped_column(ForeignKey("resume_versions.id", ondelete="SET NULL"), nullable=True)
    company_name: Mapped[str] = mapped_column(String(200), nullable=False)
    job_role: Mapped[str] = mapped_column(String(200), nullable=False)
    job_description_text: Mapped[str] = mapped_column(Text, default="", nullable=False)
    application_date: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    job_source_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="Interested", nullable=False)
    # Interested | Preparing | Applied | Assessment | Interview | Selected | Rejected | On hold
    interview_date: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    follow_up_date: Mapped[str] = mapped_column(String(40), default="", nullable=False)
    notes: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="applications")


# 19. Notifications
class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[str] = mapped_column(String(40), default="info", nullable=False)  # info | success | warning | reminder
    link: Mapped[str] = mapped_column(String(200), default="", nullable=False)
    is_read: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="notifications")


# 20. User activity history
class UserActivityHistory(Base):
    __tablename__ = "user_activity_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(60), default="", nullable=False)
    entity_id: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    details: Mapped[str] = mapped_column(Text, default="", nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

    user: Mapped["User"] = relationship(back_populates="activities")


# Assistant conversation history
class AssistantMessage(Base):
    __tablename__ = "assistant_messages"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True, nullable=False)
    resume_id: Mapped[Optional[int]] = mapped_column(ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True)
    job_description_id: Mapped[Optional[int]] = mapped_column(ForeignKey("job_descriptions.id", ondelete="SET NULL"), nullable=True)
    role: Mapped[str] = mapped_column(String(20), nullable=False)  # user | assistant
    content: Mapped[str] = mapped_column(Text, nullable=False)
    meta: Mapped[dict] = mapped_column(JSON, default=dict, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)

