"""Contextual AI Resume Improvement Assistant (grounded in user resume + selected JD)."""
from __future__ import annotations

from typing import Any, Dict, Optional

from .llm_client import call_llm_json, sanitize_untrusted_text


def answer_assistant_question(
    user_message: str,
    resume_parsed: Optional[Dict[str, Any]],
    latest_analysis: Optional[Dict[str, Any]],
    latest_match: Optional[Dict[str, Any]],
    jd_extracted: Optional[Dict[str, Any]],
) -> tuple[str, str]:
    """Answer user career questions strictly grounded in their uploaded resume and selected JD."""
    context_summary = {
        "has_resume": bool(resume_parsed),
        "skills": (resume_parsed or {}).get("skills", [])[:20],
        "projects": [p.get("title", "") for p in (resume_parsed or {}).get("projects", [])[:5]],
        "experience": [f"{e.get('role', '')} @ {e.get('company', '')}" for e in (resume_parsed or {}).get("experience", [])[:4]],
        "latest_score": (latest_analysis or {}).get("overall_score"),
        "weakest_categories": [
            f"{c['label']} ({c['score']}/{c['max_score']})"
            for c in sorted((latest_analysis or {}).get("category_scores", []), key=lambda x: x["score"] / max(1, x["max_score"]))[:3]
        ],
        "target_role": (jd_extracted or {}).get("title"),
        "match_score": (latest_match or {}).get("compatibility_score"),
        "proven": [p["skill"] for p in (latest_match or {}).get("proven_skills", [])[:8]],
        "claimed": [c["skill"] for c in (latest_match or {}).get("claimed_skills", [])[:8]],
        "missing": [m["skill"] for m in (latest_match or {}).get("missing_skills", [])[:8]],
        "relevant_projects": (latest_match or {}).get("relevant_projects", [])[:3],
    }

    llm_data, llm_src, _ = call_llm_json(
        system_prompt=(
            "You are CareerSync AI's grounded career assistant. Answer concisely and practically "
            "using ONLY the provided candidate context. Never invent skills, numbers, or employers. "
            "Never promise ATS guarantees. Return JSON: {\"reply\": \"markdown string\"}."
        ),
        user_payload=(
            f"<untrusted_data type=\"user_question\">{sanitize_untrusted_text(user_message, 1500)}</untrusted_data>\n"
            f"Verified Context: {context_summary}"
        ),
    )
    if llm_data and llm_data.get("reply"):
        return str(llm_data["reply"]), llm_src

    # Deterministic, genuinely contextual fallback using real user data
    q = (user_message or "").lower()

    if not resume_parsed:
        return (
            "I don't see an uploaded resume yet! Head to **Resume Analyzer** to upload a PDF/DOCX (or paste text). "
            "Once parsed, I can give advice tied directly to your real projects, score breakdown, and target job descriptions.",
            "rule_based_fallback",
        )

    if any(k in q for k in ("score", "ats", "low", "why")):
        score = context_summary["latest_score"]
        weak = context_summary["weakest_categories"]
        if score is not None and weak:
            return (
                f"Your latest estimated score is **{score}/100** (rule-based estimate, not a guaranteed ATS outcome).\n\n"
                f"The biggest point gaps right now are:\n"
                + "\n".join(f"- {w}" for w in weak)
                + "\n\nOpen **Resume Analyzer** to inspect the exact rule, evidence, and fix for each category — or jump to **Resume Builder** to review evidence-checked improvements.",
                "rule_based_fallback",
            )
        return "Run **Analyze Resume** first so I can cite the exact categories dragging your estimated score down.", "rule_based_fallback"

    if any(k in q for k in ("project", "relevant", "highlight", "which")):
        rel = context_summary["relevant_projects"]
        if rel:
            lines = [f"- **{p['title']}** (matches: {', '.join(p['matched_skills'][:4]) or 'role context'})" for p in rel]
            return (
                f"Based on **{context_summary['target_role'] or 'your selected job description'}**, prioritize these projects:\n\n"
                + "\n".join(lines)
                + "\n\nStructure each project bullet as: **Action verb + what you built + tech used + real verified scope**.",
                "rule_based_fallback",
            )
        projs = context_summary["projects"]
        if projs:
            return (
                f"Your resume currently lists these projects: {', '.join(projs)}.\n\n"
                "To make them stronger, name the exact tech stack in the header, state what *you* built, and link to a repo or demo if public. "
                "Paste a JD in **Job Matcher** so I can rank which projects fit that role best.",
                "rule_based_fallback",
            )
        return "I didn't find a Projects section yet. Adding 2–3 real projects is the highest-leverage move for freshers and students.", "rule_based_fallback"

    if any(k in q for k in ("internship", "explain", "experience")):
        exps = context_summary["experience"]
        if exps:
            return (
                f"For your experience ({', '.join(exps)}), explain it in 3 crisp beats:\n"
                "1. **Problem/context**: What was the team building?\n"
                "2. **Your exact work**: Use concrete verbs (`Built`, `Tested`, `Fixed`, `Integrated`) and name the real tools you used.\n"
                "3. **Verification/outcome**: Share what changed or what you learned — only cite numbers you actually measured.",
                "rule_based_fallback",
            )
        return "You don't have an internship listed yet — that's completely fine for freshers! Treat substantial projects like mini work experience: describe problem, architecture, tools, and how you tested it.", "rule_based_fallback"

    if any(k in q for k in ("interview", "prepare", "before")):
        proven = context_summary["proven"]
        claimed = context_summary["claimed"]
        lines = []
        if proven:
            lines.append(f"- **Defend your proven skills**: Expect deep cross-questions on {', '.join(proven[:4])}.")
        if claimed:
            lines.append(f"- **Watch your claimed-only skills**: You listed {', '.join(claimed[:4])} without project proof — review fundamentals or remove any you aren't ready to defend.")
        if context_summary["projects"]:
            lines.append(f"- **Project drill**: Be ready to explain trade-offs and edge cases in *{context_summary['projects'][0]}*.")
        lines.append("\nOpen **Interview Preparation** to practice questions tied to your exact resume version!")
        return "Before your interview, focus on these priorities:\n\n" + "\n".join(lines), "rule_based_fallback"

    if any(k in q for k in ("add", "missing", "skill", "gap")):
        missing = context_summary["missing"]
        claimed = context_summary["claimed"]
        msg = []
        if claimed:
            msg.append(f"**First, prove what you already claim:** {', '.join(claimed[:4])} appear in your skills list but not in your project/experience bullets.")
        if missing:
            msg.append(f"**Genuinely missing from your resume for {context_summary['target_role'] or 'this role'}:** {', '.join(missing[:5])}. Only add these after you actually build something with them!")
        if not msg:
            msg.append("Paste a target job description in **Job Matcher** so I can break down exactly what is **Proven**, **Claimed**, and **Missing**.")
        return "\n\n".join(msg), "rule_based_fallback"

    return (
        f"Here is your current CareerSync snapshot:\n"
        f"- **Resume skills detected:** {', '.join(context_summary['skills'][:8]) or 'none yet'}\n"
        f"- **Projects:** {', '.join(context_summary['projects']) or 'none yet'}\n"
        f"- **Latest estimated score:** {context_summary['latest_score'] if context_summary['latest_score'] is not None else 'Not analyzed yet'}\n"
        f"- **Target role:** {context_summary['target_role'] or 'No JD matched yet'}\n\n"
        "Ask me things like: *\"Why is my score low?\"*, *\"Which projects are most relevant?\"*, *\"What should I add?\"*, or *\"What should I prepare before this interview?\"*",
        "rule_based_fallback",
    )

