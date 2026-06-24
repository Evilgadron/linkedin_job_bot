"""Orchestrator: drives the end-to-end LinkedIn outbound pipeline via dashboard bindings.

Optimizations:
- Smart Initial Authentication Buffer to bypass LinkedIn's rapid-search rate limiters.
- Graceful context handling and exception boundaries.
"""

from __future__ import annotations

import random
import re
import time

from playwright.sync_api import sync_playwright

from database import init_db, insert_lead, lead_exists, log_fetched_job
from email_generator import generate_personalized_email
from models import ScrapedPost
from parser import analyze_hiring_post, clean_post_text, extract_emails
from resume_generator import build_pdf
from scraper import fetch_recent_posts

INTER_QUERY_DELAY = (15, 30)  # seconds between search queries to avoid rate-limits
SESSION_DIR = "./linkedin_session"  # Unified persistent authentication directory


def _normalize_campaign_role(raw_role: str) -> str:
    """Convert a search query like 'JAVA DEVELOPER C2C' into a clean role label."""
    role = (raw_role or "").strip()
    if not role:
        return "Unknown Role"

    role = re.sub(
        r"\b(?:C2C|C-?C|CORP[-\s]?TO[-\s]?CORP|W2/C2C|1099|CONTRACT)\b",
        "",
        role,
        flags=re.IGNORECASE,
    )
    role = re.sub(r"\s+", " ", role).strip(" -,_/")

    if not role:
        return "Unknown Role"

    return role.title()


def _process_post(post: ScrapedPost, target_query: str) -> list[dict]:
    """Process a single scraped post and write detailed outcomes to our funnel logs."""
    results: list[dict] = []
    cleaned_text = clean_post_text(post.raw_snippet)
    campaign_role = _normalize_campaign_role(target_query)

    # Step 1: Validate hiring intent and detect the role only for analytics
    is_valid, detected_role = analyze_hiring_post(cleaned_text)
    if not is_valid:
        log_fetched_job(campaign_role, post.recruiter_name, post.post_url, "Dropped: Not Hiring / Invalid Role")
        return results

    if detected_role and detected_role != campaign_role:
        print(
            f"   [ℹ️] Classifier detected '{detected_role}' but campaign role is '{campaign_role}'. "
            "Using the campaign role for storage, filtering, and resume generation."
        )

    # Step 2: Extract corporate email targets
    emails = extract_emails(cleaned_text)
    if not emails:
        log_fetched_job(campaign_role, post.recruiter_name, post.post_url, "Dropped: No Email Found")
        return results

    recruiter_first_name = getattr(post, "recruiter_first_name", None) or post.recruiter_name.split()[0] or "Recruiter"
    
    for email in emails:
        # Pre-filter DB check to avoid expensive LLM calls if we already pitched them
        if lead_exists(email, campaign_role):
            log_fetched_job(campaign_role, post.recruiter_name, post.post_url, f"Dropped: Duplicate Lead ({email})")
            continue

        # Step 3: LLM Generation (Email)
        subject, body = generate_personalized_email(
            post_text=cleaned_text,
            target_role=campaign_role,
            recipient_name=recruiter_first_name,
            post_url=post.post_url,
        )
        
        if not subject or not body:
            log_fetched_job(campaign_role, post.recruiter_name, post.post_url, "Dropped: LLM Failure")
            continue
        # Step 4: Trigger personalized ATS Resume build FIRST so we have the filename
        unique_resume_path = build_pdf(cleaned_text, campaign_role, email)

        # Step 5: Database Persistence (Now passing the resume_path!)
        is_new = insert_lead(
            target_role=campaign_role,
            detected_role=detected_role,
            name=post.recruiter_name,
            email=email,
            subject=subject,
            body=body,
            snippet=cleaned_text,
            post_url=post.post_url,
            resume_path=unique_resume_path  # <--- THIS IS THE CRITICAL ADDITION
        )

        if is_new:
            log_fetched_job(campaign_role, post.recruiter_name, post.post_url, "Success: Added to Outbound Pipeline")
            results.append({"email": email, "role": campaign_role})
        else:
            log_fetched_job(campaign_role, post.recruiter_name, post.post_url, "Dropped: Concurrent Duplicate")
            # Optionally delete the unused pdf file here since it's a duplicate lead
            if os.path.exists(unique_resume_path):
                os.remove(unique_resume_path)

    return results


def orchestrate_bot(search_targets: list[str], headless: bool = False) -> None:
    init_db()
    total_new_leads = 0

    print("\n" + "=" * 60)
    print("🚀 LINKEDIN AI OUTBOUND ORCHESTRATOR STARTING...")
    print("=" * 60)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        context = browser.new_context(storage_state=f"{SESSION_DIR}/auth_state.json")
        page = context.new_page()

        print("[*] Hydrating authentication state. Opening feed...")
        page.goto("https://www.linkedin.com/feed/")

        # =========================================================================
        # FIX ISSUE 5: The Authentication/Network Hydration Buffer
        # Wait 15 to 25 seconds before doing any searches to allow LinkedIn to
        # fully validate cookies, initialize LocalStorage, and drop anti-bot flags.
        # =========================================================================
        buffer_time = random.randint(15, 25)
        print(f"[*] Buffering for {buffer_time} seconds to allow LinkedIn sensors to settle...")
        time.sleep(buffer_time)
        print("[✓] Session state hydrated and ready.")

        for idx, target_query in enumerate(search_targets):
            target_query = target_query.strip()
            if not target_query:
                continue

            print(f"\n🚀 [{idx + 1}/{len(search_targets)}] Target Pipeline for: '{target_query}'...")

            try:
                raw_posts = fetch_recent_posts(page, target_query)
            except Exception as e:
                print(f"[❌] Scraping failed for '{target_query}': {e}")
                continue

            if not raw_posts:
                print(f"[⚠️] No posts fetched for '{target_query}'. Skipping pipeline execution.")
                continue

            print(f"[*] Processing {len(raw_posts)} posts for '{target_query}'...")
            query_leads = 0

            for post in raw_posts:
                leads = _process_post(post, target_query)
                query_leads += len(leads)
                total_new_leads += len(leads)

            print(f"🏁 Completed '{target_query}': {query_leads} new leads added.")

            if idx < len(search_targets) - 1:
                delay = random.uniform(*INTER_QUERY_DELAY)
                print(f"[*] Cooling down context browser for {delay:.0f}s before next search dispatch...")
                time.sleep(delay)

        context.close()
        browser.close()

    print("\n" + "=" * 60)
    print(f"🎉 ENGINE RUN COMPLETE: {total_new_leads} TOTAL NEW LEADS SAVED!")
    print("=" * 60)

if __name__ == "__main__":
    # Test execution block
    TEST_ROLES = ["JAVA DEVELOPER C2C"]
    orchestrate_bot(TEST_ROLES, headless=False)