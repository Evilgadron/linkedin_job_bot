"""SQLite lead storage with connection-safe context management.

The database stores:
- Campaign Role: the role you searched for and want the dashboard to show
- Detected Role: the classifier's best guess from the post text
- Candidate Name: the name used in the outbound email signature
"""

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
    """Create the leads and job tracking tables with forward-compatible columns."""
    with get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS leads (
                id                INTEGER PRIMARY KEY AUTOINCREMENT,
                date_found        TEXT    NOT NULL,
                target_role       TEXT    NOT NULL,
                detected_role     TEXT,
                recruiter_name    TEXT,
                recruiter_email   TEXT    NOT NULL,
                generated_subject TEXT,
                generated_body    TEXT,
                raw_snippet       TEXT,
                post_url          TEXT,
                status            TEXT    DEFAULT 'New',
                UNIQUE(recruiter_email, target_role)
            )
            """
        )

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS job_logs (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                date_fetched    TEXT    NOT NULL,
                target_category TEXT    NOT NULL,
                recruiter_name  TEXT,
                post_url        TEXT    NOT NULL,
                status          TEXT    NOT NULL,
                UNIQUE(post_url, target_category) ON CONFLICT REPLACE
            )
            """
        )

        _ensure_column(cursor, "leads", "detected_role", "TEXT")
        _ensure_column(cursor, "leads", "post_url", "TEXT")


def lead_exists(email: str, target_role: str) -> bool:
    """Check for duplicates before heavy LLM work."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT 1 FROM leads WHERE recruiter_email = ? AND target_role = ?",
            (email, target_role),
        )
        return cursor.fetchone() is not None


def log_fetched_job(target_category: str, recruiter_name: Optional[str], post_url: str, status: str) -> None:
    """Record the intermediate filtering step of any scraped post."""
    with get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO job_logs (date_fetched, target_category, recruiter_name, post_url, status)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                target_category,
                recruiter_name,
                post_url,
                status,
            ),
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
) -> bool:
    """Insert a lead; returns False on duplicate."""
    with get_connection() as conn:
        cursor = conn.cursor()
        try:
            cursor.execute(
                """
                INSERT INTO leads
                    (date_found, target_role, detected_role, recruiter_name, recruiter_email,
                     generated_subject, generated_body, raw_snippet, post_url)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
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
                ),
            )
            return True
        except sqlite3.IntegrityError:
            return False
