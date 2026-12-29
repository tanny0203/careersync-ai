"""Evidence Guard — CareerSync AI's signature truthfulness check.

Blocks any suggested rewrite from introducing numbers, percentages, monetary values,
dates/years, or technical skills that are NOT grounded in the candidate's verified
source resume/profile text until the user explicitly confirms them.
"""
from __future__ import annotations

import re
from typing import Any, Dict, List

from .skills_catalog import extract_skills_from_text

NUMBER_PATTERNS = [
    r"\b\d+(?:\.\d+)?\s*%",                         # percentages: 40%, 99.5%
    r"(?:\$|₹|€|£|INR|USD|Rs\.?)\s*\d[\d,\.]*[kKmMbB]?",  # monetary amounts
    r"\b\d[\d,]*\s*(?:\+|x|X)\b",                    # 500+, 3x
    r"\b\d[\d,\.]*\s*(?:users|customers|clients|requests|ms|seconds|minutes|hours|days|weeks|months|years|projects|apis|endpoints|records|rows|students|members|downloads|stars|commits)\b",
    r"\b\d+\.\d+\b",                                 # decimals (e.g., 9.2 GPA, 1.5s)
    r"\b\d{2,}\b",                                   # multi-digit numbers (excluding common years already in source)
]

# Placeholder hints that explicitly ask the user to fill in a verified fact
PLACEHOLDER_RE = re.compile(r"\[[^\]]*(?:e\.g\.|insert|add|your|metric|number|count|specify|verify)[^\]]*\]", re.IGNORECASE)

# Phrases that could indicate unverified strong claims
SUSPECT_CLAIM_TERMS = [
    "award-winning",
    "patented",
    "published author",
    "fortune 500",
    "industry-leading",
    "top 1%",
    "saved millions",
    "generated revenue",
]


def _extract_numeric_tokens(text: str) -> set[str]:
    tokens: set[str] = set()
    for pat in NUMBER_PATTERNS:
        for m in re.finditer(pat, text or "", flags=re.IGNORECASE):
            val = re.sub(r"\s+", " ", m.group(0).strip().lower())
            tokens.add(val)
    # Also collect raw digit sequences for forgiving comparison (e.g., "40%" vs "40")
    for m in re.finditer(r"\b\d+(?:\.\d+)?\b", text or ""):
        tokens.add(m.group(0))
    return tokens


def check_evidence(
    suggested_text: str,
    source_evidence_text: str,
    original_text: str = "",
) -> Dict[str, Any]:
    """
    Compare a suggested rewrite against all verified candidate text.
    Returns:
      {
        "evidence_status": "clean" | "needs_confirmation",
        "flagged_items": [{"type": "number"|"skill"|"claim"|"placeholder", "value": str, "message": str}],
        "is_safe_to_auto_accept": bool
      }
    """
    flagged: List[Dict[str, str]] = []
    combined_source = f"{source_evidence_text}\n{original_text}"
    source_low = combined_source.lower()

    # 1. Check placeholders asking user to verify a real metric/detail
    for m in PLACEHOLDER_RE.finditer(suggested_text or ""):
        val = m.group(0)
        flagged.append({
            "type": "placeholder",
            "value": val,
            "message": "Fill in your real, verified detail before accepting (do not leave placeholders or guess).",
        })

    # 2. Check for new numbers / metrics / quantities
    source_nums = _extract_numeric_tokens(combined_source)
    seen_num_vals: set[str] = set()
    for pat in NUMBER_PATTERNS:
        for m in re.finditer(pat, suggested_text or "", flags=re.IGNORECASE):
            raw = m.group(0).strip()
            norm = re.sub(r"\s+", " ", raw.lower())
            # Strip pure digits to check if numeric core existed in source
            core_digits = re.findall(r"\d+(?:\.\d+)?", raw)
            if norm in source_nums or (core_digits and all(d in source_nums for d in core_digits)):
                continue
            if norm in seen_num_vals:
                continue
            seen_num_vals.add(norm)
            flagged.append({
                "type": "number",
                "value": raw,
                "message": f"Number/metric '{raw}' was not found in your uploaded resume or profile. Confirm it is real before accepting.",
            })

    # 3. Check for newly introduced canonical skills not in verified source
    source_skills = {s["name"] for s in extract_skills_from_text(combined_source)}
    suggested_skills = extract_skills_from_text(suggested_text or "")
    for sk in suggested_skills:
        name = sk["name"]
        if name not in source_skills and name.lower() not in source_low:
            flagged.append({
                "type": "skill",
                "value": name,
                "message": f"Skill '{name}' does not appear in your master resume or profile. Only include it if you can defend it in an interview.",
            })

    # 4. Check for unverified superlative / strong factual claims
    sug_low = (suggested_text or "").lower()
    for term in SUSPECT_CLAIM_TERMS:
        if term in sug_low and term not in source_low:
            flagged.append({
                "type": "claim",
                "value": term,
                "message": f"Claim '{term}' is not supported by your source resume. Confirm or remove it.",
            })

    # Deduplicate by (type, value.lower())
    deduped: List[Dict[str, str]] = []
    seen_keys: set[tuple[str, str]] = set()
    for item in flagged:
        key = (item["type"], item["value"].lower())
        if key not in seen_keys:
            seen_keys.add(key)
            deduped.append(item)

    status = "needs_confirmation" if deduped else "clean"
    return {
        "evidence_status": status,
        "flagged_items": deduped,
        "is_safe_to_auto_accept": not bool(deduped),
    }

