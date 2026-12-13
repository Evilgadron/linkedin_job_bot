"""Environment variables and static app configuration.

Optimizations:
- Removed obsolete RESUME_MAPPING (resumes are dynamically generated now).
- Removed candidate details (now correctly sourced from master_profile.py).
"""

import os
from dotenv import load_dotenv

# Load local environment variables from .env if present
load_dotenv()

# ==========================================
# 🔐 API KEYS & TOKENS
# ==========================================
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
LI_AT_COOKIE = os.getenv("LI_AT_COOKIE", "")

# ==========================================
# 🌐 CHROME PROFILE CONFIGURATION
# ==========================================
# Chrome remote-debugging cannot use the default Google Chrome user-data directory.
# Use a custom, non-default profile directory so Playwright can drive Chrome reliably.
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_CHROME_USER_DATA_DIR = os.path.join(PROJECT_ROOT, "chrome_profile_data")
CHROME_USER_DATA_DIR = os.getenv("CHROME_USER_DATA_DIR", DEFAULT_CHROME_USER_DATA_DIR)
CHROME_PROFILE = "Profile 2" #os.getenv("CHROME_PROFILE", "LinkedInBot").strip() or "LinkedInBot"
CHROME_BROWSER_CHANNEL = os.getenv("CHROME_BROWSER_CHANNEL", "chrome")


def get_chrome_browser_context(playwright, headless: bool = False, viewport: dict | None = None):
    """Open a persistent browser context using a dedicated Chrome profile directory."""
    user_data_dir = os.path.normpath(CHROME_USER_DATA_DIR)
    profile_dir = CHROME_PROFILE.strip()

    os.makedirs(user_data_dir, exist_ok=True)

    profile_path = os.path.join(user_data_dir, profile_dir)
    os.makedirs(profile_path, exist_ok=True)

    context = playwright.chromium.launch_persistent_context(
        user_data_dir=user_data_dir,
        channel=CHROME_BROWSER_CHANNEL,
        headless=headless,
        args=[f"--profile-directory={profile_dir}"],
        viewport=viewport or {"width": 1280, "height": 800},
    )
    return context


# ==========================================
# ⚙️ APPLICATION LIMITS
# ==========================================
MAX_EMAILS_PER_DAY = 20
DB_NAME = "leads_database.db"
SESSION_DIR = "./linkedin_session"

# ==========================================
# 📧 SMTP MAIL SERVER CONFIGURATION
# ==========================================
# IMPORTANT: Keep these credentials out of version control (use .env)
SENDER_EMAIL = os.getenv("SENDER_EMAIL", "your_email@gmail.com")
SENDER_PASSWORD = os.getenv("SENDER_PASSWORD", "xxxx xxxx xxxx xxxx")
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 465