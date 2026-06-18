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

    if _contains_any(text_lower, _SELF_PROMO_MARKERS) and not _contains_any(text_lower, _HIRING_MARKERS):
        return False, None

    if not _contains_any(text_lower, _HIRING_MARKERS):
        return False, None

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
