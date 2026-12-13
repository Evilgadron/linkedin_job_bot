"""Typed Data Transfer Objects for the LinkedIn Job Bot pipeline.

Replaces raw dictionaries with validated dataclasses to eliminate
KeyError/TypeError crashes and enforce schema consistency across
all pipeline stages."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class ScrapedPost:
    """Immutable record produced by the scraper layer."""
    recruiter_name: str
    post_url: str
    raw_snippet: str

    def __post_init__(self):
        if not self.recruiter_name or not self.recruiter_name.strip():
            object.__setattr__(self, 'recruiter_name', 'Recruiter')
        if not self.post_url or 'linkedin.com' not in self.post_url:
            raise ValueError(f"Invalid LinkedIn post URL: {self.post_url!r}")
        if len(self.raw_snippet) < 50:
            raise ValueError("raw_snippet too short to be a valid post body")

    @property
    def recruiter_first_name(self) -> str:
        """Safely extract first name, stripping LinkedIn badges and titles."""
        name = self.recruiter_name
        # Strip common LinkedIn badge suffixes
        for badge in ('\u2022 1st', '\u2022 2nd', '\u2022 3rd', '• 1st', '• 2nd', '• 3rd'):
            name = name.replace(badge, '')
        # Strip trailing titles after comma
        name = name.split(',')[0].strip()
        parts = name.split()
        if parts and len(parts[0]) > 1:
            first = parts[0]
            # Reject if it looks like a system tag
            if any(tag in first.lower() for tag in ('follow', 'view', 'connect')):
                return 'Hiring Team'
            return first
        return 'Hiring Team'


@dataclass
class QualifiedLead:
    """A scraped post that passed validation filters."""
    post: ScrapedPost
    matched_role: str
    emails: list[str]
    cleaned_text: str
    subject: str = ''
    body: str = ''
    resume_path: Optional[str] = None


@dataclass
class LLMEmailPayload:
    """Validated output from the LLM email generator."""
    subject: str
    body: str

    def __post_init__(self):
        # Sanitize markdown artifacts the LLM may hallucinate
        for char in ('```', '**', '##', '\\n\\n\\n'):
            self.subject = self.subject.replace(char, '')
            self.body = self.body.replace(char, '')
        # Collapse excessive whitespace
        self.body = re.sub(r'\n{4,}', '\n\n\n', self.body)


@dataclass
class LLMResumePayload:
    """Validated output from the LLM resume optimizer."""
    custom_summary: str
    top_skills: str
    matched_keywords: str = ""

    def __post_init__(self):
        # Strip markdown fencing the LLM may wrap around JSON
        for char in ('```json', '```', '**'):
            self.custom_summary = self.custom_summary.replace(char, '')
            self.top_skills = self.top_skills.replace(char, '')
            self.matched_keywords = self.matched_keywords.replace(char, '')
        self.custom_summary = self.custom_summary.strip()
        self.top_skills = self.top_skills.strip()
        self.matched_keywords = self.matched_keywords.strip()
