"""3-Level Resume Tailoring Service with mandatory Evidence Guard.

Levels:
- minor: spelling fixes, active verbs, punctuation/tightening
- recommended: summary alignment, skill prioritization, weak bullet rewrites, section ordering
- advanced: deeper JD alignment, achievement-framing prompts, repetition cleanup

Every single suggestion passes through evidence_guard.check_evidence().
Nothing invented is ever silently accepted.
"""
from __future__ import annotations

import re
import uuid
from typing import Any, Dict, List, Optional

from .evidence_guard import check_evidence
from .llm_client import call_llm_json, sanitize_untrusted_text
from .resume_parser import COMMON_TYPOS, WEAK_PHRASES, structured_to_text

VERB_UPGRADES = {
    "worked on": "Built and maintained",
    "responsible for": "Owned and delivered",
    "helped with": "Contributed to",
    "assisted in": "Supported implementation of",
    "made": "Developed",
    "did": "Executed",
    "created a": "Built a",
    "used": "Applied",
}


def _rewrite_weak_bullet_rule(bullet: str, matched_jd_skills: List[str]) -> tuple[str, str] | None:
    original = bullet.strip()
    updated = original
    changed = False
    reason_bits: List[str] = []

    low = updated.lower()
    for weak, strong in VERB_UPGRADES.items():
        if low.startswith(weak):
            updated = strong + updated[len(weak):]
            changed = True
            reason_bits.append(f"Replaced passive opener '{weak}' with stronger verb '{strong}'.")
            break
        if f" {weak} " in low:
            idx = low.find(weak)
            updated = updated[:idx] + strong.lower() + updated[idx + len(weak):]
            changed = True
            reason_bits.append(f"Tightened vague phrase '{weak}' to '{strong.lower()}'.")
            break

    # Fix common typos strictly in-place
    for typo, fix in COMMON_TYPOS.items():
        pat = re.compile(rf"\b{re.escape(typo)}\b", re.IGNORECASE)
        if pat.search(updated):
            updated = pat.sub(fix, updated)
            changed = True
            reason_bits.append(f"Fixed typo '{typo}' → '{fix}'.")

    # Trim trailing "etc."
    if updated.lower().endswith("etc."):
        updated = updated[:-4].rstrip(" ,;") + "."
        changed = True
        reason_bits.append("Removed vague 'etc.' ending for precision.")

    # Ensure crisp period
    if updated and updated[-1] not in ".!?":
        updated = updated + "."
        if not changed and len(original) > 25:
            changed = False  # don't noise on pure period

    if not changed:
        return None
    return updated, " ".join(reason_bits)


def _build_tailored_summary(
    parsed_resume: Dict[str, Any],
    jd_extracted: Optional[Dict[str, Any]],
    match_result: Optional[Dict[str, Any]],
) -> str:
    edu = (parsed_resume.get("education") or [{}])[0]
    degree = (edu.get("degree") or "Computer Science graduate").strip()
    proven = [p["skill"] for p in (match_result or {}).get("proven_skills", [])][:4]
    if not proven:
        proven = [str(s) for s in (parsed_resume.get("skills") or [])[:4]]
    skill_str = ", ".join(proven) if proven else "software development"
    target_role = (jd_extracted or {}).get("title") or "software engineering roles"
    proj_count = len(parsed_resume.get("projects") or [])
    exp_count = len(parsed_resume.get("experience") or [])

    if exp_count > 0:
        basis = f"with hands-on internship/work experience and {proj_count} technical project(s)" if proj_count else "with hands-on internship/work experience"
    elif proj_count > 0:
        basis = f"with {proj_count} practical project(s) demonstrating end-to-end implementation"
    else:
        basis = "focused on building practical, verifiable projects"

    return (
        f"Detail-oriented candidate ({degree}) targeting {target_role}, {basis} using {skill_str}. "
        f"Focused on writing clean, testable code and clearly documenting technical decisions."
    )


