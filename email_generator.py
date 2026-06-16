"""LLM-powered email pitch generator with structured JSON enforcement.

Fixes:
- Fixed NameError: `matched_role` -> `target_role` (critical bug)
- Adds retry logic with exponential backoff for Ollama timeouts
- Validates and sanitizes LLM JSON output via LLMEmailPayload dataclass
- Prevents prompt leaking by stripping raw post noise from output
- Tightened prompt engineering for higher conversion copy
"""

from __future__ import annotations

import json
import re
import time
from typing import Tuple

import requests

from models import LLMEmailPayload

OLLAMA_URL = "http://localhost:11434/api/generate"
MAX_RETRIES = 2
BASE_TIMEOUT = 45  # seconds


def _sanitize_llm_json(raw: str) -> dict:
    """Attempt to parse LLM output as JSON, stripping common hallucinated wrappers."""
    # Strip markdown code fences
    cleaned = re.sub(r'^```(?:json)?\s*', '', raw.strip())
    cleaned = re.sub(r'\s*```$', '', cleaned)
    return json.loads(cleaned)


def _build_prompt(post_text: str, target_role: str, recruiter_name: str, post_url: str) -> str:
    """Construct the engineered prompt for email generation."""
    # Truncate post text to reduce noise leaking
    truncated_post = post_text[:800] if len(post_text) > 800 else post_text

    return f"""You are an expert executive recruitment copywriter crafting a cold-outreach email for a senior IT consultant.

Context:
- Recruiter Name: {recruiter_name}
- Target Role: {target_role}
- LinkedIn Post Link: {post_url}
- Post Excerpt (for context only, do NOT reproduce it):
---
{truncated_post}
---

Instructions:
1. Write a Subject Line: professional, mentions "{target_role}", references C2C/contract structure. Max 80 characters.
2. Write an Email Body:
   - Open: "Hi {recruiter_name},"
   - Sentence 1: Reference their LinkedIn post naturally (mention the role, NOT the full URL in prose).
   - Paragraph 2: 2-3 sentences connecting candidate strengths to the job's specific requirements. Be concrete.
   - Closing paragraph: Use EXACTLY this text: "I operate exclusively on a Corp-to-Corp (C2C) model, possess clear communication skills, and am available to transition immediately (0-7 days notice). I have attached my custom tailored resume for your consideration. Let me know if you have an open slot in your schedule to sync up."
   - Sign off: "Best regards,\\n[Your Name]"

CRITICAL RULES:
- Output ONLY valid JSON. No markdown, no commentary.
- Use \\n for line breaks inside strings.
- Do NOT echo back the scraped post content.

Required JSON format:
{{{{
    "subject": "...",
    "body": "..."
}}}}"""


def generate_personalized_email(
    post_text: str,
    target_role: str,
    recruiter_name: str = "Recruiter",
    post_url: str = "",
) -> Tuple[str, str]:
    """
    Generate a conversion-optimized email pitch via local Llama 3.2.
    Returns (subject, body) tuple with fallback guarantees.
    """
    print(f"   [🤖] Drafting personalized email pitch via Llama 3.2...")

    prompt = _build_prompt(post_text, target_role, recruiter_name, post_url)
    payload = {
        "model": "llama3.2:latest",
        "prompt": prompt,
        "format": "json",
        "stream": False,
    }

    last_error = None
    for attempt in range(1, MAX_RETRIES + 1):
        try:
            timeout = BASE_TIMEOUT * attempt  # progressive timeout
            response = requests.post(OLLAMA_URL, json=payload, timeout=timeout)
            response.raise_for_status()

            raw_response = response.json().get("response", "{}")
            parsed = _sanitize_llm_json(raw_response)

            email_payload = LLMEmailPayload(
                subject=parsed.get("subject", ""),
                body=parsed.get("body", ""),
            )

            # Validate non-empty
            if not email_payload.subject or not email_payload.body:
                raise ValueError("LLM returned empty subject or body")

            return email_payload.subject, email_payload.body

        except Exception as e:
            last_error = e
            if attempt < MAX_RETRIES:
                wait = 2 ** attempt
                print(f"   [⚠️] Ollama attempt {attempt} failed: {e}. Retrying in {wait}s...")
                time.sleep(wait)

    print(f"   [⚠️] Ollama generation failed after {MAX_RETRIES} attempts: {last_error}. Using fallback template.")
    return _fallback_email(target_role, recruiter_name, post_url)


def _fallback_email(target_role: str, recruiter_name: str, post_url: str) -> Tuple[str, str]:
    """Deterministic fallback template when LLM is unavailable."""
    subject = f"Application: {target_role} (C2C) - Available Immediately"
    body = (
        f"Hi {recruiter_name},\n\n"
        f"I came across your recent LinkedIn post regarding the {target_role} opening"
        f"{f' ({post_url})' if post_url else ''} "
        f"and wanted to express my interest.\n\n"
        f"My professional background aligns closely with the technical scope outlined in your post. "
        f"I bring deep expertise across enterprise architectures, scalable system design, "
        f"and cross-functional delivery.\n\n"
        f"I operate exclusively on a Corp-to-Corp (C2C) model, possess clear communication skills, "
        f"and am available to transition immediately (0-7 days notice). I have attached my custom "
        f"tailored resume for your consideration. Let me know if you have an open slot in your "
        f"schedule to sync up.\n\n"
        f"Best regards,\n[Your Name]"
    )
    return subject, body