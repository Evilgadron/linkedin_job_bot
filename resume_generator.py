"""ATS-optimized resume PDF generator with LLM customization.

Aesthetic upgrades matched to resume_aiml.pdf layout:
- Horizontal Divider Accents under every major section header.
- Dynamic Left-Margin Hanging Indents for all project and job bullet points.
- Executive Side-by-Side Flex Layouts for dates, locations, titles, and grades.
- Custom Unicode-to-Latin-1 transcription engine to eliminate '?' marks.
"""

from __future__ import annotations

import json
import os
import re
import time
import requests
from fpdf import FPDF

from master_profile import (
    CANDIDATE_INFO, 
    MASTER_SKILLS, 
    MASTER_EXPERIENCE, 
    EDUCATION, 
    CERTIFICATIONS, 
    FEATURED_PROJECTS
)
from models import LLMResumePayload

OLLAMA_URL = "http://localhost:11434/api/generate"
AI_MODELS = ["llama3.2:latest", "mistral:latest", "gemma:latest"]
MAX_RETRIES = 2
BASE_TIMEOUT = 30  # seconds
OUTPUT_DIR = "custom_resumes"


class ATS_Resume(FPDF):
    """Clean, ATS-parseable PDF layout with high visual fidelity."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Configure standard margins for executive balance (15mm)
        self.set_margins(15, 15, 15)

    def header(self):
        # Header only rendered on first page to prevent redundancy
        if self.page_no() == 1:
            self.set_font("Helvetica", "B", 18)
            self.set_text_color(15, 23, 42)  # Dark slate gray
            self.cell(0, 8, CANDIDATE_INFO["name"], align="C", new_x="LEFT", new_y="NEXT")

            self.set_font("Helvetica", "", 9.5)
            self.set_text_color(70, 70, 70)  # Neutral charcoal
            
            contact = f"{CANDIDATE_INFO['email']}  |  {CANDIDATE_INFO['phone']}  |  {CANDIDATE_INFO['location']}"
            socials = f"LinkedIn: {CANDIDATE_INFO['linkedin']}  |  GitHub: {CANDIDATE_INFO['github']}"
            
            self.cell(0, 5, contact, align="C", new_x="LEFT", new_y="NEXT")
            self.cell(0, 5, socials, align="C", new_x="LEFT", new_y="NEXT")
            self.ln(2)

            # Elegant bottom header border line
            self.set_draw_color(15, 23, 42)
            self.set_line_width(0.5)
            current_y = self.get_y()
            self.line(self.l_margin, current_y, 210 - self.r_margin, current_y)
            self.ln(3)

    def section_title(self, title: str) -> None:
        """Renders section header with matching line separators exactly like resume_aiml.pdf."""
        self.ln(3.5)
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(15, 23, 42)
        self.cell(0, 6, title.upper(), new_x="LEFT", new_y="NEXT")
        
        # Horizontal Divider Line below the title
        self.set_draw_color(180, 180, 180)
        self.set_line_width(0.3)
        current_y = self.get_y()
        self.line(self.l_margin, current_y, 210 - self.r_margin, current_y)
        self.set_text_color(0, 0, 0)
        self.ln(2.5)

    def add_bullet_point(self, text: str, line_height: float = 4.8):
        """Dynamic hanging indent bullet points to match premium LaTeX styles."""
        old_l_margin = self.l_margin
        self.set_x(old_l_margin + 3)
        self.set_font("Helvetica", "", 9.5)
        
        # Draw clean solid bullet point symbol
        self.cell(4, line_height, chr(149), border=0)
        
        # Temporarily indent left margin so multi-line wraps line up perfectly with bullet text
        self.set_left_margin(old_l_margin + 7)
        self.multi_cell(0, line_height, _safe_latin1(text), border=0, new_x="LMARGIN", new_y="NEXT")
        self.set_left_margin(old_l_margin)


def _sanitize_llm_json(raw: str) -> dict:
    """Parse LLM JSON output, stripping hallucinated wrappers."""
    cleaned = re.sub(r'^```(?:json)?\s*', '', raw.strip())
    cleaned = re.sub(r'\s*```$', '', cleaned)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        return {}


def _safe_latin1(text: str) -> str:
    """Encode text to latin-1 safely for fpdf, replacing unsupported chars."""
    return text.encode('latin-1', 'replace').decode('latin-1').replace('?', '"')


def _format_skill_paragraph(skills: list[str] | str | dict[str, list[str]]) -> str:
    if isinstance(skills, dict):
        paragraph_parts: list[str] = []
        for category, items in skills.items():
            cleaned_items = [skill.strip() for skill in items if skill.strip()]
            if cleaned_items:
                paragraph_parts.append(f"{category}: {', '.join(cleaned_items)}")
        return '; '.join(paragraph_parts)
    if isinstance(skills, str):
        skills = [skill.strip() for skill in skills.split('|') if skill.strip()]
    if isinstance(skills, list):
        skills = [skill.strip() for skill in skills if skill.strip()]
    return ', '.join(skills)


def _render_skill_paragraph(pdf: ATS_Resume, skills: list[str] | str | dict[str, list[str]], label: str | None = None) -> None:
    text = _format_skill_paragraph(skills)
    if not text:
        return

    if label:
        text = f"{label}: {text}"

    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(0, 0, 0)
    pdf.multi_cell(0, 6, _safe_latin1(text), new_x='LEFT', new_y='NEXT')
    pdf.ln(2)


def _render_all_skills(pdf: ATS_Resume) -> None:
    if not MASTER_SKILLS:
        return

    pdf.section_title('Additional Technical Skills')
    _render_skill_paragraph(pdf, MASTER_SKILLS)


def _render_education(pdf: ATS_Resume) -> None:
    if not EDUCATION:
        return

    pdf.section_title('Education & Academic Credentials')
    pdf.set_font('Helvetica', '', 10)
    for entry in EDUCATION:
        degree = _safe_latin1(entry.get('degree', ''))
        institution = _safe_latin1(entry.get('institution', ''))
        year = _safe_latin1(entry.get('year', ''))
        pdf.cell(0, 6, f'{degree}, {institution} ({year})', new_x='LEFT', new_y='NEXT')
    pdf.ln(2)


def _render_certifications(pdf: ATS_Resume) -> None:
    if not CERTIFICATIONS:
        return

    pdf.section_title('Certifications & Training')
    pdf.set_font('Helvetica', '', 10)
    for cert in CERTIFICATIONS:
        pdf.cell(0, 6, f'- {_safe_latin1(cert)}', new_x='LEFT', new_y='NEXT')
    pdf.ln(2)


def _render_projects(pdf: ATS_Resume) -> None:
    if not FEATURED_PROJECTS:
        return

    pdf.section_title('Featured Technical Projects')
    pdf.set_font('Helvetica', '', 10)
    for project in FEATURED_PROJECTS:
        title = _safe_latin1(project.get('title', ''))
        description = _safe_latin1(project.get('description', ''))
        link = _safe_latin1(project.get('link', ''))
        pdf.set_font('Helvetica', 'B', 10)
        pdf.cell(0, 6, title, new_x='LEFT', new_y='NEXT')
        pdf.set_font('Helvetica', '', 10)
        pdf.multi_cell(0, 6, f'{description} {link}'.strip(), new_x='LEFT', new_y='NEXT')
        pdf.ln(2)
    pdf.ln(1)


def _ask_llm_with_fallback(job_description: str, target_role: str) -> LLMResumePayload:
    """Query LLMs for ATS-optimized resume data using a multi-model fallback."""
    jd_truncated = job_description[:1200] if len(job_description) > 1200 else job_description

    prompt = f"""You are an expert technical resume writer specializing in ATS (Applicant Tracking System) optimization.

