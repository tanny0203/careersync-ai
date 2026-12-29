"""Proven / Claimed / Missing Job Matching Engine.

Differentiates:
- PROVEN: Skill appears inside an actual project, internship, or work experience entry (defensible evidence!)
- CLAIMED: Skill is only listed in the Skills section or profile list with no supporting project/experience line
- MISSING: Skill does not appear in the candidate's verified resume or profile (never assumed!)
"""
from __future__ import annotations

import math
import re
from collections import Counter
from typing import Any, Dict, List

from .skills_catalog import SKILL_CATALOG, get_related_skills, normalize_skill

STOPWORDS = {
    "the", "and", "for", "with", "that", "this", "from", "are", "you", "your", "will", "have",
    "has", "our", "not", "but", "all", "can", "who", "was", "were", "been", "into", "more",
    "about", "their", "them", "also", "such", "other", "than", "then", "when", "where", "which",
    "work", "working", "team", "experience", "skills", "role", "ability", "strong", "knowledge",
    "understanding", "looking", "build", "using", "good", "excellent", "years", "including",
}


def _tokenize(text: str) -> List[str]:
    return [w for w in re.findall(r"[a-zA-Z0-9+#\.]{2,}", (text or "").lower()) if w not in STOPWORDS]


def _cosine_similarity(text_a: str, text_b: str) -> float:
    ta = Counter(_tokenize(text_a))
    tb = Counter(_tokenize(text_b))
    if not ta or not tb:
        return 0.0
    common = set(ta) & set(tb)
    dot = sum(ta[k] * tb[k] for k in common)
    norm_a = math.sqrt(sum(v * v for v in ta.values()))
    norm_b = math.sqrt(sum(v * v for v in tb.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def _skill_pattern(skill_name: str) -> re.Pattern:
    aliases = [skill_name]
    if skill_name in SKILL_CATALOG:
        aliases.extend(SKILL_CATALOG[skill_name][1])
    parts = sorted(set(aliases), key=len, reverse=True)
    escaped = "|".join(re.escape(p) for p in parts)
    return re.compile(rf"(?<![a-zA-Z0-9+#])(?:{escaped})(?![a-zA-Z0-9+#])", re.IGNORECASE)


def match_resume_to_job(
    parsed_resume: Dict[str, Any],
    raw_resume_text: str,
    profile_skills: List[str],
    jd_extracted: Dict[str, Any],
    jd_raw_text: str,
) -> Dict[str, Any]:
    """Compare candidate resume + profile strictly against JD requirements using Proven / Claimed / Missing."""
    projects = parsed_resume.get("projects") or []
    experiences = parsed_resume.get("experience") or []
    certifications = parsed_resume.get("certifications") or []
    education = parsed_resume.get("education") or []

    # Build searchable evidence items (every project bullet & experience bullet)
    evidence_units: List[Dict[str, str]] = []
    for exp in experiences:
        label = f"Experience: {exp.get('role', '')} @ {exp.get('company', '')}".strip(" @:")
        for b in exp.get("bullets") or []:
            evidence_units.append({"source": label, "text": str(b)})
    for proj in projects:
        title = proj.get("title", "Project")
        stack_txt = ", ".join(proj.get("tech_stack") or [])
        if stack_txt:
            evidence_units.append({"source": f"Project: {title} (stack)", "text": stack_txt})
        if proj.get("description"):
            evidence_units.append({"source": f"Project: {title}", "text": str(proj["description"])})
        for b in proj.get("bullets") or []:
            evidence_units.append({"source": f"Project: {title}", "text": str(b)})
    for cert in certifications:
        cname = cert if isinstance(cert, str) else f"{cert.get('name', '')} {cert.get('issuer', '')}"
        if cname.strip():
            evidence_units.append({"source": "Certification", "text": cname.strip()})

    listed_skills = {
        normalize_skill(str(s))
        for s in (list(parsed_resume.get("skills") or []) + list(profile_skills or []))
        if str(s).strip()
    }
    listed_low = {s.lower() for s in listed_skills}
    raw_low = (raw_resume_text or "").lower()

    # Gather JD requirements with weights
    req_breakdown = jd_extracted.get("requirements_breakdown") or {}
    essential = req_breakdown.get("essential") or []
    preferred = req_breakdown.get("preferred") or []
    additional = req_breakdown.get("additional") or []

    all_reqs: List[Dict[str, str]] = []
    seen_req: set[str] = set()
    for tier, items in [("essential", essential), ("preferred", preferred), ("additional", additional)]:
        for item in items:
            name = normalize_skill(item.get("name", ""))
            if name and name not in seen_req:
                seen_req.add(name)
                all_reqs.append({
                    "skill": name,
                    "category": item.get("category") or SKILL_CATALOG.get(name, ("technical", []))[0],
                    "importance": tier,
                })

    proven_skills: List[Dict[str, Any]] = []
    claimed_skills: List[Dict[str, Any]] = []
    missing_skills: List[Dict[str, Any]] = []
    partially_matched: List[Dict[str, Any]] = []

    candidate_all_skills = set(listed_skills)
    for unit in evidence_units:
        for req in all_reqs:
            if _skill_pattern(req["skill"]).search(unit["text"]):
                candidate_all_skills.add(req["skill"])

    weighted_total = 0.0
    weighted_earned = 0.0
    proven_weight = 0.0
    tier_weights = {"essential": 3.0, "preferred": 1.5, "additional": 0.75}

    for req in all_reqs:
        skill = req["skill"]
        tier = req["importance"]
        weight = tier_weights.get(tier, 1.0)
        weighted_total += weight
        pat = _skill_pattern(skill)

        # Look for concrete proof in projects / internships / work / certs
        hits = [
            {"source": u["source"], "excerpt": u["text"][:180]}
            for u in evidence_units
            if pat.search(u["text"])
        ]
        if hits:
            proven_skills.append({
                "skill": skill,
                "category": req["category"],
                "importance": tier,
                "evidence": hits[:3],
                "status": "proven",
            })
            weighted_earned += weight * 1.0
            proven_weight += weight
        elif skill.lower() in listed_low or pat.search(raw_low):
            claimed_skills.append({
                "skill": skill,
                "category": req["category"],
                "importance": tier,
                "reason": "Listed in your skills section/profile, but not yet shown inside any project or experience bullet.",
                "status": "claimed",
            })
            weighted_earned += weight * 0.55
        else:
            # Check for related skill (partial transferability)
            related = get_related_skills(skill) & candidate_all_skills
            if related:
                partially_matched.append({
                    "skill": skill,
                    "category": req["category"],
                    "importance": tier,
                    "related_skills": sorted(related),
                    "reason": f"Related skill(s) found ({', '.join(sorted(related))}), which helps ramp up quickly — but do not claim {skill} unless you actually used it.",
                })
                weighted_earned += weight * 0.25
            missing_skills.append({
                "skill": skill,
                "category": req["category"],
                "importance": tier,
                "status": "missing",
            })

    # Blend rule-based evidence score (82%) + lexical similarity (18%)
    skill_score = (weighted_earned / max(0.01, weighted_total)) * 100.0 if all_reqs else 50.0
    text_sim = _cosine_similarity(raw_resume_text, jd_raw_text) * 100.0
    compatibility = round(min(100.0, max(0.0, skill_score * 0.82 + min(100.0, text_sim * 1.6) * 0.18)), 1)
    proven_pct = round((proven_weight / max(0.01, weighted_total)) * 100.0, 1) if all_reqs else 0.0
    total_matched_or_claimed = len(proven_skills) + len(claimed_skills)
    claimed_ratio = round((len(claimed_skills) / max(1, total_matched_or_claimed)) * 100.0, 1) if total_matched_or_claimed else 0.0

    # Rank relevant projects
    relevant_projects: List[Dict[str, Any]] = []
    req_names = [r["skill"] for r in all_reqs]
    for proj in projects:
        blob = " ".join([
            str(proj.get("title", "")),
            str(proj.get("description", "")),
            " ".join(proj.get("tech_stack") or []),
            " ".join(proj.get("bullets") or []),
        ])
        matched = [r for r in req_names if _skill_pattern(r).search(blob)]
        sim = _cosine_similarity(blob, jd_raw_text)
        if matched or sim > 0.08:
            relevant_projects.append({
                "title": proj.get("title", "Project"),
                "matched_skills": matched,
                "relevance_score": round(min(100.0, len(matched) * 18 + sim * 60), 1),
            })
    relevant_projects.sort(key=lambda x: x["relevance_score"], reverse=True)

    # Rank relevant experience
    relevant_experience: List[Dict[str, Any]] = []
    for exp in experiences:
        blob = " ".join([str(exp.get("role", "")), str(exp.get("company", "")), " ".join(exp.get("bullets") or [])])
        matched = [r for r in req_names if _skill_pattern(r).search(blob)]
        sim = _cosine_similarity(blob, jd_raw_text)
        if matched or sim > 0.06:
            relevant_experience.append({
                "role": exp.get("role", "Experience"),
                "company": exp.get("company", ""),
                "matched_skills": matched,
                "relevance_score": round(min(100.0, len(matched) * 20 + sim * 60), 1),
            })
    relevant_experience.sort(key=lambda x: x["relevance_score"], reverse=True)

    # Qualification gaps
    qualification_gaps: List[str] = []
    exp_req = jd_extracted.get("experience_requirement") or ""
    years_m = re.search(r"(\d+)\s*\+?\s*years?", exp_req, re.I)
    if years_m and int(years_m.group(1)) >= 2 and len(experiences) <= 1:
        qualification_gaps.append(f"Role asks for '{exp_req}', while your resume currently lists {len(experiences)} experience entry(ies). Highlight substantial projects and internships.")
    edu_reqs = jd_extracted.get("education_requirements") or []
    if edu_reqs and not education:
        qualification_gaps.append(f"Job mentions education ({', '.join(edu_reqs[:2])}), but no Education section was detected in your resume.")
    for cert in jd_extracted.get("certifications") or []:
        if not any(cert.lower() in (c if isinstance(c, str) else c.get("name", "")).lower() for c in certifications):
            qualification_gaps.append(f"Certification mentioned: {cert} (not found in your resume).")

    # Actionable recommendations
    recommendations: List[str] = []
    if claimed_skills:
        top_claimed = ", ".join(c["skill"] for c in claimed_skills[:4])
        recommendations.append(
            f"Turn {len(claimed_skills)} claimed skill(s) into proven evidence: add concrete project or internship bullets showing how you actually used {top_claimed}."
        )
    if missing_skills:
        ess_missing = [m["skill"] for m in missing_skills if m["importance"] == "essential"]
        if ess_missing:
            recommendations.append(
                f"Essential gap(s): {', '.join(ess_missing[:4])}. Do NOT add these unless you genuinely build or learn them first."
            )
    if relevant_projects:
        recommendations.append(
            f"Lead with your most relevant project: '{relevant_projects[0]['title']}' (matches {', '.join(relevant_projects[0]['matched_skills'][:4]) or 'role context'})."
        )

    explanation = (
        f"Estimated match: {compatibility}% ({len(proven_skills)} proven, {len(claimed_skills)} claimed-only, "
        f"{len(missing_skills)} missing across {len(all_reqs)} extracted requirements). "
        "Proven skills count 100%, claimed-only skills count 55%, related skills count 25%, and missing skills count 0% — "
        "never assumed simply because they appear in the job description."
    )

    return {
        "compatibility_score": compatibility,
        "proven_score": proven_pct,
        "claimed_ratio": claimed_ratio,
        "proven_skills": proven_skills,
        "claimed_skills": claimed_skills,
        "missing_skills": missing_skills,
        "partially_matched": partially_matched,
        "relevant_projects": relevant_projects,
        "relevant_experience": relevant_experience,
        "missing_keywords": [m["skill"] for m in missing_skills],
        "qualification_gaps": qualification_gaps,
        "requirements_breakdown": req_breakdown,
        "recommendations": recommendations,
        "explanation": explanation,
        "matching_method": "evidence-rule-matcher-v1.0",
    }

