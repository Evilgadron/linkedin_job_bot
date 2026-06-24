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