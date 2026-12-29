"""Resume extraction & structured parsing service (PDF via PyMuPDF/pypdf, DOCX via python-docx)."""
from __future__ import annotations

import io
import re
from collections import Counter
from typing import Any, Dict, List, Tuple

from .skills_catalog import extract_skills_from_text

SECTION_PATTERNS: Dict[str, List[str]] = {
    "summary": ["summary", "professional summary", "objective", "career objective", "profile", "about me"],
    "education": ["education", "academic background", "academics", "qualifications"],
    "skills": ["skills", "technical skills", "core competencies", "technologies", "tech stack", "tools & technologies", "key skills"],
    "experience": ["experience", "work experience", "employment", "internships", "internship", "professional experience", "work history"],
    "projects": ["projects", "academic projects", "personal projects", "key projects", "selected projects"],
    "certifications": ["certifications", "certificates", "licenses", "courses", "training & certifications"],
    "achievements": ["achievements", "awards", "honors", "accomplishments", "extracurricular"],
}

COMMON_TYPOS: Dict[str, str] = {
    "recieve": "receive",
    "seperate": "separate",
    "occured": "occurred",
    "adress": "address",
    "expereince": "experience",
    "experiance": "experience",
    "developement": "development",
    "managment": "management",
    "comunication": "communication",
    "proficent": "proficient",
    "databse": "database",
    "javscript": "JavaScript",
    "phyton": "Python",
    "pyhton": "Python",
    "teh": "the",
    "acheived": "achieved",
    "responsibilites": "responsibilities",
    "collabrated": "collaborated",
    "implementated": "implemented",
    "performace": "performance",
    "optimised": "optimized",
    "analized": "analyzed",
    "sukcess": "success",
    "buisness": "business",
    "softare": "software",
    "enginner": "engineer",
    "algorithims": "algorithms",
    "langauges": "languages",
    "framwork": "framework",
    "succesfully": "successfully",
    "independant": "independent",
}

WEAK_PHRASES = [
    ("worked on", "Replace 'worked on' with a concrete action verb describing what you built, designed, or fixed."),
    ("responsible for", "Replace 'responsible for' with what you actually delivered or owned."),
    ("helped with", "Clarify your exact contribution instead of 'helped with'."),
    ("assisted in", "Specify which task or component you personally handled."),
    ("familiar with", "Specify where you used this skill (e.g., in a project or internship) or move it under learning."),
    ("hardworking", "Replace generic traits with verifiable project or team evidence."),
    ("team player", "Show teamwork through a concrete collaboration example instead of a label."),
    ("various tasks", "Name the actual tasks or features you delivered."),
    ("etc.", "Avoid 'etc.' — list the specific technologies or items you actually used."),
]


def extract_text_from_pdf(file_bytes: bytes) -> Tuple[str, List[str]]:
    """Extract text from PDF using PyMuPDF (if installed) or pypdf fallback."""
    warnings: List[str] = []
    if not file_bytes or len(file_bytes) < 100:
        return "", ["PDF file appears empty or corrupted."]

    # Try PyMuPDF first if available
    try:
        import fitz  # type: ignore

        doc = fitz.open(stream=file_bytes, filetype="pdf")
        if doc.is_encrypted:
            return "", ["This PDF is password-protected. Please upload an unlocked PDF."]
        pages = [page.get_text("text") for page in doc]
        text = "\n".join(pages).strip()
        if len(doc) > 2:
            warnings.append(f"Resume has {len(doc)} pages. For freshers and students, 1 page (max 2) is usually easier to scan.")
        doc.close()
        if text:
            return text, warnings
    except ImportError:
        pass
    except Exception as exc:
        warnings.append(f"PyMuPDF could not read this PDF ({type(exc).__name__}); trying fallback reader.")

    # Fallback: pypdf
    try:
        from pypdf import PdfReader

        reader = PdfReader(io.BytesIO(file_bytes))
        if reader.is_encrypted:
            return "", ["This PDF is password-protected. Please upload an unlocked PDF."]
        pages = []
        for page in reader.pages:
            pages.append(page.extract_text() or "")
        text = "\n".join(pages).strip()
        if len(reader.pages) > 2:
            warnings.append(f"Resume has {len(reader.pages)} pages. Consider trimming to 1–2 concise pages.")
        if not text:
            return "", [
                "No selectable text could be extracted from this PDF. It may be a scanned image. "
                "Please export a text-based PDF from Word/Google Docs/LaTeX or upload a DOCX file."
            ]
        return text, warnings
    except Exception as exc:
        return "", [f"Failed to parse PDF file ({type(exc).__name__}). The file may be corrupted or unsupported."]


