"""LLM-powered email pitch generator using a hybrid template approach.

Optimizations:
- Multi-Model AI Router: Automatically fails over to backup models if the primary LLM crashes.
- Bulletproof Signature Generation: Bypasses regex entirely by hardcoding the sign-off outside LLM influence.
- Scannable Recruiter Format: Short, high-signal body (hook + 2-3 tailored bullets + quick-glance
  logistics) instead of a full profile dump, so a recruiter can evaluate fit in seconds.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any, Mapping, Tuple

import requests

from master_profile import CANDIDATE_INFO

OLLAMA_URL = "http://localhost:11434/api/generate"
# Multi-Model Fallback Queue - Order of priority
AI_MODELS = ["llama3.2:latest", "mistral:latest", "gemma:latest"] 
MAX_RETRIES = 2
BASE_TIMEOUT = 30  # seconds


def _sanitize_llm_json(raw: str) -> dict[str, Any]:
    """Parse LLM output as JSON after stripping common code-fence wrappers."""
    cleaned = re.sub(r"^```(?:json)?\s*", "", raw.strip())
    cleaned = re.sub(r"\s*```$", "", cleaned)
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else {}
    except json.JSONDecodeError:
        return {}


def _build_prompt(post_text: str, target_role: str) -> str:
    """Construct a strict prompt asking the LLM only for variable content."""
    truncated_post = post_text[:800] if len(post_text) > 800 else post_text

    return f"""You are an expert technical recruiter analyzing a job post to customize a cold outreach template.

Context:
- Target Role: {target_role}
- Job Post Excerpt:
---
{truncated_post}
---

Task: Output a JSON object with EXACTLY these three keys:
1. "subject": A professional email subject line (max 80 chars, mention "{target_role}" and "C2C").
2. "opening_hook": 1-2 sentences explaining why the candidate's technical background is a strong match for the specific requirements mentioned in the post excerpt. Do NOT write greetings or sign-offs.
3. "experience_bullets": An array containing exactly 2 strings. Each string should be a bullet point highlighting a relevant technical skill or achievement tailored to the post's needs.

