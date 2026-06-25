"""ATS-optimized resume PDF generator with LLM customization.

Optimizations:
- Multi-Model AI Router: Automatically fails over to backup models if the primary LLM crashes.
- Cryptographic File Naming: Evades bot detection by removing recruiter emails from the filename.
- Strict JSON Enforcement: Forces the LLM to output clean strings for the ATS FPDF engine.
"""

from __future__ import annotations

import json
import os
import re
import time
import hashlib
from datetime import datetime

import requests
from fpdf import FPDF

from master_profile import CANDIDATE_INFO, MASTER_SKILLS, MASTER_EXPERIENCE
from models import LLMResumePayload

OLLAMA_URL = "http://localhost:11434/api/generate"
# Multi-Model Fallback Queue
AI_MODELS = ["llama3.2:latest", "mistral:latest", "gemma:latest"]
MAX_RETRIES = 2
BASE_TIMEOUT = 30  # seconds
OUTPUT_DIR = "custom_resumes"


class ATS_Resume(FPDF):
    """Clean, ATS-parseable PDF layout."""

    def header(self):
        self.set_font("Helvetica", "B", 18)
        self.cell(0, 10, CANDIDATE_INFO["name"], align="C", new_x="LEFT", new_y="NEXT")

        self.set_font("Helvetica", "", 10)
        contact = f"{CANDIDATE_INFO['email']} | {CANDIDATE_INFO['phone']} | {CANDIDATE_INFO['location']}"
        self.cell(0, 5, contact, align="C", new_x="LEFT", new_y="NEXT")
        self.ln(2)

        self.set_draw_color(100, 100, 100)
        self.line(10, 28, 200, 28)
        self.ln(4)

    def section_title(self, title: str) -> None:
        self.ln(2)
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(30, 41, 59)
        self.cell(0, 8, title.upper(), new_x="LEFT", new_y="NEXT")
        self.set_text_color(0, 0, 0)
        self.ln(1)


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


def _ask_llm_with_fallback(job_description: str, target_role: str) -> LLMResumePayload:
    """Query LLMs for ATS-optimized resume data using a multi-model fallback."""
    jd_truncated = job_description[:1200] if len(job_description) > 1200 else job_description

    prompt = f"""You are an expert technical resume writer specializing in ATS (Applicant Tracking System) optimization.

Target Role: {target_role}
Job Description:
---
{jd_truncated}
---
Candidate Skill Inventory: {', '.join(MASTER_SKILLS)}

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
    return LLMResumePayload(
        custom_summary=(
            f"Results-driven Senior Specialist with extensive experience in {target_role} domains, "
            f"corporate architecture frameworks, and scalable operational delivery models."
        ),
        top_skills=" | ".join(MASTER_SKILLS[:8]),
    )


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
    pdf.add_page()

    # 1. Professional Summary
    pdf.section_title("Professional Summary")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, _safe_latin1(ai_data.custom_summary), new_x="LEFT", new_y="NEXT")
    pdf.ln(2)

    # 2. Core Competencies
    pdf.section_title("Core Competencies & Technologies")
    pdf.set_font("Helvetica", "", 10)
    pdf.multi_cell(0, 5, _safe_latin1(ai_data.top_skills), new_x="LEFT", new_y="NEXT")
    pdf.ln(2)

    # 3. Professional Experience
    pdf.section_title("Professional Experience")
    lookup_role = _resolve_role_key(target_role)
    selected_history = MASTER_EXPERIENCE.get(lookup_role, MASTER_EXPERIENCE["Java Developer"])

    for job in selected_history:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(130, 5, _safe_latin1(f"{job['title']} - {job['company']}"), new_x="RIGHT", new_y="LAST")

        pdf.set_font("Helvetica", "I", 10)
        pdf.cell(0, 5, job["dates"], align="R", new_x="LEFT", new_y="NEXT")
        pdf.ln(1)

        pdf.set_font("Helvetica", "", 10)
        for bullet in job["bullets"]:
            pdf.multi_cell(0, 5, f"- {_safe_latin1(bullet)}", new_x="LEFT", new_y="NEXT")
        pdf.ln(2)

    # Generate a neutral resume filename without exposing recruiter details
    filename = generate_resume_filename(target_role)
    
    # Save to the custom_resumes directory
    output_path = os.path.join(OUTPUT_DIR, filename)
    
    # Output the PDF to the designated folder
    pdf.output(output_path)

    print(f"   [📄] Generated ATS-compliant Resume at: {output_path}")
    
    # Return the relative path for database storage
    return output_path