def extract_text_from_docx(file_bytes: bytes) -> Tuple[str, List[str]]:
    """Extract text (including tables) from DOCX using python-docx."""
    warnings: List[str] = []
    if not file_bytes or len(file_bytes) < 100:
        return "", ["DOCX file appears empty or corrupted."]
    try:
        from docx import Document

        doc = Document(io.BytesIO(file_bytes))
        lines: List[str] = []
        for para in doc.paragraphs:
            t = para.text.strip()
            if t:
                lines.append(t)
        if doc.tables:
            warnings.append("Tables detected in DOCX. Simple single-column layouts are parsed most reliably by applicant tracking systems.")
            for table in doc.tables:
                for row in table.rows:
                    cells = [c.text.strip() for c in row.cells if c.text.strip()]
                    if cells:
                        lines.append(" | ".join(dict.fromkeys(cells)))
        text = "\n".join(lines).strip()
        if not text:
            return "", ["No readable text found inside the DOCX file."]
        return text, warnings
    except Exception as exc:
        return "", [f"Failed to parse DOCX file ({type(exc).__name__}). Please verify it is a valid .docx document."]


def extract_resume_text(filename: str, file_bytes: bytes) -> Tuple[str, str, str, List[str]]:
    """Returns (raw_text, file_type, extraction_status, warnings)."""
    ext = (filename or "").lower().rsplit(".", 1)[-1] if "." in (filename or "") else ""
    if ext == "pdf":
        text, warnings = extract_text_from_pdf(file_bytes)
        file_type = "pdf"
    elif ext == "docx":
        text, warnings = extract_text_from_docx(file_bytes)
        file_type = "docx"
    elif ext == "txt":
        try:
            text = file_bytes.decode("utf-8", errors="replace").strip()
            warnings = []
            file_type = "text"
        except Exception:
            return "", "text", "failed", ["Could not decode text file."]
    else:
        return "", ext or "unknown", "failed", ["Unsupported file format. Please upload a PDF or DOCX resume."]

    if not text or len(text.strip()) < 25:
        return text or "", file_type, "failed", warnings or ["Extracted text is too short to analyze."]

    status = "partial" if len(text.strip()) < 150 else "success"
    if status == "partial":
        warnings.append("Very little text was extracted. Please verify your resume content in the editable view below.")
    return text, file_type, status, warnings


def _detect_section_header(line: str) -> str | None:
    cleaned = re.sub(r"[^a-zA-Z&\s]", "", line).strip().lower()
    if not cleaned or len(cleaned) > 40 or len(cleaned.split()) > 4:
        return None
    for sec, aliases in SECTION_PATTERNS.items():
        if cleaned in aliases:
            return sec
    return None