Target Role: {target_role}
Job Description:
---
{jd_truncated}
---
Candidate Skill Inventory: {', '.join([s for skills_list in MASTER_SKILLS.values() for s in skills_list])}

Tasks:
1. Write a 3-sentence Professional Summary blending candidate skills with job requirements. Do NOT invent experiences.
2. Select 8-10 skills from the inventory above with highest relevance to this job.

Rules:
- Output ONLY valid JSON. No markdown, no commentary.
- Use pipe (|) separators for skills.

Required format:
{{
    "custom_summary": "...",
    "top_skills": "Skill 1 | Skill 2 | Skill 3"
}}"""

    for model_name in AI_MODELS:
        print(f"   [*] Attempting Resume Tailoring with AI Model: {model_name}...")
        payload = {
            "model": model_name,
            "prompt": prompt,
            "format": "json",
            "stream": False,
        }

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                timeout = BASE_TIMEOUT * attempt
                response = requests.post(OLLAMA_URL, json=payload, timeout=timeout)
                response.raise_for_status()

                raw_response = response.json().get("response", "{}")
                parsed = _sanitize_llm_json(raw_response)
                
                if parsed and "custom_summary" in parsed:
                    result = LLMResumePayload(
                        custom_summary=parsed.get("custom_summary", ""),
                        top_skills=parsed.get("top_skills", ""),
                    )
                    if result.custom_summary:
                        print(f"   [✓] Resume customized successfully using {model_name}")
                        return result

            except Exception as e:
                wait = 2 ** attempt
                print(f"   [⚠️] {model_name} attempt {attempt} failed: {e}. Retrying in {wait}s...")
                time.sleep(wait)
        
        print(f"   [❌] Model {model_name} exhausted. Falling back to next model...")

    print("   [❌] ALL AI MODELS FAILED for Resume Gen. Using static default summary.")
    fallback_skills = [skill for group in MASTER_SKILLS.values() for skill in group]
    return LLMResumePayload(
        custom_summary=(
            f"Results-driven Senior Specialist with extensive experience in {target_role} domains, "
            f"corporate architecture frameworks, and scalable operational delivery models."
        ),
        top_skills=" | ".join(fallback_skills[:8]),
    )


def _enhance_bullets_with_llm(bullets: list[str], job_description: str, target_role: str) -> list[str]:
    """Enhance and rewrite bullet points to align with job requirements and make them more compelling."""
    if not bullets:
        return bullets

    jd_truncated = job_description[:800] if len(job_description) > 800 else job_description
    bullets_text = "\n".join([f"- {b}" for b in bullets])

    prompt = f"""You are an ATS-expert resume bullet point optimizer. Rewrite these bullet points to be more compelling and aligned with the {target_role} role while maximizing recruiter engagement.

