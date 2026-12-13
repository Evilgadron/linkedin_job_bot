"""SQLite lead storage with connection-safe context management."""

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Optional

DB_NAME = "leads_database.db"

def _column_exists(cursor: sqlite3.Cursor, table: str, column: str) -> bool:
    cursor.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cursor.fetchall())

def _ensure_column(cursor: sqlite3.Cursor, table: str, column: str, ddl: str) -> None:
    if not _column_exists(cursor, table, column):
        cursor.execute(f"ALTER TABLE {table} ADD COLUMN {column} {ddl}")

@contextmanager
def get_connection(db_name: str = DB_NAME):
    """Yield a connection that auto-commits on success and always closes."""
    conn = sqlite3.connect(db_name, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()

def init_db() -> None:
    """Creates the leads table and ensures the required columns exist."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                date_found      TEXT    NOT NULL,
                target_role     TEXT    NOT NULL,
                detected_role   TEXT,
                recruiter_name  TEXT,
                recruiter_email TEXT    NOT NULL,
                generated_subject TEXT,
                generated_body  TEXT,
                raw_snippet     TEXT,
                UNIQUE(recruiter_email, target_role)
            )
        """)
        # Ensure our new columns exist for existing databases
        _ensure_column(cursor, "leads", "post_url", "TEXT")
        _ensure_column(cursor, "leads", "resume_path", "TEXT")
        
        # --- NEW CRM / DRIP CAMPAIGN COLUMNS ---
        _ensure_column(cursor, "leads", "status", "TEXT DEFAULT 'New'")
        _ensure_column(cursor, "leads", "last_contact_date", "TEXT")
        _ensure_column(cursor, "leads", "follow_up_count", "INTEGER DEFAULT 0")

def lead_exists(email: str, target_role: str) -> bool:
    """Check duplicate before heavy LLM work (fast pre-filter)."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM leads WHERE recruiter_email = ? AND target_role = ?",
            (email, target_role),
        )
        return cursor.fetchone() is not None

def log_fetched_job(target_category: str, recruiter_name: str, post_url: str, status: str) -> None:
    """Optional logging table for analytics tracking."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS job_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date_fetched TEXT,
                target_category TEXT,
                recruiter_name TEXT,
                post_url TEXT,
                status TEXT
            )
        """)
        cursor.execute(
            """
            INSERT INTO job_logs (date_fetched, target_category, recruiter_name, post_url, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (datetime.now().strftime("%Y-%m-%d %H:%M:%S"), target_category, recruiter_name, post_url, status)
        )

def insert_lead(
    target_role: str,
    name: str,
    email: str,
    subject: str,
    body: str,
    snippet: str,
    post_url: Optional[str] = None,
    detected_role: Optional[str] = None,
    resume_path: Optional[str] = None,
) -> bool:
    """Insert a lead; returns False on duplicate."""
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            cursor.execute(
                """
                INSERT INTO leads
                    (date_found, target_role, detected_role, recruiter_name, recruiter_email,
                     generated_subject, generated_body, raw_snippet, post_url, resume_path, 
                     status, last_contact_date, follow_up_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now().strftime("%Y-%m-%d"),
                    target_role,
                    detected_role,
                    name,
                    email,
                    subject,
                    body,
                    snippet,
                    post_url,
                    resume_path,
                    "New",          # Newly discovered lead, not yet emailed
                    None,            # No contact timestamp until email is sent
                    0               # 0 follow-ups sent so far
                ),
            )
            return True
        except sqlite3.IntegrityError:
            return False

# ==============================================================================
# NEW CRM & DRIP CAMPAIGN FUNCTIONS
# ==============================================================================

def get_leads_for_followup(days_threshold: int = 3) -> list[dict]:
    """Fetches leads that are due for a follow-up email."""
    with get_connection() as conn:
        cursor = conn.cursor()
        
        # We want people who are still in the active funnel, but haven't hit the max follow-ups (2)
        query = """
            SELECT id, recruiter_name, recruiter_email, target_role, last_contact_date, follow_up_count 
            FROM leads 
            WHERE status IN ('Emailed', 'Followed Up 1') 
            AND follow_up_count < 2
            AND last_contact_date IS NOT NULL
        """
        cursor.execute(query)
        rows = cursor.fetchall()
        
    follow_up_list = []
    from datetime import datetime # Ensure datetime is available
    current_time = datetime.now()
    
    for row in rows:
        lead_id, name, email, role, last_contact, count = row
        
        # Protect against empty dates just in case
        if not last_contact:
            continue
            
        try:
            last_date_obj = datetime.strptime(last_contact, "%Y-%m-%d %H:%M:%S")
            days_since_contact = (current_time - last_date_obj).days
            
            # If enough days have passed, add them to the queue
            if days_since_contact >= days_threshold:
                follow_up_list.append({
                    "id": lead_id,
                    "Name": name,
                    "Email": email,
                    "Target Role": role,
                    "Follow_Up_Count": count
                })
        except ValueError:
            pass # Skip if date format is corrupted
            
    return follow_up_list

def update_crm_status(email: str, new_status: str, increment_followup: bool = False) -> None:
    """Updates a lead's status when they reply or when a follow-up is triggered."""
    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    with get_connection() as conn:
        cursor = conn.cursor()
        
        if increment_followup:
            query = """
                UPDATE leads 
                SET status = ?, last_contact_date = ?, follow_up_count = follow_up_count + 1 
                WHERE recruiter_email = ?
            """
            cursor.execute(query, (new_status, current_time, email))
        else:
            query = "UPDATE leads SET status = ?, last_contact_date = ? WHERE recruiter_email = ?"
            cursor.execute(query, (new_status, current_time, email))