def _split_into_sections(raw_text: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {"header": []}
    current = "header"
    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue
        detected = _detect_section_header(line)
        if detected:
            current = detected
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    return sections


def _extract_contact(header_lines: List[str], full_text: str) -> Dict[str, str]:
    email_m = re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", full_text)
    phone_m = re.search(r"(?:\+?\d{1,3}[\s\-]?)?(?:\(?\d{3,5}\)?[\s\-]?)?\d{3,5}[\s\-]?\d{4,5}", full_text)
    linkedin_m = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[a-zA-Z0-9\-_%]+", full_text, re.I)
    github_m = re.search(r"(?:https?://)?(?:www\.)?github\.com/[a-zA-Z0-9\-_]+", full_text, re.I)
    portfolio_m = re.search(r"https?://(?!(?:www\.)?(?:linkedin|github)\.com)[^\s|,;]+", full_text, re.I)

    name = ""
    for line in header_lines[:4]:
        if "@" in line or "http" in line.lower() or re.search(r"\d{5,}", line):
            continue
        words = line.split()
        if 1 <= len(words) <= 4 and re.match(r"^[A-Za-z][A-Za-z\s.\-']+$", line):
            name = line.strip()
            break

    location = ""
    for line in header_lines[:5]:
        if line == name or "@" in line or "http" in line.lower():
            continue
        if "," in line and len(line) < 60 and not re.search(r"\d{6,}", line):
            location = line.strip(" |•·")
            break

    return {
        "name": name,
        "email": email_m.group(0) if email_m else "",
        "phone": phone_m.group(0).strip() if phone_m else "",
        "location": location,
        "linkedin": linkedin_m.group(0) if linkedin_m else "",
        "github": github_m.group(0) if github_m else "",
        "portfolio": portfolio_m.group(0) if portfolio_m else "",
    }


def _clean_bullet(line: str) -> str:
    return re.sub(r"^[•●▪◦\-*–—]+\s*", "", line).strip()


def _parse_experience_lines(lines: List[str]) -> List[Dict[str, Any]]:
    if not lines:
        return []
    entries: List[Dict[str, Any]] = []
    current: Dict[str, Any] | None = None
    date_re = re.compile(r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}|\d{4})\s*[-–—to]+\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{4}|Present|Current|\d{4})", re.I)

    for line in lines:
        is_bullet = bool(re.match(r"^[•●▪◦\-*–—]\s+", line))
        has_date = bool(date_re.search(line))
        if (has_date or (not is_bullet and "|" in line) or (not is_bullet and len(line) < 75 and not line.endswith("."))) and (not is_bullet):
            if current:
                entries.append(current)
            date_m = date_re.search(line)
            date_str = date_m.group(0) if date_m else ""
            title_part = date_re.sub("", line).strip(" |-–—,")
            parts = [p.strip() for p in re.split(r"\s+[|\-–—]\s+|,\s+", title_part) if p.strip()]
            role = parts[0] if parts else title_part
            company = parts[1] if len(parts) > 1 else ""
            current = {
                "role": role,
                "company": company,
                "date_range": date_str,
                "bullets": [],
            }
        else:
            cleaned = _clean_bullet(line)
            if not current:
                current = {"role": "Experience", "company": "", "date_range": "", "bullets": []}
            if cleaned:
                current["bullets"].append(cleaned)
    if current:
        entries.append(current)
    return entries


def _parse_project_lines(lines: List[str]) -> List[Dict[str, Any]]:
    if not lines:
        return []
    projects: List[Dict[str, Any]] = []
    current: Dict[str, Any] | None = None
    for line in lines:
        is_bullet = bool(re.match(r"^[•●▪◦\-*–—]\s+", line))
        looks_like_title = (
            not is_bullet
            and len(line) < 95
            and (
                "|" in line
                or "—" in line
                or "–" in line
                or (len(line.split()) <= 10 and not line.endswith("."))
            )
        )
        if looks_like_title:
            if current:
                projects.append(current)
            parts = [p.strip() for p in re.split(r"\s*[|—–]\s*", line) if p.strip()]
            title = parts[0]
            tech = [s["name"] for s in extract_skills_from_text(" ".join(parts[1:]))] if len(parts) > 1 else []
            current = {
                "title": title,
                "tech_stack": tech,
                "description": "",
                "bullets": [],
                "date_range": "",
            }
        else:
            cleaned = _clean_bullet(line)
            if not current:
                current = {"title": "Project", "tech_stack": [], "description": "", "bullets": [], "date_range": ""}
            if cleaned:
                current["bullets"].append(cleaned)
                for sk in extract_skills_from_text(cleaned):
                    if sk["name"] not in current["tech_stack"]:
                        current["tech_stack"].append(sk["name"])
    if current:
        projects.append(current)
    return projects


def _parse_education_lines(lines: List[str]) -> List[Dict[str, Any]]:
    if not lines:
        return []
    entries: List[Dict[str, Any]] = []
    year_re = re.compile(r"\b(19|20)\d{2}\b")
    grade_re = re.compile(r"(?:CGPA|GPA|Percentage|Score)[:\s]*([\d\.]+(?:/\d+)?%?)", re.I)
    for line in lines:
        cleaned = _clean_bullet(line)
        years = [m.group(0) for m in year_re.finditer(cleaned)]
        grade_m = grade_re.search(cleaned)
        if entries and (len(cleaned) < 40 and not re.search(r"(university|college|institute|school|b\.?tech|b\.?e|m\.?tech|b\.?sc|m\.?sc|bca|mca|bachelor|master)", cleaned, re.I)):
            entries[-1]["highlights"] = (entries[-1]["highlights"] + " " + cleaned).strip()
            if grade_m and not entries[-1]["grade"]:
                entries[-1]["grade"] = grade_m.group(1)
            continue
        parts = [p.strip() for p in re.split(r"\s*[|,]\s*", cleaned) if p.strip()]
        entries.append({
            "degree": parts[0] if parts else cleaned,
            "institution": parts[1] if len(parts) > 1 else "",
            "year": " - ".join(years[:2]) if years else "",
            "grade": grade_m.group(1) if grade_m else "",
            "highlights": cleaned if len(parts) > 2 else "",
        })
    return entries