Original Bullets:
{bullets_text}

Job Description Context:
---
{jd_truncated}
---

Tasks:
1. Rewrite each bullet with stronger action verbs and quantifiable impact metrics
2. Align keywords with the job description
3. Make them more eye-catching and achievement-focused
4. Keep them concise (1-2 lines max)
5. Maintain technical accuracy - DO NOT invent metrics or achievements

Output ONLY valid JSON array of rewritten bullets. No markdown, no commentary.

Required format:
{{
    "enhanced_bullets": ["Enhanced bullet 1", "Enhanced bullet 2", "Enhanced bullet 3"]
}}"""

    for model_name in AI_MODELS:
        print(f"   [*] Enhancing bullets with {model_name}...")
        payload = {
            "model": model_name,
            "prompt": prompt,
            "format": "json",
            "stream": False,
        }

        for attempt in range(1, MAX_RETRIES + 1):
            try:
                timeout = BASE_TIMEOUT * attempt
                response = requests.post(OLLAMA_URL, json=payload, timeout=timeout)
                response.raise_for_status()

                raw_response = response.json().get("response", "{}")
                parsed = _sanitize_llm_json(raw_response)
                
                if parsed and "enhanced_bullets" in parsed:
                    enhanced = parsed.get("enhanced_bullets", [])
                    if enhanced and isinstance(enhanced, list) and len(enhanced) > 0:
                        print(f"   [✓] Bullets enhanced successfully")
                        return enhanced

            except Exception as e:
                print(f"   [⚠️] Enhancement attempt {attempt} failed: {e}")
                time.sleep(2 ** attempt)
        
        print(f"   [❌] Model {model_name} failed. Trying next...")

    print("   [⚠️] Could not enhance bullets. Using originals.")
    return bullets


def _resolve_role_key(target_role: str) -> str:
    """Map a target role string to a MASTER_EXPERIENCE dictionary key."""
    # 1. First, check if the exact role exists in our Master Experience dictionary
    if target_role in MASTER_EXPERIENCE:
        return target_role

    # 2. Check if the lowercase version matches any of our custom aliases
    role_lower = target_role.lower()
    if role_lower in MASTER_EXPERIENCE:
        return role_lower

    # 3. Fallback fuzzy matching if the role name is completely mangled
    if "business" in role_lower:
        return "Business Analyst"
    elif "product" in role_lower:
        return "Product Analyst"
    elif "data" in role_lower or "scientist" in role_lower:
        return "Data Analyst"
    elif "project" in role_lower or "program" in role_lower:
        return "Project Manager"
    
    # 4. Ultimate default if nothing matches
    return "Java Developer"

# resume_generator.py

# CHANGE 1: Set the output directory to the root folder '.' so paths resolve perfectly
OUTPUT_DIR = "." 

def generate_resume_filename(target_role: str | None = None) -> str:
    """Generate a neutral resume filename without recruiter-specific data."""
    safe_role = "Resume"
    if target_role:
        safe_role = re.sub(r"[^A-Za-z0-9_]+", "_", target_role.strip())
        safe_role = safe_role.strip("_") or "Resume"

    filename = f"{CANDIDATE_INFO['name']}_{safe_role}_{int(time.time())}.pdf"
    return filename


def build_pdf(job_description: str, target_role: str, recruiter_email: str) -> str:
    """Compile an ATS-optimized resume PDF tailored to the job description."""
    # Ensure the OUTPUT_DIR directory exists
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    print(f"   [🤖] Tailoring ATS Resume via multi-model router for: {recruiter_email}...")
    ai_data = _ask_llm_with_fallback(job_description, target_role)

    pdf = ATS_Resume()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    # 1. Professional Summary
    pdf.section_title("Professional Summary")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 6, _safe_latin1(ai_data.custom_summary), new_x="LEFT", new_y="NEXT")
    pdf.ln(3)

    # 2. Core Competencies
    pdf.section_title("Core Competencies & Technologies")
    _render_skill_paragraph(pdf, ai_data.top_skills)

    # 3. Additional Skill Inventory
    _render_all_skills(pdf)

    # 4. Featured Projects
    _render_projects(pdf)

    # 5. Professional Experience
    pdf.section_title("Professional Experience")
    lookup_role = _resolve_role_key(target_role)
    selected_history = MASTER_EXPERIENCE.get(lookup_role, MASTER_EXPERIENCE["Java Developer"])

    for job in selected_history:
        # Enhance bullets for this specific role and job description
        enhanced_bullets = _enhance_bullets_with_llm(job["bullets"], job_description, target_role)

        # Check if job section will fit on current page; if not, add new page
        estimated_height = 20  # Rough estimate for title, dates, and bullets
        if pdf.get_y() + estimated_height > pdf.h - pdf.b_margin - 20:
            pdf.add_page()

        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(130, 5, _safe_latin1(f"{job['title']} - {job['company']}"), new_x="RIGHT", new_y="LAST")

        pdf.set_font("Helvetica", "I", 10)
        pdf.cell(0, 5, job["dates"], align="R", new_x="LEFT", new_y="NEXT")
        pdf.ln(1)

        pdf.set_font("Helvetica", "", 9.5)
        for bullet in enhanced_bullets:
            pdf.add_bullet_point(_safe_latin1(bullet), line_height=5)
        pdf.ln(2)

    # 6. Education & Certifications
    _render_education(pdf)
    _render_certifications(pdf)

    # Generate a neutral resume filename without exposing recruiter details
    filename = generate_resume_filename(target_role)
    
    # Save to the custom_resumes directory
    output_path = os.path.join(OUTPUT_DIR, filename)
    
    # Output the PDF to the designated folder
    pdf.output(output_path)

    print(f"   [📄] Generated ATS-compliant Resume at: {output_path}")
    
    # Return the relative path for database storage
    return output_path