Respond ONLY with valid JSON. Do not include markdown formatting outside the JSON brackets.
Example format:
{{
    "subject": "Application: Senior Java Developer (C2C) - Open to Relocate",
    "opening_hook": "My background aligns well with your requirements for microservices architecture.",
    "experience_bullets": [
        "Built scalable backend systems using Spring Boot.",
        "Optimized database queries resulting in 30% performance increase."
    ]
}}
"""


def _safe_text(value: Any, fallback: str) -> str:
    if value is None:
        return fallback
    text = str(value).strip()
    return text if text else fallback


def _normalize_candidate_profile(profile: Mapping[str, Any]) -> dict[str, str]:
    normalized = {
        "name": _safe_text(profile.get("name"), "Anand Kumar"),
        "email": _safe_text(profile.get("email"), "[Email Not Set]"),
        "phone": _safe_text(profile.get("phone"), "[Phone Not Set]"),
        "linkedin": _safe_text(profile.get("linkedin"), "[LinkedIn Not Set]"),
    }
    
    # Filter out empty placeholder data
    if "your_email" in normalized["email"].lower():
        normalized["email"] = "[Email Not Set]"
    if "x" in normalized["phone"].lower() and len(normalized["phone"]) < 15:
        normalized["phone"] = "[Phone Not Set]"

    return normalized

def _add_job_description_to_body(body: str, post_text: str, post_url: str) -> str:
    """Append a brief job description to the email body if the post text is not empty."""
    post_ref = f" ({post_url})" if post_url else ""

    if post_text.strip():
        truncated_post = post_text[:300] + ("... more" if len(post_text) > 300 else "") + (f"\n Linkedin Job Link: {post_ref}" if post_ref else "")
        return f"{body}\n\nJob Description:\n{truncated_post}"
    return body


def _format_experience_bullets(bullets: Any) -> str:
    if isinstance(bullets, list) and bullets:
        return "\n".join(f"- {str(bullet).strip()}" for bullet in bullets if str(bullet).strip())
    return (
        "- Extensive background leading multi-tier system transformations using modern frameworks.\n"
        "- Proven experience streamlining CI/CD pipelines and driving technical infrastructure upgrades."
    )


def _call_llm_with_fallback(prompt: str) -> dict[str, Any]:
    """
    Iterates through the AI_MODELS list. If one fails or times out, it instantly tries the next.
    """
    for model_name in AI_MODELS:
        print(f"    [*] Attempting generation with AI Model: {model_name}...")
        payload = {
            "model": model_name,
            "prompt": prompt,
            "stream": False,
            "format": "json" # Enforce strict JSON mode in Ollama
        }
        
        for attempt in range(MAX_RETRIES):
            try:
                response = requests.post(OLLAMA_URL, json=payload, timeout=BASE_TIMEOUT)
                response.raise_for_status()
                result_json = response.json()
                
                parsed_data = _sanitize_llm_json(result_json.get("response", ""))
                if parsed_data and "subject" in parsed_data:
                    print(f"    [✓] Success using {model_name}")
                    return parsed_data
                    
            except requests.exceptions.RequestException as e:
                print(f"    [⚠️] {model_name} attempt {attempt + 1} failed: {e}")
                time.sleep(2)
                
        print(f"    [❌] Model {model_name} exhausted. Falling back to next model...")

    print("    [❌] ALL AI MODELS FAILED. Returning empty payload.")
    return {}


def generate_personalized_email(
    post_text: str, target_role: str, recipient_name: str, post_url: str = ""
) -> Tuple[str, str]:
    # Import the additional dictionaries and lists from master_profile
    from master_profile import CANDIDATE_INFO, MASTER_SKILLS, EDUCATION
    
    candidate = _normalize_candidate_profile(CANDIDATE_INFO)
    recipient = recipient_name.strip() or "Hiring Team"
    
    prompt = _build_prompt(post_text, target_role)
    parsed = _call_llm_with_fallback(prompt)

    # Fallbacks if LLM completely fails
    subject = parsed.get("subject", f"Application: {target_role} (C2C) - {candidate['name']} - Open to Relocate")
    opening_hook = parsed.get(
        "opening_hook", 
        "My technical background aligns perfectly with the requirements outlined in your job post, particularly in designing scalable applications and driving cross-functional delivery."
    )
    experience_bullets = _format_experience_bullets(parsed.get("experience_bullets"))

    # --- Condensed, scannable profile snippets ---

    # Top 5-6 skills only (not the full catalog) - pick the first couple items
    # from each category so the list stays tight and readable at a glance.
    top_skills: list[str] = []
    for _category, skills in MASTER_SKILLS.items():
        for skill in skills:
            if skill and skill not in top_skills:
                top_skills.append(skill)
            if len(top_skills) >= 8:
                break
        if len(top_skills) >= 8:
            break
    skills_line = ", ".join(top_skills)

    # Single-line highest degree instead of the full education history
    education_line = ""
    if EDUCATION:
        top_edu = EDUCATION[0]
        education_line = (
            f"{top_edu.get('degree', '')} - {top_edu.get('institution', '')} "
            f"({top_edu.get('dates', '')})"
        ).strip(" -")

    # Logistics condensed into one quick-glance line
    location = CANDIDATE_INFO.get("location", "Not specified")
    relocate = CANDIDATE_INFO.get("open_to_relocate", "Not specified")
    work_auth = CANDIDATE_INFO.get("work_authorization", "Not specified")
    availability = CANDIDATE_INFO.get("availability", "Immediately (0-7 days)")
    total_exp = CANDIDATE_INFO.get("total_experience", "Not specified")

    post_ref = f" ({post_url})" if post_url else ""

    job_description = _add_job_description_to_body("", post_text, post_url)  # Append job description if available


    # Short, high-signal body: hook up top, tailored bullets, one-line logistics,
    # contact info, resume mention, and a low-friction CTA. No full skills/education
    # dump and no job description pasted back - the recruiter already has that.
    body = (
        f"Hi {recipient},\n\n"
        f"I saw your {target_role} opening{post_ref} and wanted to reach out - "
        f"{opening_hook}\n\n"
        f"Quick highlights:\n"
        f"{experience_bullets}\n\n"
        f"Snapshot: {total_exp} experience | {location} | {availability} | "
        f"{work_auth} | Relocation: {relocate}\n"
        f"{f'Education: {education_line}' + chr(10) if education_line else ''}"
        f"Core skills: {skills_line}\n\n"
        f"I work on a Corp-to-Corp (C2C) basis and can move quickly - Open to Relocation - resume attached. "
        f"Happy to jump on a quick call if this looks like a fit.\n\n"
        f"Best,\n"
        f"{candidate['name']}\n"
        f"{candidate['phone']} | {candidate['email']} | {candidate['linkedin']}"
        f"\n-------------------------------------------------------------------\n"
        f"{job_description}"
    )

    return subject, body