def detect_quality_issues(raw_text: str, sections: Dict[str, List[str]]) -> Dict[str, Any]:
    """Detect missing sections, formatting issues, typos, repeated info, and weak descriptions."""
    missing_sections: List[str] = []
    for req in ["summary", "education", "skills", "experience", "projects", "certifications"]:
        if not sections.get(req):
            missing_sections.append(req)

    # Spelling / typo checks
    spelling_issues: List[Dict[str, str]] = []
    seen_typos: set[str] = set()
    for word_m in re.finditer(r"\b[A-Za-z]{3,}\b", raw_text):
        w = word_m.group(0).lower()
        if w in COMMON_TYPOS and w not in seen_typos:
            seen_typos.add(w)
            spelling_issues.append({
                "found": word_m.group(0),
                "suggestion": COMMON_TYPOS[w],
                "message": f"Possible spelling issue: '{word_m.group(0)}' → '{COMMON_TYPOS[w]}'.",
            })

    # Weak / vague descriptions
    weak_descriptions: List[Dict[str, str]] = []
    for raw_line in raw_text.splitlines():
        line = _clean_bullet(raw_line.strip())
        if len(line) < 12:
            continue
        low = line.lower()
        for phrase, tip in WEAK_PHRASES:
            if phrase in low:
                weak_descriptions.append({
                    "phrase": phrase,
                    "text": line[:180],
                    "suggestion": tip,
                })
                break

    # Repeated phrases / lines / excessive action word repetition
    repeated_content: List[Dict[str, Any]] = []
    norm_lines = [_clean_bullet(l.strip()).lower() for l in raw_text.splitlines() if len(l.strip()) > 22]
    line_counts = Counter(norm_lines)
    for line, count in line_counts.items():
        if count > 1:
            repeated_content.append({"text": line[:140], "count": count, "type": "duplicate_line"})

    # Repeated bullet starters
    starters = Counter()
    for l in raw_text.splitlines():
        s = l.strip()
        if re.match(r"^[•●▪◦\-*–—]\s+", s):
            first = _clean_bullet(s).split(" ")[0].lower().strip(",.:;")
            if len(first) > 3:
                starters[first] += 1
    for word, count in starters.items():
        if count >= 4:
            repeated_content.append({
                "text": f"Bullet starter '{word}' appears {count} times",
                "count": count,
                "type": "repeated_opener",
            })

    # Formatting / readability checks
    formatting_issues: List[str] = []
    word_count = len(raw_text.split())
    if word_count < 150:
        formatting_issues.append("Resume is quite short (under 150 words). Add concise project or internship details.")
    elif word_count > 950:
        formatting_issues.append("Resume exceeds 950 words. Tighten bullets so recruiters can scan key proof in ~30 seconds.")

    long_lines = [l for l in raw_text.splitlines() if len(l.strip()) > 170]
    if len(long_lines) >= 2:
        formatting_issues.append(f"Found {len(long_lines)} very long lines/paragraphs. Break dense text into 1–2 line bullet points.")

    if not re.search(r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}", raw_text):
        formatting_issues.append("No email address detected in the resume header.")

    if not re.search(r"\d{7,}", raw_text):
        formatting_issues.append("No phone number detected in the resume header.")

    if len(re.findall(r"[•●▪◦]", raw_text)) == 0 and len(re.findall(r"(?m)^\s*[\-\*]\s+", raw_text)) == 0:
        formatting_issues.append("Few or no bullet points detected. Bullet points improve scanability for both humans and parsers.")

    return {
        "missing_sections": missing_sections,
        "spelling_grammar_issues": spelling_issues,
        "weak_descriptions": weak_descriptions[:15],
        "repeated_content": repeated_content,
        "formatting_issues": formatting_issues,
        "word_count": word_count,
    }


