"""Orchestrator: drives the end-to-end LinkedIn outbound pipeline.

Fixes:
- Consumes typed ScrapedPost dataclass (no more raw dict KeyError risk)
- Uses recruiter_first_name property from dataclass (safe badge/title stripping)
- Pre-checks duplicate before expensive LLM calls
- Structured error handling per pipeline stage
- Configurable inter-query delay to reduce rate-limiting risk
"""

from __future__ import annotations

import random
import time

from scraper import fetch_recent_posts
from parser import clean_post_text, extract_emails, analyze_hiring_post
from email_generator import generate_personalized_email
from db_manager import init_db, insert_lead, lead_exists
from resume_generator import build_pdf
from models import ScrapedPost

# --- Configuration ---
SEARCH_TARGETS = [
    "JAVA DEVELOPER C2C",
    "BUSINESS ANALYST C2C",
    "PROJECT MANAGER C2C",
    "DATA ANALYST C2C",
]

INTER_QUERY_DELAY = (15, 30)  # seconds between search queries to avoid rate-limits


def _process_post(post: ScrapedPost) -> list[dict]:
    """Process a single scraped post through the validation and generation pipeline.
    Returns a list of lead result dicts (one per extracted email).
    """
    results = []

    cleaned_text = clean_post_text(post.raw_snippet)

    # Step 1: Validate hiring intent and role match
    is_valid, matched_role = analyze_hiring_post(cleaned_text)
    if not is_valid or not matched_role:
        return results

    # Step 2: Extract email addresses
    emails = extract_emails(cleaned_text)
    if not emails:
        return results

    # Step 3: Pre-filter duplicates before expensive LLM calls
    fresh_emails = [e for e in emails if not lead_exists(e, matched_role)]
    if not fresh_emails:
        return results

    # Step 4: Generate personalized email pitch (once per post, not per email)
    recruiter_first = post.recruiter_first_name
    try:
        subject, body = generate_personalized_email(
            post_text=cleaned_text,
            target_role=matched_role,
            recruiter_name=recruiter_first,
            post_url=post.post_url,
        )
    except Exception as e:
        print(f"   [⚠️] Email generation failed for {recruiter_first}: {e}")
        return results

    # Step 5: Process each email target
    for email in fresh_emails:
        # Generate tailored resume
        resume_path = None
        try:
            resume_path = build_pdf(cleaned_text, matched_role, email)
        except Exception as e:
            print(f"   [⚠️] Resume generation failed for {email}: {e}")

        # Commit to database
        was_inserted = insert_lead(
            target_role=matched_role,
            name=post.recruiter_name,
            email=email,
            subject=subject,
            body=body,
            snippet=cleaned_text[:120] + "...",
            post_url=post.post_url,
        )

        if was_inserted:
            results.append({
                "name": recruiter_first,
                "role": matched_role,
                "email": email,
                "resume": resume_path,
            })
            print(f"   [✓] Lead Saved: {recruiter_first} | [{matched_role}] | {email}")

    return results


def orchestrate_bot() -> None:
    """Main pipeline orchestrator."""
    print("=" * 60)
    print("🤖 LINKEDIN JOB BOT: MULTI-ROLE & AI RESUME ENGINE ACTIVE 🤖")
    print("=" * 60)

    init_db()
    total_new_leads = 0

    for idx, target_query in enumerate(SEARCH_TARGETS):
        print(f"\n🚀 [{idx + 1}/{len(SEARCH_TARGETS)}] Pipeline for: '{target_query}'...")

        # --- Scrape ---
        try:
            raw_posts = fetch_recent_posts(target_query)
        except FileNotFoundError as e:
            print(f"[❌] Auth error: {e}")
            return  # Fatal: no point continuing without auth
        except Exception as e:
            print(f"[❌] Scraping failed for '{target_query}': {e}")
            continue

        if not raw_posts:
            print(f"[⚠️] No posts fetched for '{target_query}'. Skipping.")
            continue

        print(f"[*] Processing {len(raw_posts)} posts for '{target_query}'...")
        query_leads = 0

        # --- Process each post ---
        for post in raw_posts:
            leads = _process_post(post)
            query_leads += len(leads)
            total_new_leads += len(leads)

        print(f"🏁 Completed '{target_query}': {query_leads} new leads.")

        # Inter-query delay (skip after last query)
        if idx < len(SEARCH_TARGETS) - 1:
            delay = random.uniform(*INTER_QUERY_DELAY)
            print(f"[*] Cooling down {delay:.0f}s before next query...")
            time.sleep(delay)

    print("\n" + "=" * 60)
    print(f"🎉 ENGINE COMPLETE: {total_new_leads} TOTAL NEW LEADS ADDED!")
    print("=" * 60)


if __name__ == "__main__":
    orchestrate_bot()