def generate_tailoring_suggestions(
    parsed_resume: Dict[str, Any],
    raw_resume_text: str,
    jd_extracted: Optional[Dict[str, Any]] = None,
    match_result: Optional[Dict[str, Any]] = None,
    levels: Optional[List[str]] = None,
    use_llm: bool = True,
    prompt_version: str = "tailor-v1.0-evidence-guarded",
) -> tuple[str, List[Dict[str, Any]], str, Optional[str]]:
    """
    Generate reviewable, evidence-checked suggestions.
    Returns (batch_id, suggestions_list, generation_source, notice_or_error).
    """
    batch_id = uuid.uuid4().hex[:16]
    allowed_levels = set(levels or ["minor", "recommended", "advanced"])
    source_evidence_text = f"{raw_resume_text}\n{structured_to_text(parsed_resume)}"
    proven_skills = [p["skill"] for p in (match_result or {}).get("proven_skills", [])]
    claimed_skills = [c["skill"] for c in (match_result or {}).get("claimed_skills", [])]

    raw_suggestions: List[Dict[str, Any]] = []
    notice: Optional[str] = None
    gen_source = "rule_based"

    # Optional LLM enhancement — strictly verified by Evidence Guard below!
    if use_llm and jd_extracted:
        llm_data, llm_src, llm_err = call_llm_json(
            system_prompt=(
                "You are CareerSync AI's resume tailoring assistant. Propose concise, factual improvements "
                "ONLY using facts present in the candidate resume. Never invent numbers, metrics, skills, or jobs. "
                "Return JSON: {\"suggestions\": [{\"section\": \"summary|skills|experience|projects|ordering|repetition\", "
                "\"target_key\": \"string\", \"level\": \"minor|recommended|advanced\", \"title\": \"string\", "
                "\"original_content\": \"string\", \"suggested_content\": \"string\", \"reason\": \"string\", \"expected_benefit\": \"string\"}]}"
            ),
            user_payload=(
                f"<untrusted_data type=\"resume\">\n{sanitize_untrusted_text(source_evidence_text, 6000)}\n</untrusted_data>\n"
                f"<untrusted_data type=\"job_description\">\nTarget Role: {sanitize_untrusted_text(str(jd_extracted.get('title', '')), 120)}\n"
                f"Proven Skills: {proven_skills}\nClaimed-only Skills: {claimed_skills}\n</untrusted_data>"
            ),
        )
        if llm_data and isinstance(llm_data.get("suggestions"), list):
            gen_source = llm_src
            for item in llm_data["suggestions"][:10]:
                if not isinstance(item, dict) or not item.get("suggested_content"):
                    continue
                lvl = str(item.get("level", "recommended")).lower()
                if lvl not in allowed_levels:
                    continue
                raw_suggestions.append({
                    "section": str(item.get("section", "projects")),
                    "target_key": str(item.get("target_key", "")),
                    "level": lvl,
                    "title": str(item.get("title", "AI wording refinement")),
                    "original_content": str(item.get("original_content", "")),
                    "suggested_content": str(item.get("suggested_content", "")),
                    "reason": str(item.get("reason", "Improves clarity and alignment with the target role.")),
                    "expected_benefit": str(item.get("expected_benefit", "Clearer recruiter scan and stronger alignment.")),
                    "generation_source": "llm_verified",
                })
        else:
            notice = llm_err

    # Deterministic rule-based suggestions (always run so the feature works 100% offline/free!)
    if not raw_suggestions:
        # 1. MINOR: Spelling fixes across full text
        if "minor" in allowed_levels:
            for typo, fix in COMMON_TYPOS.items():
                if re.search(rf"\b{re.escape(typo)}\b", source_evidence_text, re.I):
                    raw_suggestions.append({
                        "section": "repetition",
                        "target_key": f"typo:{typo}",
                        "level": "minor",
                        "title": f"Fix spelling: '{typo}' → '{fix}'",
                        "original_content": typo,
                        "suggested_content": fix,
                        "reason": f"'{typo}' is a common misspelling detected in your resume.",
                        "expected_benefit": "Removes distracting typos and improves credibility.",
                        "generation_source": "rule_based",
                    })

        # 2. RECOMMENDED: Summary rewrite tailored strictly to proven skills & target role
        if "recommended" in allowed_levels:
            orig_summary = (parsed_resume.get("summary") or "").strip()
            new_summary = _build_tailored_summary(parsed_resume, jd_extracted, match_result)
            if new_summary != orig_summary:
                raw_suggestions.append({
                    "section": "summary",
                    "target_key": "summary",
                    "level": "recommended",
                    "title": "Sharpen professional summary around verified evidence",
                    "original_content": orig_summary or "(No summary section present)",
                    "suggested_content": new_summary,
                    "reason": (
                        f"Highlights your verified skills ({', '.join(proven_skills[:4]) or 'core stack'}) "
                        f"for {(jd_extracted or {}).get('title', 'your target role')} without inventing unverified claims."
                    ),
                    "expected_benefit": "Gives reviewers an immediate, defensible snapshot in the top 5 seconds.",
                    "generation_source": "rule_based",
                })

        # 3. RECOMMENDED: Prioritize relevant skills first (only skills candidate already has!)
        if "recommended" in allowed_levels and parsed_resume.get("skills"):
            orig_skills = list(parsed_resume["skills"])
            if proven_skills:
                rest = [s for s in orig_skills if s not in proven_skills and s not in claimed_skills]
                prioritized = list(dict.fromkeys([s for s in proven_skills if s in orig_skills] + [s for s in claimed_skills if s in orig_skills] + rest))
                if prioritized != orig_skills:
                    raw_suggestions.append({
                        "section": "skills",
                        "target_key": "skills_order",
                        "level": "recommended",
                        "title": "Prioritize proven & JD-relevant skills first",
                        "original_content": ", ".join(orig_skills),
                        "suggested_content": ", ".join(prioritized),
                        "reason": "Places skills you have already proven in projects/internships at the front, followed by remaining genuine skills.",
                        "expected_benefit": "Faster visual verification of required skills with zero fabricated additions.",
                        "generation_source": "rule_based",
                    })

        # 4. MINOR / RECOMMENDED: Rewrite weak experience & project bullets
        for e_idx, exp in enumerate(parsed_resume.get("experience") or []):
            for b_idx, bullet in enumerate(exp.get("bullets") or []):
                rw = _rewrite_weak_bullet_rule(str(bullet), proven_skills)
                if rw and "minor" in allowed_levels:
                    new_b, why = rw
                    raw_suggestions.append({
                        "section": "experience",
                        "target_key": f"exp:{e_idx}:{b_idx}",
                        "level": "minor",
                        "title": f"Strengthen bullet — {exp.get('company') or exp.get('role') or 'Experience'}",
                        "original_content": str(bullet),
                        "suggested_content": new_b,
                        "reason": why,
                        "expected_benefit": "Uses clearer, active phrasing to describe work you actually did.",
                        "generation_source": "rule_based",
                    })

        for p_idx, proj in enumerate(parsed_resume.get("projects") or []):
            for b_idx, bullet in enumerate(proj.get("bullets") or []):
                rw = _rewrite_weak_bullet_rule(str(bullet), proven_skills)
                if rw and "minor" in allowed_levels:
                    new_b, why = rw
                    raw_suggestions.append({
                        "section": "projects",
                        "target_key": f"proj:{p_idx}:{b_idx}",
                        "level": "minor",
                        "title": f"Strengthen bullet — {proj.get('title', 'Project')}",
                        "original_content": str(bullet),
                        "suggested_content": new_b,
                        "reason": why,
                        "expected_benefit": "Highlights ownership and technical execution without exaggerating.",
                        "generation_source": "rule_based",
                    })

        # 5. RECOMMENDED: Section ordering recommendation (freshers: Projects above Education if strong!)
        if "recommended" in allowed_levels:
            current_order = parsed_resume.get("section_order") or ["summary", "skills", "experience", "projects", "education", "certifications"]
            has_exp = bool(parsed_resume.get("experience"))
            recommended_order = (
                ["summary", "skills", "experience", "projects", "education", "certifications"]
                if has_exp
                else ["summary", "skills", "projects", "education", "certifications", "experience"]
            )
            if recommended_order != current_order:
                raw_suggestions.append({
                    "section": "ordering",
                    "target_key": "section_order",
                    "level": "recommended",
                    "title": "Reorder sections to lead with your strongest proof",
                    "original_content": " → ".join(current_order),
                    "suggested_content": " → ".join(recommended_order),
                    "reason": "Places your highest-evidence sections (projects or experience) near the top where reviewers focus first.",
                    "expected_benefit": "Better first-glance relevance for recruiters.",
                    "generation_source": "rule_based",
                })

        # 6. ADVANCED: Achievement verification prompts (explicitly triggers Evidence Guard!)
        if "advanced" in allowed_levels:
            candidate_proj = (parsed_resume.get("projects") or [None])[0]
            if candidate_proj and candidate_proj.get("bullets"):
                sample_b = str(candidate_proj["bullets"][0])
                has_digit = bool(re.search(r"\d", sample_b))
                if not has_digit:
                    raw_suggestions.append({
                        "section": "projects",
                        "target_key": f"proj_metric:0:0",
                        "level": "advanced",
                        "title": f"Add verified scope to '{candidate_proj.get('title', 'Project')}' (verification required)",
                        "original_content": sample_b,
                        "suggested_content": f"{sample_b.rstrip('.')} — covering [add your real count, e.g., API endpoints, test cases, or dataset size].",
                        "reason": "Adding factual scope (only numbers you actually measured) helps interviewers gauge project depth.",
                        "expected_benefit": "Makes your bullet concrete and interview-ready once you replace the placeholder with a real figure.",
                        "generation_source": "rule_based",
                    })

            if claimed_skills:
                top_claimed = claimed_skills[0]
                raw_suggestions.append({
                    "section": "projects",
                    "target_key": f"prove_claimed:{top_claimed}",
                    "level": "advanced",
                    "title": f"Prove claimed skill '{top_claimed}' with real evidence",
                    "original_content": f"'{top_claimed}' currently appears only in your skills list.",
                    "suggested_content": f"Used {top_claimed} in [specify project/lab/internship] to [describe what you actually built or tested].",
                    "reason": f"Right now, {top_claimed} is marked CLAIMED (not PROVEN) against the job description.",
                    "expected_benefit": "Converts a claimed keyword into defensible proof backed by real work.",
                    "generation_source": "rule_based",
                })

            # Remove repeated bullet advice
            repeats = (parsed_resume.get("quality_diagnostics") or {}).get("repeated_content") or []
            if repeats:
                rep_msg = repeats[0].get("text", "")
                raw_suggestions.append({
                    "section": "repetition",
                    "target_key": "dedupe",
                    "level": "advanced",
                    "title": "Reduce repeated phrasing",
                    "original_content": rep_msg,
                    "suggested_content": "Vary action verbs across bullets (e.g., Built, Designed, Integrated, Validated, Documented).",
                    "reason": "Repeated starters or duplicated lines waste valuable single-page resume space.",
                    "expected_benefit": "Cleaner readability and broader signal per bullet.",
                    "generation_source": "rule_based",
                })

    # ALWAYS run Evidence Guard on every suggestion!
    verified_suggestions: List[Dict[str, Any]] = []
    for sug in raw_suggestions:
        guard = check_evidence(
            suggested_text=sug["suggested_content"],
            source_evidence_text=source_evidence_text,
            original_text=sug["original_content"],
        )
        sug["evidence_status"] = guard["evidence_status"]
        sug["flagged_items"] = guard["flagged_items"]
        sug["prompt_version"] = prompt_version
        sug["batch_id"] = batch_id
        verified_suggestions.append(sug)

    return batch_id, verified_suggestions, gen_source, notice


