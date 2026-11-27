"""Screening routes for candidate ranking, run history, and CSV exports."""

from __future__ import annotations

import sqlite3
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile, status
from fastapi.responses import PlainTextResponse

from api.db import get_db
from api.repository import get_all_runs, get_results_by_run_id, get_run_by_id
from api.schemas import RankResponse, RunDetailResponse, RunSummaryResponse
from api.services import generate_run_csv_export, process_screening_request

router = APIRouter(tags=["Screening"])


@router.post("/rank", response_model=RankResponse)
async def rank_resumes(
    jd_text: Optional[str] = Form(None),
    jd_file: Optional[UploadFile] = File(None),
    resumes: List[UploadFile] = File(...),
    method: str = Form("hybrid"),
    top_k: Optional[int] = Form(None),
    db: sqlite3.Connection = Depends(get_db),
) -> Dict[str, Any]:
    """Execute candidate screening pipeline against uploaded resumes and a job description.

    Accepts:
    - `jd_text` (string) OR `jd_file` (.txt, .pdf, .docx upload)
    - `resumes`: list of uploaded files (.pdf, .docx, .txt)
    - `method`: "hybrid" (default) | "tfidf" | "keyword"
    - `top_k`: optional integer cut-off

    Returns:
    - Structured ranked list with explainability breakdown and skipped files log.
    """
    return await process_screening_request(
        jd_text=jd_text,
        jd_file=jd_file,
        resumes=resumes,
        method=method,
        top_k=top_k,
        db_conn=db,
    )


@router.get("/runs", response_model=List[RunSummaryResponse])
def list_runs(db: sqlite3.Connection = Depends(get_db)) -> List[Dict[str, Any]]:
    """Retrieve list of all historical candidate screening runs."""
    return get_all_runs(db)


@router.get("/runs/{run_id}", response_model=RunDetailResponse)
def get_run_details(run_id: str, db: sqlite3.Connection = Depends(get_db)) -> Dict[str, Any]:
    """Retrieve full candidate ranking details and explanations for a past screening run."""
    run_meta = get_run_by_id(db, run_id)
    if not run_meta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Screening run '{run_id}' not found",
        )

    results = get_results_by_run_id(db, run_id)
    return {
        **run_meta,
        "results": results,
    }


@router.get("/runs/{run_id}/export")
def export_run_csv(run_id: str, db: sqlite3.Connection = Depends(get_db)) -> Response:
    """Download CSV export of the ranked results table for a specific screening run."""
    run_meta = get_run_by_id(db, run_id)
    if not run_meta:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Screening run '{run_id}' not found",
        )

    results = get_results_by_run_id(db, run_id)
    csv_content = generate_run_csv_export(run_meta, results)

    headers = {
        "Content-Disposition": f'attachment; filename="ranking_{run_id}.csv"',
        "Content-Type": "text/csv; charset=utf-8",
    }
    return Response(content=csv_content, media_type="text/csv", headers=headers)
