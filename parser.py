"""Post parsing helpers for the LinkedIn outbound pipeline."""

from __future__ import annotations

import re


_HIRING_MARKERS = (
    "we are hiring",
    "hiring",
    "urgent requirement",
    "immediate requirement",
    "looking for",
    "open position",
    "open positions",
    "vacancy",
    "contract role",
    "contract opportunity",
    "job opening",
    "required",
    "requirement",
)

_SELF_PROMO_MARKERS = (
    "actively looking",
    "open to work",
    "hire me",
    "my resume",
    "seeking opportunities",
    "resume attached",
    "please find my resume",
    "currently available",
    "available immediately",
)

_C2C_REQUIREMENT_MARKERS = (
    "c2c",
    "corp to corp",
    "corp-to-corp",
    "corp2corp",
    "1099",
)

# ==============================================================================
# NEW: GATE 1 - TOXIC C2C & BENCH SALES MARKERS
# ==============================================================================
_TOXIC_C2C_MARKERS = (
    "w2 only",
    "only w2",
    "no c2c",
    "not c2c",
    "no corp to corp",
    "no third party",
    "no 3rd party",
    "no h1b",
    "on my bench",
    "available on bench",
    "available consultants",
    "available consultant",
    "hotlist",
    "hotline",
    "bench sales",
    "benchsales",
    "looking for new opportunities",
    "please find my",
    "my hotlist",
    "resume attached",
)

_ROLE_SIGNATURES: dict[str, list[tuple[str, int]]] = {
    "Java Developer": [
        ("java developer", 6),
        ("java engineer", 6),
        ("spring boot", 4),
        ("microservices", 4),
        ("hibernate", 3),
        ("j2ee", 3),
        ("rest api", 2),
        ("restful", 2),
        ("backend", 2),
    ],
    "Business Analyst": [
        ("business analyst", 6),
        ("systems analyst", 4),
        ("functional analyst", 4),
        ("requirements gathering", 4),
        ("brd", 4),
        ("frd", 4),
        ("user stories", 3),
        ("uat", 3),
        ("stakeholder analysis", 2),
    ],
    "Project Manager": [
        ("project manager", 6),
        ("program manager", 5),
        ("delivery manager", 5),
        ("scrum master", 4),
        ("project coordinator", 3),
        ("agile", 2),
        ("sdlc", 2),
        ("stakeholder management", 2),
        ("release management", 2),
    ],
    "Data Analyst": [
        ("data analyst", 6),
        ("data scientist", 4),
        ("data engineer", 4),
        ("power bi", 4),
        ("tableau", 4),
        ("python", 3),
        ("pandas", 3),
        ("sql", 2),
        ("analytics", 2),
    ],
}


def clean_post_text(raw_text):
    """Strip standard LinkedIn UI navigation junk."""
    ui_junk = [
        "0 notifications",
        "Skip to search",
        "Skip to main content",
        "Skip to primary content",
        "Home",
        "My Network",
        "Jobs",
        "Messaging",
        "Notifications",
        "Me",
        "For Business",
        "Try Premium",
        "Posts",
        "Past 24 hours",
        "Sort by",
        "Content type",
        "From member",
        "All filters",
        "Reset",
        "Feed post",
    ]
    lines = raw_text.split("\n")
    cleaned_lines = [line.strip() for line in lines if line.strip() and line.strip() not in ui_junk]
    return "\n".join(cleaned_lines)


def extract_emails(text: str) -> list[str]:
    """Extract emails including common obfuscation techniques."""
    normalized_text = text.lower()

    normalized_text = re.sub(r'(\w)\s*(?:\[at\]|\(at\)|\{at\}|\bat\b)\s*(\w)', r'\1@\2', normalized_text)
    normalized_text = re.sub(r'(\w)\s*(?:\[dot\]|\(dot\)|\{dot\}|\bdot\b)\s*(\w)', r'\1.\2', normalized_text)

    email_pattern = r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}'
    emails = re.findall(email_pattern, normalized_text)
    return [e for e in sorted(set(emails)) if not e.endswith(('.png', '.jpg', '.css'))]


