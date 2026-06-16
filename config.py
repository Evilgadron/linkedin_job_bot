import os
import sys

from dotenv import load_dotenv
load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
LI_AT_COOKIE = os.getenv("LI_AT_COOKIE")
# Global Limits
MAX_EMAILS_PER_DAY = 20
DB_NAME = "tracking.db"
RESUME_DIR = "resumes"

# Keyword-to-Resume Mapping Layout
RESUME_MAPPING = {
    "backend": os.path.join(RESUME_DIR, "java_backend_resume.pdf"),
    "fullstack": os.path.join(RESUME_DIR, "java_fullstack_resume.pdf"),
    "default": os.path.join(RESUME_DIR, "java_default_resume.pdf")
} 

# LinkedIn search URL for Posts + "Java Developer" + "Contract" + Past 24 Hours
SEARCH_URL = "https://www.linkedin.com/search/results/content/?datePosted=%22past-24h%22&keywords=%22Java%20Developer%22%20AND%20%22contract%22"

# Your Professional Profile (The AI will use this to sell your skills)
CANDIDATE_PROFILE = """
- Role: Senior Java Developer
- Experience: 5+ years of robust enterprise experience
- Core Tech Stack: Java, Spring Boot, Microservices, REST APIs, SQL
- Secondary Tech Stack: Unix Shell Scripting, Docker, AWS clouds
- Availability: Immediate joiner (within 0-7 days)
- Engagement Model: Looking specifically for C2C / Contract positions
- Communication style: Professional, concise, directly addressing technical problems.
"""

# Your Real Name (to replace '[Your Name]' in the generated emails)
YOUR_NAME = " YOUR_NAMWE "  # Replace with your actual name, e.g., "John Doe"

# Email Server Credentials
SENDER_EMAIL = "your_email@gmail.com"  # Replace with your email
SENDER_PASSWORD = "xxxx xxxx xxxx xxxx"     # YOUR 16-DIGIT APP PASSWORD (See Step 4 below)

# SMTP Server Configurations (Defaults below are for Gmail)
SMTP_SERVER = "smtp.gmail.com"
SMTP_PORT = 587

# Absolute Path to your PDF Resume on your PC
RESUME_PATH = r"C:\Users\samit\OneDrive\Desktop\linkedin_job_bot\linkedin_job_bot\resumes\java_backend_resume.pdf"