"""Data repository confining all SQL queries for runs and candidate screening results."""

from __future__ import annotations

import json
import sqlite3
from typing import Any, Dict, List, Optional


def create_run(
    conn: sqlite3.Connection,
    run_id: str,
    created_at: str,
    method: str,
    jd_text: str,
    weights: Dict[str, float],
    n_resumes: int,
) -> None:
    """Insert a new screening run record into the database using parameterized SQL."""
    weights_str = json.dumps(weights)
    query = """
    INSERT INTO runs (id, created_at, method, jd_text, weights_json, n_resumes)
    VALUES (?, ?, ?, ?, ?, ?);
    """
    with conn:
        conn.execute(query, (run_id, created_at, method, jd_text, weights_str, n_resumes))


def insert_results(
    conn: sqlite3.Connection,
    run_id: str,
    results: List[Dict[str, Any]],
) -> None:
    """Batch insert candidate screening results for a run using parameterized SQL."""
    query = """
    INSERT INTO results (
        run_id, resume_id, rank, final_score, tfidf_score, skill_score,
        experience_score, matched_skills_json, missing_skills_json,
        resume_years, top_terms_json, explanation, score_breakdown_json
    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
    """
    rows = []
    for r in results:
        rows.append(
            (
                run_id,
                r["resume_id"],
                int(r["rank"]),
                float(r["final_score"]),
                float(r["tfidf_score"]),
                float(r["skill_score"]),
                float(r["experience_score"]),
                json.dumps(r.get("matched_skills", [])),
                json.dumps(r.get("missing_skills", [])),
                float(r.get("resume_years", r.get("candidate_years", 0.0))),
                json.dumps(r.get("top_terms", [])),
                r.get("explanation", ""),
                json.dumps(r.get("score_breakdown", {})),
            )
        )

    with conn:
        conn.executemany(query, rows)


def get_all_runs(conn: sqlite3.Connection) -> List[Dict[str, Any]]:
    """Retrieve all past screening runs ordered chronologically descending."""
    query = """
    SELECT id, created_at, method, n_resumes
    FROM runs
    ORDER BY created_at DESC;
    """
    cursor = conn.execute(query)
    rows = cursor.fetchall()
    return [
        {
            "id": row["id"],
            "created_at": row["created_at"],
            "method": row["method"],
            "n_resumes": row["n_resumes"],
        }
        for row in rows
    ]


def get_run_by_id(conn: sqlite3.Connection, run_id: str) -> Optional[Dict[str, Any]]:
    """Retrieve metadata for a specific screening run."""
    query = """
    SELECT id, created_at, method, jd_text, weights_json, n_resumes
    FROM runs
    WHERE id = ?;
    """
    cursor = conn.execute(query, (run_id,))
    row = cursor.fetchone()
    if not row:
        return None

    return {
        "id": row["id"],
        "created_at": row["created_at"],
        "method": row["method"],
        "jd_text": row["jd_text"],
        "weights": json.loads(row["weights_json"]),
        "n_resumes": row["n_resumes"],
    }


def get_results_by_run_id(conn: sqlite3.Connection, run_id: str) -> List[Dict[str, Any]]:
    """Retrieve ranked candidate results for a specific screening run."""
    query = """
    SELECT
        resume_id, rank, final_score, tfidf_score, skill_score,
        experience_score, matched_skills_json, missing_skills_json,
        resume_years, top_terms_json, explanation, score_breakdown_json
    FROM results
    WHERE run_id = ?
    ORDER BY rank ASC;
    """
    cursor = conn.execute(query, (run_id,))
    rows = cursor.fetchall()
    results = []
    for row in rows:
        results.append(
            {
                "rank": row["rank"],
                "resume_id": row["resume_id"],
                "final_score": row["final_score"],
                "tfidf_score": row["tfidf_score"],
                "skill_score": row["skill_score"],
                "experience_score": row["experience_score"],
                "matched_skills": json.loads(row["matched_skills_json"]),
                "missing_skills": json.loads(row["missing_skills_json"]),
                "resume_years": row["resume_years"],
                "top_terms": json.loads(row["top_terms_json"]),
                "explanation": row["explanation"],
                "score_breakdown": json.loads(row["score_breakdown_json"]),
            }
        )
    return results
