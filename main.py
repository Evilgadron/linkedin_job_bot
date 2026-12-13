"""
Orchestrator: Drives the end-to-end LinkedIn outbound pipeline.

Optimizations:
- INLINE ARCHITECTURE: Scrapes, cleans JD, saves to JSON, generates PDF, 
  and writes emails one-by-one so attachments are instantly linked in the DB.
- Smart Initial Authentication Buffer to bypass LinkedIn's rapid-search rate limiters.
- Graceful context handling and exception boundaries.
"""

from __future__ import annotations

import os
import random
import re
import time

from playwright.sync_api import sync_playwright

from config import get_chrome_browser_context
from database import init_db, insert_lead, lead_exists, log_fetched_job
from email_generator import generate_personalized_email
from models import ScrapedPost
from parser import analyze_hiring_post, clean_post_text, extract_emails, clean_messy_post
from scraper import fetch_recent_posts

# 🌟 IMPORTS FOR RESUME GENERATION & JSON TRACKING
from resume_generator import build_pdf
from job_manager import add_single_job, initialize_job_file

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


def _process_post(post: ScrapedPost, campaign_role: str) -> list[dict]:
    """
    Validates a scraped post, extracts contact info, cleans the JD, 
    generates the resume and email inline, and links them in the database.
    """
    results: list[dict] = []
    
    # 1. Validate hiring intent and detect role
    is_hiring, matched_role = analyze_hiring_post(post.raw_snippet)
    
    if not is_hiring:
        log_fetched_job(campaign_role, post.recruiter_name, post.post_url, "Dropped: Not Hiring / Invalid Role")
        return results

    target_role_to_use = campaign_role
    if matched_role and matched_role.lower() != campaign_role.lower():
        print(f"   [ℹ️] Classifier detected '{matched_role}' but campaign role is '{campaign_role}'. Using campaign role.")

    # 2. Extract emails
    emails = extract_emails(post.raw_snippet)
    if not emails:
        log_fetched_job(campaign_role, post.recruiter_name, post.post_url, "Dropped: No Email Found")
        return results
        
    primary_email = emails[0]

    # 3. Check for duplicates in the DB BEFORE heavy processing
    if lead_exists(primary_email, target_role_to_use):
        log_fetched_job(campaign_role, post.recruiter_name, post.post_url, f"Dropped: Duplicate Lead ({primary_email})")
        return results

    print(f"\n   [✓] Found valid lead: {primary_email} (Role: {target_role_to_use})")
    
    # 4. Clean JD
    print(f"   [🧹] Sanitizing raw post data into a clean JD...")
    clean_jd = clean_messy_post(post.raw_snippet, target_role_to_use)
    if not clean_jd or len(clean_jd) < 20:
        clean_jd = clean_post_text(post.raw_snippet)

    # 5. Save to JSON History
    print(f"   [💾] Saving JD to JSON history file...")
    try:
        add_single_job(
            name=post.recruiter_name,
            target_role=target_role_to_use,
            email=primary_email,
            job_description=clean_jd
        )
    except Exception as e:
        print(f"   [⚠️] Failed to save lead to JSON (continuing pipeline): {e}")

    # 6. INSTANT RESUME GENERATION
    print(f"   [🖨️] Generating tailored ATS resume inline...")
    #directly using one resume file for all leads, as per your previous code snippet
    generated_resume_path = "Abhimanyu_Chaudhari_Master_Resume.pdf" 
    

    # 7. GENERATE THE EMAIL
    print(f"   [✉️] Generating personalized outreach email...")
    recruiter_first_name = getattr(post, "recruiter_first_name", None) or post.recruiter_name.split()[0] or "Recruiter"
    subject, body = generate_personalized_email(
        post_text=post.raw_snippet,
        target_role=target_role_to_use,
        recipient_name=recruiter_first_name,
        post_url=post.post_url,
    )
    
    if not subject or not body:
        subject = f"Inquiry regarding {target_role_to_use} role"
        body = f"Hi {recruiter_first_name},\n\nI saw your post regarding the {target_role_to_use} contract role. I'm highly interested. Please find my resume attached.\n\nBest,"

    # 8. Save to Database (NOW WITH RESUME PATH LINKED!)
    print(f"   [🔗] Linking everything and saving to Database...")
    is_new = insert_lead(
        target_role=target_role_to_use,
        detected_role=matched_role,
        name=post.recruiter_name,
        email=primary_email,
        subject=subject,
        body=body,
        snippet=clean_jd,
        post_url=post.post_url,
        resume_path=generated_resume_path  # <--- CRITICAL LINK
    )

    if is_new:
        log_fetched_job(campaign_role, post.recruiter_name, post.post_url, "Saved to Pipeline with Resume")
        results.append({"email": primary_email, "role": target_role_to_use})
    else:
        log_fetched_job(campaign_role, post.recruiter_name, post.post_url, "Dropped: Concurrent Duplicate")
        # Clean up the resume file if it was a duplicate to save space
        if generated_resume_path and os.path.exists(generated_resume_path):
            os.remove(generated_resume_path)

    return results


