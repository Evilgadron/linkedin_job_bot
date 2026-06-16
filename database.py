import sqlite3
from datetime import datetime
from config import DB_NAME

def init_db():
    """Creates the tracking table if it doesn't exist yet."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS applied_jobs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_url TEXT UNIQUE,
            recruiter_email TEXT,
            applied_date TEXT,
            status TEXT
        )
    ''')
    conn.commit()
    conn.close()

def has_already_applied(post_url):
    """Returns True if the URL has already been processed."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM applied_jobs WHERE post_url = ?", (post_url,))
    result = cursor.fetchone()
    conn.close()
    return result is not None

def log_application(post_url, recruiter_email, status="SUCCESS"):
    """Logs a new application. Returns False if it's a duplicate violation."""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()
    try:
        cursor.execute('''
            INSERT INTO applied_jobs (post_url, recruiter_email, applied_date, status)
            VALUES (?, ?, ?, ?)
        ''', (post_url, recruiter_email, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), status))
        conn.commit()
        return True
    except sqlite3.IntegrityError:
        return False  # Triggered because post_url must be UNIQUE
    finally:
        conn.close()