def apply_accepted_suggestions(
    base_structured: Dict[str, Any],
    accepted_suggestions: List[Any],
) -> Dict[str, Any]:
    """Deterministically apply user-approved suggestions to a deep copy of structured resume data."""
    import copy

    out = copy.deepcopy(base_structured)

    for sug in accepted_suggestions:
        content = (sug.edited_content if sug.edited_content is not None else sug.suggested_content).strip()
        if not content:
            continue
        sec = sug.section
        key = sug.target_key or ""

        if sec == "summary":
            out["summary"] = content
        elif sec == "skills" and key == "skills_order":
            out["skills"] = [s.strip() for s in content.split(",") if s.strip()]
        elif sec == "ordering" and key == "section_order":
            parts = [p.strip().lower() for p in re.split(r"\s*[→\->,]+\s*", content) if p.strip()]
            valid = {"summary", "skills", "experience", "projects", "education", "certifications"}
            ordered = [p for p in parts if p in valid]
            if ordered:
                out["section_order"] = ordered
        elif sec == "experience" and key.startswith("exp:"):
            try:
                _, ei, bi = key.split(":")
                ei, bi = int(ei), int(bi)
                if 0 <= ei < len(out.get("experience", [])) and 0 <= bi < len(out["experience"][ei].get("bullets", [])):
                    out["experience"][ei]["bullets"][bi] = content
            except Exception:
                pass
        elif sec == "projects" and (key.startswith("proj:") or key.startswith("proj_metric:")):
            try:
                _, pi, bi = key.split(":")
                pi, bi = int(pi), int(bi)
                if 0 <= pi < len(out.get("projects", [])) and 0 <= bi < len(out["projects"][pi].get("bullets", [])):
                    out["projects"][pi]["bullets"][bi] = content
            except Exception:
                pass
        elif sec == "repetition" and key.startswith("typo:"):
            bad = key.split(":", 1)[1]
            pat = re.compile(rf"\b{re.escape(bad)}\b", re.IGNORECASE)
            out["summary"] = pat.sub(content, out.get("summary", ""))
            for exp in out.get("experience", []):
                exp["bullets"] = [pat.sub(content, b) for b in exp.get("bullets", [])]
            for proj in out.get("projects", []):
                proj["bullets"] = [pat.sub(content, b) for b in proj.get("bullets", [])]
        elif sec == "projects" and key.startswith("prove_claimed:"):
            # Append confirmed evidence bullet to the first project (never fabricate silently!)
            if out.get("projects"):
                out["projects"][0].setdefault("bullets", []).append(content)

    return out

