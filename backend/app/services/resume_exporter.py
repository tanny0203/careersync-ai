"""Clean, single-column, ATS-friendly PDF (ReportLab) and DOCX (python-docx) Resume Exporter."""
from __future__ import annotations

import io
from typing import Any, Dict, List


def export_resume_docx(structured: Dict[str, Any], title: str = "Resume") -> bytes:
    """Generate a clean, crisp, single-column DOCX resume."""
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.shared import Inches, Pt, RGBColor

    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.55)
        section.bottom_margin = Inches(0.55)
        section.left_margin = Inches(0.6)
        section.right_margin = Inches(0.6)

    normal_style = doc.styles["Normal"]
    normal_style.font.name = "Calibri"
    normal_style.font.size = Pt(10)
    normal_style.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)

    contact = structured.get("contact") or {}
    name = contact.get("name") or title
    p_name = doc.add_paragraph()
    p_name.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_name.paragraph_format.space_after = Pt(2)
    run_name = p_name.add_run(str(name))
    run_name.bold = True
    run_name.font.size = Pt(18)
    run_name.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)

    contact_items = [str(contact.get(k, "")).strip() for k in ("email", "phone", "location", "linkedin", "github", "portfolio") if str(contact.get(k, "")).strip()]
    if contact_items:
        p_c = doc.add_paragraph()
        p_c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_c.paragraph_format.space_after = Pt(8)
        r_c = p_c.add_run("  |  ".join(contact_items))
        r_c.font.size = Pt(9)
        r_c.font.color.rgb = RGBColor(0x47, 0x55, 0x69)

    def add_heading(label: str):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(label.upper())
        r.bold = True
        r.font.size = Pt(10.5)
        r.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)
        # bottom border via XML
        from docx.oxml import OxmlElement
        from docx.oxml.ns import qn
        pPr = p._p.get_or_add_pPr()
        pBdr = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "2")
        bottom.set(qn("w:color"), "CBD5E1")
        pBdr.append(bottom)
        pPr.append(pBdr)

    order: List[str] = structured.get("section_order") or ["summary", "skills", "experience", "projects", "education", "certifications"]
    for sec in order:
        if sec == "summary" and structured.get("summary"):
            add_heading("Professional Summary")
            p = doc.add_paragraph(str(structured["summary"]))
            p.paragraph_format.space_after = Pt(3)

        elif sec == "skills" and structured.get("skills"):
            add_heading("Skills")
            p = doc.add_paragraph(", ".join(str(s) for s in structured["skills"]))
            p.paragraph_format.space_after = Pt(3)

        elif sec == "experience" and structured.get("experience"):
            add_heading("Experience")
            for exp in structured["experience"]:
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(3)
                p.paragraph_format.space_after = Pt(1)
                head = " — ".join([x for x in [exp.get("role", ""), exp.get("company", "")] if x])
                r1 = p.add_run(head)
                r1.bold = True
                if exp.get("date_range"):
                    r2 = p.add_run(f"   ({exp['date_range']})")
                    r2.font.size = Pt(9)
                    r2.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
                for b in exp.get("bullets") or []:
                    pb = doc.add_paragraph(str(b), style="List Bullet")
                    pb.paragraph_format.space_after = Pt(1.5)

        elif sec == "projects" and structured.get("projects"):
            add_heading("Projects")
            for proj in structured["projects"]:
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(3)
                p.paragraph_format.space_after = Pt(1)
                r1 = p.add_run(str(proj.get("title", "Project")))
                r1.bold = True
                tech = ", ".join(proj.get("tech_stack") or [])
                if tech:
                    r2 = p.add_run(f"  |  {tech}")
                    r2.italic = True
                    r2.font.size = Pt(9)
                    r2.font.color.rgb = RGBColor(0x47, 0x55, 0x69)
                if proj.get("description"):
                    pd = doc.add_paragraph(str(proj["description"]))
                    pd.paragraph_format.space_after = Pt(1.5)
                for b in proj.get("bullets") or []:
                    pb = doc.add_paragraph(str(b), style="List Bullet")
                    pb.paragraph_format.space_after = Pt(1.5)

        elif sec == "education" and structured.get("education"):
            add_heading("Education")
            for edu in structured["education"]:
                p = doc.add_paragraph()
                p.paragraph_format.space_after = Pt(2)
                r1 = p.add_run(str(edu.get("degree", "")))
                r1.bold = True
                rest = [str(x).strip() for x in [edu.get("institution", ""), edu.get("year", ""), f"Grade: {edu['grade']}" if edu.get("grade") else ""] if str(x).strip()]
                if rest:
                    p.add_run(" — " + " | ".join(rest))
                if edu.get("highlights"):
                    ph = doc.add_paragraph(str(edu["highlights"]))
                    ph.paragraph_format.space_after = Pt(1)

        elif sec == "certifications" and structured.get("certifications"):
            add_heading("Certifications")
            for cert in structured["certifications"]:
                txt = cert if isinstance(cert, str) else " — ".join([x for x in [cert.get("name", ""), cert.get("issuer", ""), cert.get("issue_date", "")] if x])
                if txt.strip():
                    pb = doc.add_paragraph(txt, style="List Bullet")
                    pb.paragraph_format.space_after = Pt(1)

    if structured.get("achievements"):
        add_heading("Achievements")
        for ach in structured["achievements"]:
            pb = doc.add_paragraph(str(ach), style="List Bullet")
            pb.paragraph_format.space_after = Pt(1)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def export_resume_pdf(structured: Dict[str, Any], title: str = "Resume") -> bytes:
    """Generate a clean, printable, ATS-friendly PDF resume using ReportLab."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer

    def esc(val: Any) -> str:
        return (
            str(val or "")
            .replace("&", "&amp;")
            .replace("<", "&lt;")
            .replace(">", "&gt;")
        )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        topMargin=0.5 * inch,
        bottomMargin=0.5 * inch,
        leftMargin=0.6 * inch,
        rightMargin=0.6 * inch,
        title=title,
    )
    styles = getSampleStyleSheet()
    s_name = ParagraphStyle("CSName", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=18, leading=22, textColor=colors.HexColor("#0F172A"), spaceAfter=2, alignment=1)
    s_contact = ParagraphStyle("CSContact", parent=styles["Normal"], fontName="Helvetica", fontSize=9, leading=12, textColor=colors.HexColor("#475569"), spaceAfter=8, alignment=1)
    s_h = ParagraphStyle("CSHead", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=10.5, leading=13, textColor=colors.HexColor("#1D4ED8"), spaceBefore=9, spaceAfter=2)
    s_sub = ParagraphStyle("CSSub", parent=styles["Normal"], fontName="Helvetica-Bold", fontSize=10, leading=13, textColor=colors.HexColor("#0F172A"), spaceBefore=4, spaceAfter=1)
    s_body = ParagraphStyle("CSBody", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5, leading=13, textColor=colors.HexColor("#1E293B"), spaceAfter=2)
    s_bullet = ParagraphStyle("CSBullet", parent=styles["Normal"], fontName="Helvetica", fontSize=9.5, leading=12.5, leftIndent=12, firstLineIndent=-8, textColor=colors.HexColor("#1E293B"), spaceAfter=1.5)

    story = []
    contact = structured.get("contact") or {}
    story.append(Paragraph(esc(contact.get("name") or title), s_name))
    contact_items = [str(contact.get(k, "")).strip() for k in ("email", "phone", "location", "linkedin", "github", "portfolio") if str(contact.get(k, "")).strip()]
    if contact_items:
        story.append(Paragraph(esc("  |  ".join(contact_items)), s_contact))

    def section_header(label: str):
        story.append(Paragraph(esc(label.upper()), s_h))
        story.append(HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#CBD5E1"), spaceAfter=4))

    order: List[str] = structured.get("section_order") or ["summary", "skills", "experience", "projects", "education", "certifications"]
    for sec in order:
        if sec == "summary" and structured.get("summary"):
            section_header("Professional Summary")
            story.append(Paragraph(esc(structured["summary"]), s_body))

        elif sec == "skills" and structured.get("skills"):
            section_header("Skills")
            story.append(Paragraph(esc(", ".join(str(s) for s in structured["skills"])), s_body))

        elif sec == "experience" and structured.get("experience"):
            section_header("Experience")
            for exp in structured["experience"]:
                head = " — ".join([x for x in [exp.get("role", ""), exp.get("company", "")] if x])
                dt = f"  <font color='#64748B' size='8.5'>({esc(exp['date_range'])})</font>" if exp.get("date_range") else ""
                story.append(Paragraph(f"{esc(head)}{dt}", s_sub))
                for b in exp.get("bullets") or []:
                    story.append(Paragraph(f"•  {esc(b)}", s_bullet))

        elif sec == "projects" and structured.get("projects"):
            section_header("Projects")
            for proj in structured["projects"]:
                tech = ", ".join(proj.get("tech_stack") or [])
                tech_html = f"  <font color='#475569' size='8.5'><i>| {esc(tech)}</i></font>" if tech else ""
                story.append(Paragraph(f"{esc(proj.get('title', 'Project'))}{tech_html}", s_sub))
                if proj.get("description"):
                    story.append(Paragraph(esc(proj["description"]), s_body))
                for b in proj.get("bullets") or []:
                    story.append(Paragraph(f"•  {esc(b)}", s_bullet))

        elif sec == "education" and structured.get("education"):
            section_header("Education")
            for edu in structured["education"]:
                bits = [str(x).strip() for x in [edu.get("degree", ""), edu.get("institution", ""), edu.get("year", ""), f"Grade: {edu['grade']}" if edu.get("grade") else ""] if str(x).strip()]
                story.append(Paragraph(esc(" | ".join(bits)), s_body))
                if edu.get("highlights"):
                    story.append(Paragraph(esc(edu["highlights"]), s_bullet))

        elif sec == "certifications" and structured.get("certifications"):
            section_header("Certifications")
            for cert in structured["certifications"]:
                txt = cert if isinstance(cert, str) else " — ".join([x for x in [cert.get("name", ""), cert.get("issuer", ""), cert.get("issue_date", "")] if x])
                if txt.strip():
                    story.append(Paragraph(f"•  {esc(txt)}", s_bullet))

    if structured.get("achievements"):
        section_header("Achievements")
        for ach in structured["achievements"]:
            story.append(Paragraph(f"•  {esc(ach)}", s_bullet))

    story.append(Spacer(1, 6))
    doc.build(story)
    return buf.getvalue()

