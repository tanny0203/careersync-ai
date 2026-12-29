"""Skill Gap Analysis & Fresher-Friendly Career Improvement Roadmap."""
from __future__ import annotations

from typing import Any, Dict, List

from .skills_catalog import get_learning_pack


def build_skill_gap_report(match_result: Dict[str, Any]) -> Dict[str, Any]:
    """Generate a prioritized, non-overwhelming improvement roadmap with buildable mini-projects."""
    proven = match_result.get("proven_skills") or []
    claimed = match_result.get("claimed_skills") or []
    missing = match_result.get("missing_skills") or []

    possessed = [{"skill": p["skill"], "category": p.get("category", "technical"), "evidence_status": "proven"} for p in proven]
    needs_improvement = [
        {
            "skill": c["skill"],
            "category": c.get("category", "technical"),
            "importance": c.get("importance", "essential"),
            "reason": "Listed in your resume, but needs a concrete project or internship bullet to become proven.",
        }
        for c in claimed
    ]
    missing_clean = [
        {
            "skill": m["skill"],
            "category": m.get("category", "technical"),
            "importance": m.get("importance", "essential"),
        }
        for m in missing
    ]

    roadmap: List[Dict[str, Any]] = []
    suggested_projects: List[Dict[str, Any]] = []
    certifications: List[Dict[str, Any]] = []

    # Cap roadmap at top 8 highest-leverage items so users are not overwhelmed
    candidates = []
    for m in missing_clean:
        prio = "high" if m["importance"] == "essential" else ("medium" if m["importance"] == "preferred" else "low")
        candidates.append((0 if prio == "high" else (1 if prio == "medium" else 2), m["skill"], prio, "missing"))
    for c in needs_improvement:
        prio = "high" if c["importance"] == "essential" else "medium"
        candidates.append((0 if prio == "high" else 1, c["skill"], prio, "claimed_needs_proof"))

    candidates.sort(key=lambda x: (x[0], x[1]))

    for _rank, skill, priority, gap_type in candidates[:8]:
        pack = get_learning_pack(skill)
        roadmap.append({
            "skill": skill,
            "priority": priority,
            "gap_type": gap_type,
            "topics": pack["topics"],
            "mini_project": pack["mini_project"],
            "certifications": pack["certifications"],
            "resources": pack["resources"],
            "completed": False,
        })
        if len(suggested_projects) < 5:
            suggested_projects.append({
                "skill": skill,
                "priority": priority,
                "project_idea": pack["mini_project"],
            })
        if pack["certifications"] and len(certifications) < 5:
            certifications.append({
                "skill": skill,
                "recommendation": pack["certifications"][0],
            })

    return {
        "possessed_skills": possessed,
        "needs_improvement": needs_improvement,
        "missing_skills": missing_clean,
        "roadmap": roadmap,
        "suggested_projects": suggested_projects,
        "certifications": certifications,
        "progress_percent": 0.0,
    }

