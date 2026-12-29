"""Multi-signal Job Role Recommendation Engine.

Combines skills, education background, experience level, preferred roles,
preferred locations, and career interests — never keyword similarity alone.
"""
from __future__ import annotations

from typing import Any, Dict, List

from .skills_catalog import ROLE_PROFILES, normalize_skill


def recommend_roles(
    user_skills: List[str],
    education_fields: List[str],
    experience_level: str,
    experience_count: int,
    project_count: int,
    preferred_roles: List[str],
    preferred_locations: List[str],
    career_interests: List[str],
) -> List[Dict[str, Any]]:
    skill_set = {normalize_skill(s) for s in user_skills if s}
    edu_blob = " ".join(education_fields).lower()
    pref_blob = " ".join(preferred_roles + career_interests).lower()
    is_fresher = "fresher" in (experience_level or "").lower() or "student" in (experience_level or "").lower() or experience_count == 0

    results: List[Dict[str, Any]] = []
    for role_name, spec in ROLE_PROFILES.items():
        core = spec["core"]
        bonus = spec["bonus"]
        matched_core = [s for s in core if s in skill_set]
        matched_bonus = [s for s in bonus if s in skill_set]
        missing_core = [s for s in core if s not in skill_set]

        # 1. Skills fit (55%)
        skill_pts = (len(matched_core) / max(1, len(core))) * 42.0 + (len(matched_bonus) / max(1, len(bonus))) * 13.0

        # 2. Education fit (15%)
        edu_pts = 8.0
        if any(k in edu_blob for k in ("computer", "software", "information", "cs", "it", "bca", "mca", "b.tech", "b.e")):
            edu_pts = 15.0
        elif "data" in role_name.lower() and any(k in edu_blob for k in ("math", "stat", "data", "economics", "science")):
            edu_pts = 15.0

        # 3. Experience & project readiness (15%)
        exp_pts = 6.0
        if experience_count >= 1:
            exp_pts += 5.0
        if project_count >= 2:
            exp_pts += 4.0
        elif project_count == 1:
            exp_pts += 2.0

        # 4. Career interest / preferred role alignment (15%)
        int_pts = 0.0
        rn_low = role_name.lower()
        if rn_low in pref_blob or any(word in pref_blob for word in rn_low.split("/") for word in word.split() if len(word) > 3):
            int_pts = 15.0

        total = round(min(100.0, skill_pts + edu_pts + exp_pts + int_pts), 1)
        reasons = []
        if matched_core:
            reasons.append(f"Matches core skills: {', '.join(matched_core[:4])}")
        if int_pts > 0:
            reasons.append("Aligns with your stated preferred roles/interests")
        if is_fresher and project_count >= 2:
            reasons.append("Strong fresher project portfolio helps offset thin work history")

        results.append({
            "role": role_name,
            "fit_score": total,
            "level_hint": spec["level_hint"],
            "matched_skills": matched_core + matched_bonus,
            "skills_to_build": missing_core[:3],
            "reasons": reasons or ["Based on transferable CS/technical fundamentals"],
            "suggested_locations": preferred_locations[:3] or ["Bengaluru", "Hyderabad", "Pune", "Remote"],
        })

    results.sort(key=lambda x: x["fit_score"], reverse=True)
    return results[:6]

