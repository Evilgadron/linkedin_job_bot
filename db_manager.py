"""SQLite lead storage with connection-safe context management.

Fixes:
- Eliminates connection leaks via context manager pattern
- Adds WAL journal mode to prevent 'database is locked' under load
- Uses UNIQUE constraint instead of manual SELECT-then-INSERT
- Wraps all mutations in explicit transactions
"""

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Optional

DB_NAME = "leads_database.db"


@contextmanager
def get_connection(db_name: str = DB_NAME):
    """Yield a connection that auto-commits on success and always closes."""
    conn = sqlite3.connect(db_name, timeout=10)
    conn.execute("PRAGMA journal_mode=WAL")   # concurrent-read safe
    conn.execute("PRAGMA busy_timeout=5000")   # wait up to 5s on lock
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db() -> None:
    """Creates the leads table with a composite UNIQUE constraint for dedup."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS leads (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                date_found      TEXT    NOT NULL,
                target_role     TEXT    NOT NULL,
                recruiter_name  TEXT,
                recruiter_email TEXT    NOT NULL,
                generated_subject TEXT,
                generated_body  TEXT,
                raw_snippet     TEXT,
                post_url        TEXT,
                status          TEXT    DEFAULT 'New',
                UNIQUE(recruiter_email, target_role)
            )
        """)

        # Backwards-compat: add post_url if upgrading from old schema
        cursor.execute("PRAGMA table_info(leads)")
        existing_columns = {row[1] for row in cursor.fetchall()}
        if "post_url" not in existing_columns:
            cursor.execute("ALTER TABLE leads ADD COLUMN post_url TEXT")


def lead_exists(email: str, target_role: str) -> bool:
    """Check duplicate before heavy LLM work (fast pre-filter)."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM leads WHERE recruiter_email = ? AND target_role = ?",
            (email, target_role),
        )
        return cursor.fetchone() is not None


def insert_lead(
    target_role: str,
    name: str,
    email: str,
    subject: str,
    body: str,
    snippet: str,
    post_url: Optional[str] = None,
) -> bool:
    """Insert a lead; returns False on duplicate (UNIQUE constraint)."""
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO leads
                    (date_found, target_role, recruiter_name, recruiter_email,
                     generated_subject, generated_body, raw_snippet, post_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    datetime.now().strftime("%Y-%m-%d"),
                    target_role,
                    name,
                    email,
                    subject,
                    body,
                    snippet,
                    post_url,
                ),
            )
            return True
        except sqlite3.IntegrityError:
            return False  # duplicate (email, role) pair