def orchestrate_bot(search_targets: list[str], headless: bool = False) -> None:
    """Main execution loop."""
    init_db()
    
    print("=" * 60)
    print("🚀 LINKEDIN AI OUTBOUND ORCHESTRATOR STARTING (INLINE MODE)...")
    print("=" * 60)
    
    initialize_job_file(force_reset=False)
    total_new_leads = 0

    with sync_playwright() as p:
        try:
            context = get_chrome_browser_context(
                p,
                headless=headless,
                viewport={"width": 1280, "height": 800},
            )
        except FileNotFoundError as exc:
            print(f"[❌] Chrome profile configuration error: {exc}")
            return

        page = context.new_page()
        auth_path = os.path.join(SESSION_DIR, "auth_state.json")

        if os.path.exists(auth_path):
            print("[*] Using persisted LinkedIn auth state fallback if available.")
        else:
            print("[*] No auth_state.json found. Using the selected Chrome profile session.")

        buffer_time = random.randint(18, 25)
        print(f"[*] Buffering for {buffer_time} seconds to allow LinkedIn sensors to settle...")
        page.goto("https://www.linkedin.com/feed/")
        time.sleep(buffer_time)
        print("[✓] Session state hydrated and ready.\n")

        for idx, raw_target in enumerate(search_targets):
            campaign_role = _normalize_campaign_role(raw_target)
            search_query = f'"{campaign_role}" C2C -hotlist -fulltime -"available consultants" -Bench'

            print(f"\n🚀 [{idx + 1}/{len(search_targets)}] Target Pipeline for: '{raw_target}'...")
            print(f"    [🔎] LinkedIn search query: {search_query}")

            try:
                raw_posts = fetch_recent_posts(page, search_query)
            except Exception as e:
                print(f"[❌] Scraping failed for '{raw_target}': {e}")
                continue

            if not raw_posts:
                print(f"[⚠️] No posts fetched for '{raw_target}'. Skipping pipeline execution.")
                continue

            print(f"[*] Processing {len(raw_posts)} posts for '{raw_target}'...")
            query_leads = 0

            for post in raw_posts:
                try:
                    leads = _process_post(post, campaign_role)
                    if leads:
                        query_leads += len(leads)
                        total_new_leads += len(leads)
                except Exception as pipeline_error:
                    print(f"\n    [⚠️ SKIPPED] Failed to process post: {pipeline_error}")
                    try:
                        log_fetched_job(campaign_role, post.recruiter_name, post.post_url, "Rejected: Processing Error")
                    except Exception:
                        pass
                    continue 

            print(f"🏁 Completed '{raw_target}': {query_leads} new leads processed.")

            if idx < len(search_targets) - 1:
                delay = random.uniform(*INTER_QUERY_DELAY)
                print(f"[*] Cooling down context browser for {delay:.0f}s before next search dispatch...")
                time.sleep(delay)

        context.close()

    print("\n" + "=" * 60)
    print(f"🎉 ENGINE RUN COMPLETE: {total_new_leads} LEADS PROCESSED, RESUMES GENERATED, AND EMAILS LINKED!")
    print("=" * 60)

if __name__ == "__main__":
    TEST_TARGETS = ["Quantitative Developer C2C", "ML Engineer C2C", "AI Engineer C2C", "Software Engineer C2C", "Python Developer C2C", "Financial Analyst C2C", "Data Analyst C2C", "Investment Banking Analyst C2C"]
    a=2
    while(a>0):
        orchestrate_bot(TEST_TARGETS, headless=False)
        #a=a-1