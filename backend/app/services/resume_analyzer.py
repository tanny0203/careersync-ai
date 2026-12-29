"""Transparent 10-category rule-based Resume Analyzer.

Every single point shows:
- rule: the exact criterion evaluated
- evidence: concrete text/counts found in the resume
- fix: actionable step to improve
- why_it_matters: recruiter / screening rationale

No 'pass every ATS' claims — scores are repeatable estimates, not employer guarantees.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

from .resume_parser import detect_quality_issues, _split_into_sections
from .skills_catalog import ROLE_PROFILES, extract_skills_from_text

ACTION_VERBS = {
    "built", "developed", "designed", "implemented", "created", "engineered", "automated",
    "optimized", "reduced", "improved", "launched", "deployed", "integrated", "analyzed",
    "architected", "migrated", "refactored", "tested", "validated", "led", "collaborated",
    "delivered", "configured", "streamlined", "resolved", "published", "maintained", "scaled",
}

METRIC_RE = re.compile(r"(\d+(?:\.\d+)?\s*%|\b\d[\d,]*\s*\+|\b\d+\s*(?:users|requests|ms|seconds|minutes|hours|days|apis|endpoints|tests|pages|tables|rows|records|models|features|bugs|clients|students|members)\b|₹\s?\d|\$\s?\d)", re.I)


def _clamp(val: float, max_val: float) -> float:
    return round(max(0.0, min(max_val, val)), 1)


def analyze_resume(
    raw_text: str,
    parsed_data: Dict[str, Any],
    target_field: str = "Software Engineer",
) -> Dict[str, Any]:
    """Evaluate a resume across all 10 transparent categories (total = 100 pts)."""
    sections = _split_into_sections(raw_text)
    quality = parsed_data.get("quality_diagnostics") or detect_quality_issues(raw_text, sections)

    contact = parsed_data.get("contact") or {}
    skills = parsed_data.get("skills") or []
    experience = parsed_data.get("experience") or []
    projects = parsed_data.get("projects") or []
    education = parsed_data.get("education") or []
    certifications = parsed_data.get("certifications") or []
    summary = (parsed_data.get("summary") or "").strip()

    all_bullets: List[str] = []
    for e in experience:
        all_bullets.extend([str(b).strip() for b in (e.get("bullets") or []) if str(b).strip()])
    for p in projects:
        all_bullets.extend([str(b).strip() for b in (p.get("bullets") or []) if str(b).strip()])
        if p.get("description"):
            all_bullets.append(str(p["description"]).strip())

    # Resolve target field profile
    profile_key = next((k for k in ROLE_PROFILES if k.lower() in target_field.lower() or target_field.lower() in k.lower()), "Software Engineer")
    role_profile = ROLE_PROFILES[profile_key]
    core_skills = role_profile["core"]
    bonus_skills = role_profile["bonus"]
    all_detected_names = {s["name"] for s in extract_skills_from_text(raw_text)} | {str(s) for s in skills}

    # --- 1. ATS Readability & Parsing Compatibility (10 pts) ---
    ats_score = 10.0
    ats_evidence = []
    if contact.get("email"):
        ats_evidence.append("email found")
    else:
        ats_score -= 2.5
        ats_evidence.append("email missing")
    if contact.get("phone"):
        ats_evidence.append("phone found")
    else:
        ats_score -= 1.5
        ats_evidence.append("phone missing")
    if len(quality.get("formatting_issues") or []) > 0:
        penalty = min(3.5, len(quality["formatting_issues"]) * 1.2)
        ats_score -= penalty
        ats_evidence.append(f"{len(quality['formatting_issues'])} formatting note(s)")
    if len(raw_text.strip()) < 200:
        ats_score -= 2.5
        ats_evidence.append("very low extractable text")
    else:
        ats_evidence.append(f"{quality.get('word_count', len(raw_text.split()))} extractable words")

    cat1 = {
        "key": "ats_readability",
        "label": "Readability & Parsing Compatibility",
        "score": _clamp(ats_score, 10),
        "max_score": 10,
        "rule": "Checks extractable text length, contact header (email/phone), bullet formatting, and absence of complex layout issues.",
        "evidence": ", ".join(ats_evidence),
        "fix": "Ensure email, phone, and clean single-column section headers are plain text without tables or embedded images."
        if ats_score < 9 else "Clean, parseable text structure detected.",
        "why_it_matters": "Recruiters and software parsers both miss contact details or misread columns when text is buried in images or dense tables.",
    }

    # --- 2. Keyword Relevance (10 pts) ---
    matched_core = [s for s in core_skills if s in all_detected_names]
    matched_bonus = [s for s in bonus_skills if s in all_detected_names]
    kw_score = (len(matched_core) / max(1, len(core_skills))) * 7.5 + (len(matched_bonus) / max(1, len(bonus_skills))) * 2.5
    missing_core = [s for s in core_skills if s not in all_detected_names]
    cat2 = {
        "key": "keyword_relevance",
        "label": "Keyword Relevance",
        "score": _clamp(kw_score, 10),
        "max_score": 10,
        "rule": f"Measures presence of standard {profile_key} core ({len(core_skills)}) and supporting ({len(bonus_skills)}) terms.",
        "evidence": f"Found {len(matched_core)}/{len(core_skills)} core terms ({', '.join(matched_core[:5]) or 'none'}) and {len(matched_bonus)}/{len(bonus_skills)} supporting terms.",
        "fix": f"Only if you genuinely have experience with them, consider evidencing: {', '.join(missing_core[:4])}."
        if missing_core else "Strong role-keyword alignment across core and supporting terms.",
        "why_it_matters": "Hiring managers and screening filters scan for exact role terms; missing terms can hide relevant experience.",
    }

    # --- 3. Technical Skill Coverage & Proof Ratio (12 pts) ---
    body_text = "\n".join(all_bullets).lower()
    proven_count = sum(1 for sk in skills if sk.lower() in body_text)
    skill_qty_pts = min(6.0, (len(skills) / 8.0) * 6.0)
    proof_ratio = proven_count / max(1, len(skills)) if skills else 0.0
    skill_proof_pts = proof_ratio * 6.0
    tech_score = skill_qty_pts + skill_proof_pts
    cat3 = {
        "key": "technical_skills",
        "label": "Technical Skill Coverage & Proof",
        "score": _clamp(tech_score, 12),
        "max_score": 12,
        "rule": "Awards 6 pts for breadth of listed skills (target 8+) and 6 pts for proving those skills inside projects or experience.",
        "evidence": f"{len(skills)} skills listed; {proven_count} also appear inside experience or project descriptions ({round(proof_ratio*100)}% proven).",
        "fix": "Move skills out of a bare list by describing where you applied them in a project, lab, or internship."
        if proof_ratio < 0.65 else "Most listed skills are backed by project or work evidence.",
        "why_it_matters": "A skill only listed in a header is easy to doubt; showing where you used it makes your resume defensible.",
    }

    # --- 4. Project Descriptions (12 pts) ---
    if not projects:
        proj_score = 2.0
        proj_ev = "No dedicated Projects section detected."
        proj_fix = "Add 2–3 real projects showing the problem, your role, tech stack, and concrete outcome or demo/repo link."
    else:
        proj_pts = min(4.0, len(projects) * 2.0)
        with_tech = sum(1 for p in projects if p.get("tech_stack"))
        with_bullets = sum(1 for p in projects if (p.get("bullets") or p.get("description")))
        tech_pts = (with_tech / len(projects)) * 4.0
        detail_pts = (with_bullets / len(projects)) * 4.0
        proj_score = proj_pts + tech_pts + detail_pts
        proj_ev = f"{len(projects)} project(s): {with_tech} list tech stack, {with_bullets} include descriptions/bullets."
        proj_fix = "Ensure every project specifies the stack used, what you personally built, and a link (GitHub/demo) if public." if proj_score < 10 else "Projects clearly document stack and implementation."
    cat4 = {
        "key": "project_descriptions",
        "label": "Project Descriptions",
        "score": _clamp(proj_score, 12),
        "max_score": 12,
        "rule": "Checks count (2+ recommended), listed tech stack, and descriptive implementation bullets. Projects count as primary evidence for freshers.",
        "evidence": proj_ev,
        "fix": proj_fix,
        "why_it_matters": "For students and fresh graduates, concrete projects are the strongest proof you can ship working code.",
    }

    # --- 5. Internship & Work Experience (10 pts) ---
    if experience:
        exp_pts = min(4.0, len(experience) * 2.0)
        with_dates = sum(1 for e in experience if e.get("date_range") or e.get("start_date"))
        with_detail = sum(1 for e in experience if len(e.get("bullets") or []) >= 2)
        exp_score = exp_pts + (with_dates / len(experience)) * 3.0 + (with_detail / len(experience)) * 3.0
        exp_ev = f"{len(experience)} experience/internship entry(ies); {with_dates} with dates, {with_detail} with 2+ bullets."
        exp_fix = "Add date ranges and 2–3 concrete bullets per role explaining what you delivered." if exp_score < 8.5 else "Experience entries include timelines and concrete bullets."
    else:
        # Fair scoring for freshers: partial credit if strong projects exist
        exp_score = 4.5 if len(projects) >= 2 else 1.5
        exp_ev = "No internship/work experience section detected (common for freshers)."
        exp_fix = "Add any internships, freelance work, club tech roles, or open-source contributions. Strong projects can partially compensate."
    cat5 = {
        "key": "experience",
        "label": "Internship & Work Experience",
        "score": _clamp(exp_score, 10),
        "max_score": 10,
        "rule": "Evaluates presence of internships/roles, clear dates, and bullet depth (with fair partial credit for fresher project portfolios).",
        "evidence": exp_ev,
        "fix": exp_fix,
        "why_it_matters": "Many entry-level job postings prefer internship exposure; documenting real delivery timelines builds immediate trust.",
    }

    # --- 6. Achievement Representation (10 pts) ---
    metric_bullets = [b for b in all_bullets if METRIC_RE.search(b)]
    verb_bullets = [b for b in all_bullets if b and b.split()[0].lower().strip(",.:;") in ACTION_VERBS]
    ach_ratio = len(metric_bullets) / max(1, len(all_bullets)) if all_bullets else 0.0
    verb_ratio = len(verb_bullets) / max(1, len(all_bullets)) if all_bullets else 0.0
    ach_score = min(5.5, ach_ratio * 11.0) + min(4.5, verb_ratio * 6.5)
    cat6 = {
        "key": "achievements",
        "label": "Achievement Representation",
        "score": _clamp(ach_score, 10),
        "max_score": 10,
        "rule": "Counts bullets starting with strong action verbs and bullets showing verifiable scope or outcomes (without inventing metrics).",
        "evidence": f"{len(verb_bullets)}/{len(all_bullets)} bullets start with action verbs; {len(metric_bullets)}/{len(all_bullets)} include a concrete number or scope.",
        "fix": "Add real scope where you actually know it (e.g., # of endpoints, test cases, dataset size, or verified latency/time saved). Never guess numbers."
        if ach_score < 7.5 else "Bullets clearly express concrete actions and measurable scope.",
        "why_it_matters": "Concrete action verbs and real scope help interviewers quickly grasp what you actually accomplished.",
    }

    # --- 7. Resume Structure & Completeness (10 pts) ---
    present_core = [s for s in ["summary", "education", "skills", "projects"] if s not in (quality.get("missing_sections") or [])]
    struct_score = (len(present_core) / 4.0) * 6.5
    if education:
        struct_score += 2.0
    if certifications:
        struct_score += 1.5
    cat7 = {
        "key": "structure",
        "label": "Resume Structure & Completeness",
        "score": _clamp(struct_score, 10),
        "max_score": 10,
        "rule": "Checks essential sections (summary, skills, projects, education) plus certifications and logical sectioning.",
        "evidence": f"Present core sections: {', '.join(present_core) or 'none'}. Missing: {', '.join(quality.get('missing_sections') or []) or 'none'}.",
        "fix": f"Add missing section(s): {', '.join((quality.get('missing_sections') or [])[:3])}."
        if quality.get("missing_sections") else "All standard resume sections are present.",
        "why_it_matters": "Predictable section labels help busy reviewers locate education, skills, and proof in seconds.",
    }

    # --- 8. Content Clarity (10 pts) ---
    weak_count = len(quality.get("weak_descriptions") or [])
    repeat_count = len(quality.get("repeated_content") or [])
    summary_bonus = 2.0 if 15 <= len(summary.split()) <= 65 else (1.0 if summary else 0.0)
    clarity_score = 8.0 + summary_bonus - min(5.0, weak_count * 1.1) - min(2.0, repeat_count * 0.8)
    cat8 = {
        "key": "clarity",
        "label": "Content Clarity",
        "score": _clamp(clarity_score, 10),
        "max_score": 10,
        "rule": "Rewards a concise 2–3 line summary and penalizes vague phrases ('worked on', 'responsible for') and repeated lines.",
        "evidence": f"Summary length: {len(summary.split())} words; {weak_count} vague phrase(s); {repeat_count} repetition notice(s).",
        "fix": "Tighten your summary to 2–3 focused lines and replace vague openers with direct statements of what you built."
        if clarity_score < 8 else "Descriptions are crisp, varied, and direct.",
        "why_it_matters": "Vague phrases sound passive and make strong work appear less impressive than it really is.",
    }

    # --- 9. Grammar & Spelling (8 pts) ---
    typos = quality.get("spelling_grammar_issues") or []
    gram_score = 8.0 - min(6.0, len(typos) * 1.8)
    cat9 = {
        "key": "grammar_spelling",
        "label": "Grammar & Spelling",
        "score": _clamp(gram_score, 8),
        "max_score": 8,
        "rule": "Scans for common technical and English misspellings found in student and tech resumes.",
        "evidence": f"{len(typos)} potential typo(s) detected" + (f": {', '.join(t['found'] for t in typos[:4])}" if typos else "."),
        "fix": f"Review and fix: {', '.join(t['found'] + ' → ' + t['suggestion'] for t in typos[:4])}."
        if typos else "No common spelling errors flagged. Still proofread aloud before submitting.",
        "why_it_matters": "Spelling slips distract reviewers and can signal carelessness for detail-oriented roles.",
    }

    # --- 10. Career Field Alignment (8 pts) ---
    align_hits = len(matched_core) + len(matched_bonus)
    links_bonus = 1.5 if (contact.get("github") or contact.get("portfolio") or contact.get("linkedin")) else 0.0
    align_score = min(6.5, (align_hits / max(1, len(core_skills) + 2)) * 6.5) + links_bonus
    cat10 = {
        "key": "field_relevance",
        "label": f"Relevance to {profile_key}",
        "score": _clamp(align_score, 8),
        "max_score": 8,
        "rule": f"Measures overall focus toward {profile_key} including relevant skills and verifiable profile links (GitHub/LinkedIn/Portfolio).",
        "evidence": f"{align_hits} role-aligned skill signals; links present: {', '.join(k for k in ('github', 'linkedin', 'portfolio') if contact.get(k)) or 'none'}.",
        "fix": "Add a working GitHub or LinkedIn URL so reviewers can verify your projects and background."
        if not links_bonus else f"Well aligned with {profile_key} expectations.",
        "why_it_matters": "External links let recruiters immediately verify your code and contributions instead of relying on claims alone.",
    }

    categories = [cat1, cat2, cat3, cat4, cat5, cat6, cat7, cat8, cat9, cat10]
    overall = round(sum(c["score"] for c in categories), 1)

    strengths = [
        f"{c['label']}: {c['evidence']}"
        for c in categories
        if (c["score"] / c["max_score"]) >= 0.78
    ]
    weaknesses = [
        f"{c['label']} ({c['score']}/{c['max_score']}): {c['evidence']}"
        for c in sorted(categories, key=lambda x: x["score"] / x["max_score"])
        if (c["score"] / c["max_score"]) < 0.65
    ]

    recommendations = []
    for c in sorted(categories, key=lambda x: x["score"] / x["max_score"]):
        if (c["score"] / c["max_score"]) < 0.85:
            priority = "high" if (c["score"] / c["max_score"]) < 0.55 else ("medium" if (c["score"] / c["max_score"]) < 0.75 else "low")
            recommendations.append({
                "category": c["label"],
                "priority": priority,
                "action": c["fix"],
                "why_it_matters": c["why_it_matters"],
                "potential_gain": round(c["max_score"] - c["score"], 1),
            })

    return {
        "target_field": profile_key,
        "overall_score": overall,
        "category_scores": categories,
        "strengths": strengths,
        "weaknesses": weaknesses,
        "missing_sections": quality.get("missing_sections") or [],
        "weak_descriptions": quality.get("weak_descriptions") or [],
        "spelling_grammar_issues": typos,
        "formatting_issues": quality.get("formatting_issues") or [],
        "repeated_content": quality.get("repeated_content") or [],
        "recommendations": recommendations[:8],
        "scoring_method": "rule-based-v1.0",
        "disclaimer": (
            "Estimated score based on transparent rules and evidence in your resume. "
            "No tool can guarantee passing every employer's ATS or screening process."
        ),
    }

