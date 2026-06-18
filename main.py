"""Orchestrator: drives the end-to-end LinkedIn outbound pipeline via dashboard bindings."""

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

    # Step 3: LLM Generation (Email)
    subject, body = generate_personalized_email(
        post_text=cleaned_text,
        target_role=campaign_role,
        recipient_name=recruiter_first_name,
        post_url=post.post_url,
    )

    for email in emails:
        # Pre-flight deduplication check
        if lead_exists(email, campaign_role):
            log_fetched_job(campaign_role, post.recruiter_name, post.post_url, "Skipped: Duplicate Lead")
            continue

        # Step 4: LLM Generation (Resume)
        try:
            _resume_path = build_pdf(cleaned_text, campaign_role, email)
            log_status = "Success: Resume Created"
        except Exception as e:  # noqa: BLE001
            print(f"   [⚠️] Failed to generate AI Resume for {email}: {e}")
            _resume_path = None
            log_status = "Success: Lead Captured (Resume Failed)"

        # Step 5: Save to Database
        was_inserted = insert_lead(
            target_role=campaign_role,
            detected_role=detected_role,
            name=post.recruiter_name,
            email=email,
            subject=subject,
            body=body,
            snippet=cleaned_text[:120] + "...",
            post_url=post.post_url,
        )
        if was_inserted:
            log_fetched_job(campaign_role, post.recruiter_name, post.post_url, log_status)
            print(f"   [✓] Lead Saved: {recruiter_first_name} | [Campaign: {campaign_role}] | {email}")
            results.append({"email": email, "role": campaign_role, "detected_role": detected_role})

    return results


def orchestrate_bot(search_targets: list[str], headless: bool = True) -> None:
    """Programmatic pipeline entrypoint triggered by the Streamlit application platform."""
    print("=" * 60)
    print("🤖 LINKEDIN JOB BOT: MULTI-ROLE & AI RESUME ENGINE ACTIVE 🤖")
    print("=" * 60)

    init_db()
    total_new_leads = 0

    print("\n[*] Binding runtime layer to stable persistent context profile...")
    with sync_playwright() as p:
        try:
            context = p.chromium.launch_persistent_context(
                user_data_dir=SESSION_DIR,
                headless=headless,
                viewport={"width": 1440, "height": 900},
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
                locale="en-US",
                timezone_id="America/New_York",
            )
            context.add_init_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined});")
            page = context.new_page()
        except Exception as e:  # noqa: BLE001
            print(f"[❌] Fatal Browser Initialization Fault: {e}")
            return

        for idx, target_query in enumerate(search_targets):
            target_query = target_query.strip()
            if not target_query:
                continue

            print(f"\n🚀 [{idx + 1}/{len(search_targets)}] Target Pipeline for: '{target_query}'...")

            try:
                raw_posts = fetch_recent_posts(page, target_query)
            except Exception as e:  # noqa: BLE001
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
                print(f"[*] Cooling down context browser for {delay:.0f}s before search dispatch...")
                time.sleep(delay)

        context.close()

    print("\n" + "=" * 60)
    print(f"🎉 ENGINE RUN COMPLETE: {total_new_leads} TOTAL NEW LEADS SAVED!")
    print("=" * 60)


if __name__ == "__main__":
    TEST_ROLES = ["JAVA DEVELOPER C2C", "DATA ANALYST C2C"]
    orchestrate_bot(TEST_ROLES, headless=False)
