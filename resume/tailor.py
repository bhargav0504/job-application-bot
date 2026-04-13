import json
import re
from pathlib import Path
from datetime import datetime
from groq import Groq
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable
from reportlab.lib.enums import TA_CENTER

from config import GROQ_API_KEY, GROQ_MODEL, TAILORED_RESUMES_DIR

_client = Groq(api_key=GROQ_API_KEY)


def _ask(prompt: str, max_tokens: int = 3000) -> str:
    response = _client.chat.completions.create(
        model=GROQ_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content.strip()


def tailor_resume(resume_text: str, job_title: str, job_description: str, company_name: str) -> dict:
    """Use Groq/Llama to tailor the resume for a specific job."""
    prompt = f"""You are an expert resume writer and ATS optimization specialist.

Tailor the following resume for the job below.

RULES:
- Keep all facts truthful — only rephrase, reorder, and emphasize existing experience
- Add relevant keywords from the job description naturally
- Strengthen the summary to match the role
- Do NOT invent experience, skills, or companies

Return ONLY a valid JSON object with this structure (no markdown, no explanation):
{{
  "summary": "Tailored 2-3 sentence summary targeting this specific role",
  "skills_to_highlight": ["top 8-10 skills from resume that match this job"],
  "experience": [
    {{
      "title": "Job title",
      "company": "Company",
      "duration": "Duration",
      "bullets": ["tailored bullet 1", "tailored bullet 2", "tailored bullet 3"]
    }}
  ],
  "tailoring_notes": "Brief note on what was changed and why"
}}

JOB TITLE: {job_title}
COMPANY: {company_name}
JOB DESCRIPTION:
{job_description[:2000]}

ORIGINAL RESUME:
{resume_text}"""

    raw = _ask(prompt)
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]
    return json.loads(raw.strip())


def save_tailored_resume_pdf(
    original_profile: dict,
    tailored_data: dict,
    job_title: str,
    company_name: str,
) -> Path:
    """Generate a tailored PDF resume and save to tailored_resumes/."""
    safe_company = re.sub(r"[^\w\s-]", "", company_name).strip().replace(" ", "_")
    safe_title = re.sub(r"[^\w\s-]", "", job_title).strip().replace(" ", "_")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = TAILORED_RESUMES_DIR / f"{safe_title}_{safe_company}_{timestamp}.pdf"

    doc = SimpleDocTemplate(
        str(output_path), pagesize=letter,
        rightMargin=0.75*inch, leftMargin=0.75*inch,
        topMargin=0.75*inch, bottomMargin=0.75*inch,
    )
    styles = getSampleStyleSheet()
    name_style = ParagraphStyle("Name", parent=styles["Title"], fontSize=20,
        textColor=colors.HexColor("#1a1a2e"), spaceAfter=4, alignment=TA_CENTER)
    section_style = ParagraphStyle("Section", parent=styles["Heading2"], fontSize=12,
        textColor=colors.HexColor("#16213e"), spaceBefore=12, spaceAfter=4)
    body_style = ParagraphStyle("Body", parent=styles["Normal"], fontSize=10, leading=14, spaceAfter=2)
    bullet_style = ParagraphStyle("Bullet", parent=styles["Normal"], fontSize=10,
        leading=14, leftIndent=15, spaceAfter=2)
    sub_style = ParagraphStyle("Sub", parent=styles["Normal"], fontSize=10, leading=13,
        textColor=colors.HexColor("#444444"), spaceAfter=1)
    contact_style = ParagraphStyle("Contact", parent=styles["Normal"], fontSize=9,
        textColor=colors.HexColor("#555555"), alignment=TA_CENTER, spaceAfter=8)

    story = []
    story.append(Paragraph(original_profile.get("name", "Your Name"), name_style))
    contact_parts = [x for x in [
        original_profile.get("email"), original_profile.get("phone"), original_profile.get("location")
    ] if x]
    if contact_parts:
        story.append(Paragraph(" | ".join(contact_parts), contact_style))
    story.append(HRFlowable(width="100%", thickness=1.5, color=colors.HexColor("#1a1a2e")))
    story.append(Spacer(1, 6))

    if tailored_data.get("summary"):
        story.append(Paragraph("PROFESSIONAL SUMMARY", section_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
        story.append(Spacer(1, 4))
        story.append(Paragraph(tailored_data["summary"], body_style))

    if tailored_data.get("skills_to_highlight"):
        story.append(Paragraph("KEY SKILLS", section_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
        story.append(Spacer(1, 4))
        story.append(Paragraph(" • ".join(tailored_data["skills_to_highlight"]), body_style))

    if tailored_data.get("experience"):
        story.append(Paragraph("EXPERIENCE", section_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
        for exp in tailored_data["experience"]:
            story.append(Spacer(1, 6))
            story.append(Paragraph(f"<b>{exp.get('title', '')}</b> — {exp.get('company', '')}", body_style))
            if exp.get("duration"):
                story.append(Paragraph(exp["duration"], sub_style))
            for bullet in exp.get("bullets", []):
                story.append(Paragraph(f"• {bullet}", bullet_style))

    if original_profile.get("education"):
        story.append(Paragraph("EDUCATION", section_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
        for edu in original_profile["education"]:
            story.append(Spacer(1, 4))
            story.append(Paragraph(f"<b>{edu.get('degree', '')} in {edu.get('field', '')}</b>", body_style))
            story.append(Paragraph(f"{edu.get('school', '')}  {edu.get('year', '')}", sub_style))

    if original_profile.get("certifications"):
        story.append(Paragraph("CERTIFICATIONS", section_style))
        story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cccccc")))
        story.append(Spacer(1, 4))
        for cert in original_profile["certifications"]:
            story.append(Paragraph(f"• {cert}", bullet_style))

    doc.build(story)
    return output_path
