"""LLM-powered email pitch generator using a hybrid template approach.

This version keeps recruiter-facing fields and candidate-facing fields fully separated so that:
- greeting text can mention the recipient/recruiter,
- contact details always come from the candidate profile,
- the sign-off always uses the candidate name,
- downstream mailers can safely reuse the generated body without swapping identities.
"""

from __future__ import annotations

import json
import re
import time
from typing import Any, Mapping, Tuple

import requests

from master_profile import CANDIDATE_INFO

OLLAMA_URL = "http://localhost:11434/api/generate"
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
2. "opening_hook": 1-2 sentences explaining why the candidate's technical background is a strong match for the specific requirements mentioned in the post excerpt.
3. "experience_bullets": An array containing exactly 2 strings. Each string should be a bullet point highlighting a relevant technical skill or achievement tailored to the post's needs.

Respond ONLY with valid JSON. Do not include markdown formatting outside the JSON brackets.
Example format:
{{
    "subject": "Application: Senior Java Developer (C2C)",
    "opening_hook": "My background aligns well with your requirements for microservices architecture.",
    "experience_bullets": [
        "Built scalable backend systems using Spring Boot.",
        "Optimized database queries resulting in 30% performance increase."
    ]
}}
"""


def _safe_text(value: Any, fallback: str) -> str:
    """Return a clean non-empty string, otherwise a fallback."""
    if value is None:
        return fallback
    text = str(value).strip()
    return text if text else fallback


def _normalize_candidate_profile(profile: Mapping[str, Any]) -> dict[str, str]:
    """Normalize candidate contact data and guard against placeholder values."""
    normalized = {
        "name": _safe_text(profile.get("name"), "Anand Kumar"),
        "email": _safe_text(profile.get("email"), "[Email Not Set]"),
        "phone": _safe_text(profile.get("phone"), "[Phone Not Set]"),
        "linkedin": _safe_text(profile.get("linkedin"), "[LinkedIn Not Set]"),
    }

    # Treat obvious placeholder values as unset so they do not leak into the email.
    placeholder_checks = {
        "email": ("your_email@", "[Email Not Set]"),
        "phone": ("x", "[Phone Not Set]"),
        "linkedin": ("linkedin.com/in/anandkumar", "[LinkedIn Not Set]"),
    }

    email_lower = normalized["email"].lower()
    phone_lower = normalized["phone"].lower()
    linkedin_lower = normalized["linkedin"].lower()

    if any(token in email_lower for token, _ in [placeholder_checks["email"]]):
        normalized["email"] = "[Email Not Set]"
    if any(token in phone_lower for token, _ in [placeholder_checks["phone"]]):
        normalized["phone"] = "[Phone Not Set]"
    if any(token in linkedin_lower for token, _ in [placeholder_checks["linkedin"]]):
        normalized["linkedin"] = "[LinkedIn Not Set]"

    return normalized


def _format_experience_bullets(bullets: Any) -> str:
    """Format bullet content into plain-text email-friendly lines."""
    if isinstance(bullets, list) and bullets:
        return "\n".join(f"- {str(bullet).strip()}" for bullet in bullets if str(bullet).strip())

    return (
        "- Extensive background leading multi-tier system transformations using modern frameworks.\n"
        "- Proven experience streamlining CI/CD pipelines and driving technical infrastructure upgrades."
    )


def _ensure_candidate_signature(body: str, candidate_name: str) -> str:
    """Make sure the final sign-off belongs to the candidate, not the recipient."""
    text = (body or "").strip()
    candidate_name = candidate_name.strip() or "Anand Kumar"

    # If the body already contains a Best regards block, replace the trailing name.
    pattern = re.compile(r"(?ims)^(best regards,?\s*\n)([^\n]+)\s*$")
    match = pattern.search(text)
    if match:
        text = pattern.sub(rf"\1{candidate_name}", text, count=1)
        return text

    # If no sign-off exists, append one.
    return f"{text}\n\nBest regards,\n{candidate_name}"


def generate_personalized_email(
    post_text: str,
    target_role: str,
    recipient_name: str = "Recruiter",
    post_url: str = "",
    candidate_info: Mapping[str, Any] = CANDIDATE_INFO,
) -> Tuple[str, str]:
    """
    Generate a conversion-optimized email pitch.

    The LLM is only used for the dynamic hook and bullets.
    Python owns identity-sensitive content such as contact details and sign-off.
    """
    print("   [🤖] Extracting custom job hooks via Llama 3.2...")

    prompt = _build_prompt(post_text, target_role)
    payload = {
        "model": "llama3.2:latest",
        "prompt": prompt,
        "format": "json",
        "stream": False,
    }

    parsed: dict[str, Any] = {}
    last_error: Exception | None = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            timeout = BASE_TIMEOUT * attempt
            response = requests.post(OLLAMA_URL, json=payload, timeout=timeout)
            response.raise_for_status()

            raw_response = response.json().get("response", "{}")
            parsed = _sanitize_llm_json(raw_response)

            if parsed.get("subject") and parsed.get("opening_hook"):
                break
        except Exception as e:  # noqa: BLE001
            last_error = e
            if attempt < MAX_RETRIES:
                wait = 2 ** attempt
                print(f"   [⚠️] Ollama attempt {attempt} failed. Retrying in {wait}s...")
                time.sleep(wait)

    if last_error and not parsed:
        print(f"   [⚠️] Falling back to template because LLM generation failed: {last_error}")

    candidate = _normalize_candidate_profile(candidate_info)
    recipient = _safe_text(recipient_name, "Recruiter")

    subject = parsed.get("subject") or f"Application: {target_role} (C2C) - Available Immediately"
    opening_hook = parsed.get(
        "opening_hook",
        "My professional background aligns closely with the technical scope outlined in your post. "
        "I bring deep expertise across enterprise architectures, scalable system design, and cross-functional delivery.",
    )

    bullets = _format_experience_bullets(parsed.get("experience_bullets", []))

    body = (
        f"Hi {recipient},\n\n"
        f"I came across your recent LinkedIn post regarding the {target_role} opening "
        f"{f'({post_url}) ' if post_url else ''}and wanted to express my interest. "
        f"{opening_hook}\n\n"
        f"Here is a snapshot of my qualifications for your review:\n\n"
        f"Professional Summary:\n"
        f"Highly accomplished Senior IT Consultant specializing in architecting scalable enterprise solutions, "
        f"optimizing cloud-native frameworks, and executing end-to-end software delivery pipelines.\n\n"
        f"Experience Highlights:\n"
        f"{bullets}\n\n"
        f"Education Summary:\n"
        f"- Bachelor's Degree in Computer Science / Information Technology\n"
        f"- Advanced Technical Certifications\n\n"
        f"Contact Details:\n"
        f"- Phone: {candidate['phone']}\n"
        f"- Email: {candidate['email']}\n"
        f"- LinkedIn: {candidate['linkedin']}\n\n"
        f"I operate exclusively on a Corp-to-Corp (C2C) model, possess clear communication skills, "
        f"and am available to transition immediately (0-7 days notice). I have attached my custom "
        f"tailored resume for your consideration. Let me know if you have an open slot in your schedule to sync up.\n"
    )

    body = _ensure_candidate_signature(body, candidate["name"])
    return subject, body
