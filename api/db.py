"""SQLite database initialization, connection management, and table schemas."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional, Union

from resume_screener.utils.config_loader import load_yaml_config

DEFAULT_DB_PATH = "data/screening.db"


def get_db_path(config_path: str = "configs/config.yaml") -> str:
    """Retrieve database path from configuration file with default fallback."""
    try:
        cfg = load_yaml_config(config_path)
        return str(cfg.get("paths", {}).get("database_path", DEFAULT_DB_PATH))
    except Exception:
        return DEFAULT_DB_PATH


def get_connection(db_path: Optional[Union[str, Path]] = None) -> sqlite3.Connection:
    """Create and configure a SQLite connection with row factory and integrity pragmas.

    Args:
        db_path: Path to SQLite database file, or ':memory:'. Defaults to configured path.

    Returns:
        Configured sqlite3.Connection instance.
    """
    path_str = str(db_path) if db_path is not None else get_db_path()

    if path_str != ":memory:":
        Path(path_str).parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(path_str, check_same_thread=False)
    conn.row_factory = sqlite3.Row

    # Performance and data integrity pragmas
    conn.execute("PRAGMA foreign_keys = ON;")
    if path_str != ":memory:":
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")

    return conn


def get_db():
    """FastAPI dependency yielding a thread-safe database connection."""
    conn = get_connection()
    try:
        yield conn
    finally:
        conn.close()


def init_db(
    conn: Optional[Union[sqlite3.Connection, str, Path]] = None,
    db_path: Optional[Union[str, Path]] = None,
) -> None:
    """Initialize relational database tables if they do not exist.

    Tables:
    - runs: metadata on each screening run (run_id, timestamp, method, JD text, weights, resume count).
    - results: individual candidate rankings and explainability metadata.
      Privacy rule: Stores only numerical scores and technical skill tags; zero PII or raw resumes.
    """
    should_close = False
    if conn is None:
        active_conn = get_connection(db_path)
        should_close = True
    elif isinstance(conn, (str, Path)):
        active_conn = get_connection(conn)
        should_close = True
    else:
        active_conn = conn

    try:
        with active_conn:
            active_conn.execute("""
            CREATE TABLE IF NOT EXISTS runs (
                id TEXT PRIMARY KEY,
                created_at TEXT NOT NULL,
                method TEXT NOT NULL,
                jd_text TEXT NOT NULL,
                weights_json TEXT NOT NULL,
                n_resumes INTEGER NOT NULL
            );
            """)

            active_conn.execute("""
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                run_id TEXT NOT NULL,
                resume_id TEXT NOT NULL,
                rank INTEGER NOT NULL,
                final_score REAL NOT NULL,
                tfidf_score REAL NOT NULL,
                skill_score REAL NOT NULL,
                experience_score REAL NOT NULL,
                matched_skills_json TEXT NOT NULL,
                missing_skills_json TEXT NOT NULL,
                resume_years REAL NOT NULL,
                top_terms_json TEXT NOT NULL,
                explanation TEXT NOT NULL,
                score_breakdown_json TEXT NOT NULL,
                FOREIGN KEY(run_id) REFERENCES runs(id) ON DELETE CASCADE
            );
            """)

            active_conn.execute("CREATE INDEX IF NOT EXISTS idx_results_run_id ON results(run_id);")
            active_conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_runs_created_at ON runs(created_at);"
            )
    finally:
        if should_close and active_conn:
            active_conn.close()
