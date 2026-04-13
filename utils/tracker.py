"""
SQLite-based job application tracker.
Tracks every job found and every application attempt with full details.
"""
import sqlite3
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager

from config import DB_PATH
from scrapers.base import JobListing


@contextmanager
def _db():
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Create tables if they don't exist."""
    with _db() as conn:
        conn.executescript("""
            CREATE TABLE IF NOT EXISTS jobs (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                platform    TEXT NOT NULL,
                job_id      TEXT NOT NULL,
                title       TEXT,
                company     TEXT,
                location    TEXT,
                url         TEXT,
                salary      TEXT,
                remote      INTEGER DEFAULT 0,
                easy_apply  INTEGER DEFAULT 0,
                description TEXT,
                found_at    TEXT DEFAULT (datetime('now')),
                UNIQUE(platform, job_id)
            );

            CREATE TABLE IF NOT EXISTS applications (
                id                  INTEGER PRIMARY KEY AUTOINCREMENT,
                platform            TEXT NOT NULL,
                job_id              TEXT NOT NULL,
                job_title           TEXT,
                company             TEXT,
                applied_at          TEXT DEFAULT (datetime('now')),
                status              TEXT DEFAULT 'applied',
                resume_used         TEXT,
                tailored_resume     TEXT,
                notes               TEXT
            );

            CREATE TABLE IF NOT EXISTS sessions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                started_at  TEXT DEFAULT (datetime('now')),
                ended_at    TEXT,
                jobs_found  INTEGER DEFAULT 0,
                applied     INTEGER DEFAULT 0,
                failed      INTEGER DEFAULT 0,
                platforms   TEXT
            );
        """)


def save_job(job: JobListing):
    """Save or update a job listing."""
    with _db() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO jobs
                (platform, job_id, title, company, location, url, salary, remote, easy_apply, description)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            job.platform, job.job_id, job.title, job.company,
            job.location, job.url, job.salary,
            1 if job.remote else 0, 1 if job.easy_apply else 0,
            job.description[:5000] if job.description else "",
        ))


def already_applied(platform: str, job_id: str) -> bool:
    """Check if we've already applied to this job."""
    with _db() as conn:
        row = conn.execute(
            "SELECT id FROM applications WHERE platform=? AND job_id=?",
            (platform, job_id)
        ).fetchone()
        return row is not None


def record_application(
    job: JobListing,
    status: str,
    resume_used: str = "",
    tailored_resume: str = "",
    notes: str = "",
):
    """Record an application attempt."""
    with _db() as conn:
        conn.execute("""
            INSERT INTO applications
                (platform, job_id, job_title, company, status, resume_used, tailored_resume, notes)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            job.platform, job.job_id, job.title, job.company,
            status, resume_used, tailored_resume, notes
        ))


def get_stats() -> dict:
    """Get overall stats."""
    with _db() as conn:
        total_jobs = conn.execute("SELECT COUNT(*) FROM jobs").fetchone()[0]
        total_applied = conn.execute("SELECT COUNT(*) FROM applications WHERE status='applied'").fetchone()[0]
        total_failed = conn.execute("SELECT COUNT(*) FROM applications WHERE status='failed'").fetchone()[0]
        by_platform = conn.execute("""
            SELECT platform, COUNT(*) as cnt
            FROM applications WHERE status='applied'
            GROUP BY platform
        """).fetchall()
        recent = conn.execute("""
            SELECT job_title, company, platform, applied_at
            FROM applications ORDER BY applied_at DESC LIMIT 10
        """).fetchall()

    return {
        "total_jobs_found": total_jobs,
        "total_applied": total_applied,
        "total_failed": total_failed,
        "by_platform": {row["platform"]: row["cnt"] for row in by_platform},
        "recent_applications": [dict(r) for r in recent],
    }


def get_all_applications(limit: int = 100) -> list[dict]:
    """Get all recorded applications."""
    with _db() as conn:
        rows = conn.execute("""
            SELECT * FROM applications ORDER BY applied_at DESC LIMIT ?
        """, (limit,)).fetchall()
    return [dict(r) for r in rows]