def parse_resume_structured(raw_text: str) -> Dict[str, Any]:
    """Parse extracted text into structured, editable sections plus quality diagnostics."""
    sections = _split_into_sections(raw_text)
    contact = _extract_contact(sections.get("header", []), raw_text)
    all_skills = extract_skills_from_text(raw_text)
    skill_section_text = "\n".join(sections.get("skills", []))
    skills_in_list = extract_skills_from_text(skill_section_text) if skill_section_text else []
    # Keep distinct canonical list while tracking whether listed vs found in body
    skill_names = sorted({s["name"] for s in (skills_in_list or all_skills)})

    summary_text = " ".join(sections.get("summary", [])).strip()
    education = _parse_education_lines(sections.get("education", []))
    experience = _parse_experience_lines(sections.get("experience", []))
    projects = _parse_project_lines(sections.get("projects", []))
    certifications = [
        {"name": _clean_bullet(l), "issuer": "", "issue_date": ""}
        for l in sections.get("certifications", [])
        if len(_clean_bullet(l)) > 3
    ]
    achievements = [_clean_bullet(l) for l in sections.get("achievements", []) if len(_clean_bullet(l)) > 3]
    quality = detect_quality_issues(raw_text, sections)

    return {
        "contact": contact,
        "summary": summary_text,
        "skills": skill_names,
        "all_detected_skills": [s["name"] for s in all_skills],
        "education": education,
        "experience": experience,
        "projects": projects,
        "certifications": certifications,
        "achievements": achievements,
        "section_order": ["summary", "skills", "experience", "projects", "education", "certifications"],
        "quality_diagnostics": quality,
    }


def structured_to_text(data: Dict[str, Any]) -> str:
    """Render structured resume dictionary back to clean plain text for analysis & matching."""
    lines: List[str] = []
    contact = data.get("contact") or {}
    if contact.get("name"):
        lines.append(str(contact["name"]))
    contact_bits = [contact.get(k, "") for k in ("email", "phone", "location", "linkedin", "github", "portfolio")]
    contact_line = " | ".join([str(b).strip() for b in contact_bits if str(b).strip()])
    if contact_line:
        lines.append(contact_line)

    order = data.get("section_order") or ["summary", "skills", "experience", "projects", "education", "certifications"]
    for sec in order:
        if sec == "summary" and data.get("summary"):
            lines.append("\nSUMMARY")
            lines.append(str(data["summary"]))
        elif sec == "skills" and data.get("skills"):
            lines.append("\nSKILLS")
            lines.append(", ".join([str(s) for s in data["skills"]]))
        elif sec == "experience" and data.get("experience"):
            lines.append("\nEXPERIENCE")
            for exp in data["experience"]:
                head = " | ".join([x for x in [exp.get("role", ""), exp.get("company", ""), exp.get("date_range", "")] if x])
                if head:
                    lines.append(head)
                for b in exp.get("bullets") or []:
                    lines.append(f"- {b}")
        elif sec == "projects" and data.get("projects"):
            lines.append("\nPROJECTS")
            for proj in data["projects"]:
                tech = ", ".join(proj.get("tech_stack") or [])
                head = f"{proj.get('title', 'Project')}" + (f" | {tech}" if tech else "")
                lines.append(head)
                if proj.get("description"):
                    lines.append(str(proj["description"]))
                for b in proj.get("bullets") or []:
                    lines.append(f"- {b}")
        elif sec == "education" and data.get("education"):
            lines.append("\nEDUCATION")
            for edu in data["education"]:
                bits = [edu.get("degree", ""), edu.get("institution", ""), edu.get("year", ""), edu.get("grade", "")]
                line = " | ".join([str(b).strip() for b in bits if str(b).strip()])
                if line:
                    lines.append(line)
                if edu.get("highlights"):
                    lines.append(f"  {edu['highlights']}")
        elif sec == "certifications" and data.get("certifications"):
            lines.append("\nCERTIFICATIONS")
            for cert in data["certifications"]:
                if isinstance(cert, str):
                    lines.append(f"- {cert}")
                else:
                    bits = [cert.get("name", ""), cert.get("issuer", ""), cert.get("issue_date", "")]
                    lines.append("- " + " | ".join([str(b).strip() for b in bits if str(b).strip()]))

    if data.get("achievements"):
        lines.append("\nACHIEVEMENTS")
        for ach in data["achievements"]:
            lines.append(f"- {ach}")

    return "\n".join(lines).strip()