def _contains_any(text: str, phrases: tuple[str, ...]) -> bool:
    return any(phrase in text for phrase in phrases)


def _score_role(text_lower: str, signatures: list[tuple[str, int]]) -> int:
    return sum(weight for phrase, weight in signatures if phrase in text_lower)


def analyze_hiring_post(text):
    """
    Check whether a post is a hiring post and, when possible, infer the role.
    The returned role is only used for analytics; the campaign role comes from the
    user's search target.
    """
    text_lower = text.lower()

    # --- GATE 1: INSTANT TOXIC KEYWORD REJECTION ---
    if _contains_any(text_lower, _TOXIC_C2C_MARKERS):
        print("    [⚠️] Rejected at Gate 1: Found Toxic W2/Bench/Candidate phrase.")
        return False, "Rejected: W2/Bench/Candidate Keyword"

    # Reject if it doesn't even mention that they are hiring
    if not _contains_any(text_lower, _HIRING_MARKERS):
        return False, "Rejected: Not a Hiring Post"

    # Require a clear C2C/contract marker to avoid roles that are not C2C.
    if not _contains_any(text_lower, _C2C_REQUIREMENT_MARKERS):
        print("    [⚠️] Rejected at Gate 2: Missing explicit C2C / contract marker.")
        return False, "Rejected: Not a C2C Hiring Post"

    # Reject candidate-style self-promotion posts even if they contain hiring-like words.
    if _contains_any(text_lower, _SELF_PROMO_MARKERS):
        return False, "Rejected: Self Promo / Candidate"

    scores = {role: _score_role(text_lower, signatures) for role, signatures in _ROLE_SIGNATURES.items()}
    best_role = max(scores, key=lambda role: scores[role])
    best_score = scores[best_role]
    sorted_scores = sorted(scores.values(), reverse=True)
    runner_up = sorted_scores[1] if len(sorted_scores) > 1 else 0

    if best_score < 4:
        return True, None
    if best_score == runner_up and best_score < 6:
        return True, None

    return True, best_role


def extract_recruiter_name(raw_text):
    """Extract name from the LinkedIn header block."""
    lines = raw_text.split("\n")
    for line in lines:
        if "•" in line:
            name_part = line.split("•")[0].strip()
            clean_name = name_part.split(",")[0].strip()
            first_name = clean_name.split(" ")[0]
            if len(first_name) > 1 and first_name.isalpha():
                return first_name
    return "Recruiter"

import requests

import requests

OLLAMA_URL = "http://localhost:11434/api/generate"

def clean_messy_post(raw_text: str, target_role: str) -> str:
    """
    Cleans a messy LinkedIn post into a structured Job Description.
    Strips recruiter spam, hashtags, and unrelated jobs.
    """
    if not raw_text or len(raw_text) < 100:
        return raw_text # Too short to be a messy post

    prompt = f"""
    You are an expert technical data extractor. 
    Extract ONLY the job description, requirements, and technical skills specifically for the '{target_role}' role from the text below.
    
    Rules:
    1. Remove all recruiter names, emails, hashtags, and contact info.
    2. If multiple jobs are listed, IGNORE the others and ONLY output details for '{target_role}'.
    3. Return a clean, professional Job Description. Do not include conversational filler.

    Raw Post:
    {raw_text[:1500]}
    """
    
    try:
        response = requests.post(
            OLLAMA_URL,
            json={"model": "llama3.2:latest", "prompt": prompt, "stream": False},
            timeout=15
        )
        if response.status_code == 200:
            clean_jd = response.json().get("response", "").strip()
            # Ensure the LLM actually returned a substantial string
            if len(clean_jd) > 50: 
                return clean_jd
    except Exception as e:
        print(f"    [⚠️] LLM JD Cleaner fallback triggered: {e}")
        
    # Fallback: Just return the raw text but strip excess blank lines
    return "\n".join([line for line in raw_text.split('\n') if line.strip()])