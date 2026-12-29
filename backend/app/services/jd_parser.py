"""Job Description Parser — extracts title, company, skills, qualifications, and requirement tiers."""
from __future__ import annotations

import re
from typing import Any, Dict, List

from .skills_catalog import SKILL_CATALOG, extract_skills_from_text

PREFERRED_SECTION_RE = re.compile(
    r"(preferred|nice to have|good to have|bonus|plus|desirable|optional|preferred qualifications)",
    re.I,
)
ESSENTIAL_SECTION_RE = re.compile(
    r"(requirements|required|must have|qualifications|what you.ll need|minimum qualifications|essential|skills required|technical skills)",
    re.I,
)
RESP_SECTION_RE = re.compile(
    r"(responsibilities|what you.ll do|key duties|role overview|about the role|day to day)",
    re.I,
)
ADDITIONAL_SECTION_RE = re.compile(
    r"(benefits|perks|about us|company overview|equal opportunity|compensation|how to apply)",
    re.I,
)


def parse_job_description(
    raw_text: str,
    title_override: str | None = None,
    company_override: str | None = None,
    location_override: str | None = None,
) -> Dict[str, Any]:
    """Deterministically extract structured requirements from any pasted/uploaded JD."""
    lines = [l.strip() for l in (raw_text or "").splitlines() if l.strip()]

    # Title heuristic
    title = (title_override or "").strip()
    if not title:
        for line in lines[:5]:
            m = re.match(r"^(?:job\s*title|role|position)\s*[:\-]\s*(.+)$", line, re.I)
            if m:
                title = m.group(1).strip()
                break
        if not title and lines:
            first = lines[0]
            if 2 <= len(first.split()) <= 10 and len(first) <= 85:
                title = first
            else:
                title = "Target Role"

    # Company heuristic
    company = (company_override or "").strip()
    if not company:
        for line in lines[:8]:
            m = re.match(r"^(?:company|organization|employer)\s*[:\-]\s*(.+)$", line, re.I)
            if m:
                company = m.group(1).strip()
                break
        if not company:
            m = re.search(r"\b(?:at|join)\s+([A-Z][A-Za-z0-9&.\- ]{1,35})(?=[.,\s]|$)", raw_text[:300])
            if m and m.group(1).strip().lower() not in {"our", "the", "a", "an", "us"}:
                company = m.group(1).strip()

    # Location heuristic
    location = (location_override or "").strip()
    if not location:
        loc_m = re.search(r"(?:location|based in)\s*[:\-]\s*([^\n|]{2,60})", raw_text, re.I)
        if loc_m:
            location = loc_m.group(1).strip()
        elif re.search(r"\bremote\b", raw_text, re.I):
            location = "Remote"

    # Segment lines into requirement tiers
    current_bucket = "essential"
    buckets: Dict[str, List[str]] = {
        "essential": [],
        "preferred": [],
        "responsibilities": [],
        "additional": [],
    }
    for line in lines:
        low = line.lower()
        is_header = len(line) < 65 and not line.endswith(".")
        if is_header and PREFERRED_SECTION_RE.search(low):
            current_bucket = "preferred"
            continue
        if is_header and RESP_SECTION_RE.search(low):
            current_bucket = "responsibilities"
            continue
        if is_header and ESSENTIAL_SECTION_RE.search(low):
            current_bucket = "essential"
            continue
        if is_header and ADDITIONAL_SECTION_RE.search(low):
            current_bucket = "additional"
            continue
        buckets[current_bucket].append(re.sub(r"^[•●▪◦\-*–—]+\s*", "", line).strip())

    # Skills categorized into essential / preferred / additional
    all_skills = extract_skills_from_text(raw_text)
    ess_text = "\n".join(buckets["essential"] + buckets["responsibilities"])
    pref_text = "\n".join(buckets["preferred"])
    add_text = "\n".join(buckets["additional"])

    ess_names = {s["name"] for s in extract_skills_from_text(ess_text)}
    pref_names = {s["name"] for s in extract_skills_from_text(pref_text)} - ess_names
    add_names = {s["name"] for s in extract_skills_from_text(add_text)} - ess_names - pref_names

    # If JD didn't use clear headings, assign mentioned skills thoughtfully
    if not ess_names and all_skills:
        ess_names = {s["name"] for s in all_skills}
    else:
        for s in all_skills:
            if s["name"] not in ess_names and s["name"] not in pref_names and s["name"] not in add_names:
                # Check inline markers like "(preferred)" or "plus"
                pos = raw_text.lower().find(s["name"].lower())
                window = raw_text[max(0, pos - 40) : pos + len(s["name"]) + 40].lower() if pos >= 0 else ""
                if any(tok in window for tok in ("nice to have", "plus", "bonus", "preferred", "optional")):
                    pref_names.add(s["name"])
                else:
                    ess_names.add(s["name"])

    def _to_skill_list(names: set[str], tier: str) -> List[Dict[str, str]]:
        return sorted(
            [
                {"name": n, "category": SKILL_CATALOG.get(n, ("technical", []))[0], "tier": tier}
                for n in names
            ],
            key=lambda x: x["name"],
        )

    essential_skills = _to_skill_list(ess_names, "essential")
    preferred_skills = _to_skill_list(pref_names, "preferred")
    additional_skills = _to_skill_list(add_names, "additional")

    required_technical = [s["name"] for s in essential_skills if s["category"] in {"technical", "tool"}]
    preferred_skill_names = [s["name"] for s in preferred_skills]
    tools = [s["name"] for s in all_skills if s["category"] == "tool"]

    # Educational qualifications
    edu_patterns = [
        r"B\.?\s?Tech|B\.?\s?E\.?|Bachelor(?:'s)?(?:\s+of\s+[A-Za-z\s]+)?",
        r"M\.?\s?Tech|M\.?\s?E\.?|Master(?:'s)?(?:\s+of\s+[A-Za-z\s]+)?",
        r"B\.?\s?Sc|M\.?\s?Sc|BCA|MCA|BS|MS|Computer Science|Information Technology|Data Science|Software Engineering|ECE",
    ]
    education_reqs: List[str] = []
    for pat in edu_patterns:
        for m in re.finditer(pat, raw_text, re.I):
            val = m.group(0).strip()
            if val.lower() not in {e.lower() for e in education_reqs}:
                education_reqs.append(val)

    # Experience requirements
    exp_m = re.search(r"(\d+\s*[\+\-–to]*\s*\d*\s*\+?\s*years?(?:\s+of)?(?:\s+experience)?)", raw_text, re.I)
    fresher_ok = bool(re.search(r"(fresher|entry[\s\-]?level|new grad|graduate|0[\s\-–]+(?:1|2)\s*years?|final[\s\-]?year|intern)", raw_text, re.I))
    experience_requirement = exp_m.group(1).strip() if exp_m else ("Entry-level / Fresher friendly" if fresher_ok else "Not explicitly specified")

    # Certifications
    cert_matches = re.findall(r"(AWS Certified[^\n,.;]*|Azure[^\n,.;]*Certified|Google Cloud[^\n,.;]*Certified|PMP|CKA|PL-300|PCAP|Oracle Certified[^\n,.;]*|ISTQB)", raw_text, re.I)
    certifications = list(dict.fromkeys([c.strip() for c in cert_matches]))

    # Responsibilities (clean top 8)
    responsibilities = [r for r in buckets["responsibilities"] if len(r) >= 18][:8]

    # Important domain keywords
    keywords = sorted({s["name"] for s in all_skills})

    return {
        "title": title,
        "company": company,
        "location": location,
        "required_technical_skills": required_technical,
        "preferred_skills": preferred_skill_names,
        "essential_skills": essential_skills,
        "preferred_skill_items": preferred_skills,
        "additional_skill_items": additional_skills,
        "tools": tools,
        "education_requirements": education_reqs[:6],
        "experience_requirement": experience_requirement,
        "fresher_friendly": fresher_ok,
        "responsibilities": responsibilities,
        "certifications": certifications,
        "keywords": keywords,
        "requirements_breakdown": {
            "essential": essential_skills,
            "preferred": preferred_skills,
            "additional": additional_skills,
        },
    }

