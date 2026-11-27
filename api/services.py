"""Service layer orchestrating file extraction, preprocessing, scoring, explainability, and database storage.

Reuses core package functions from src/resume_screener/ without rewriting ML or parsing logic.
"""

from __future__ import annotations

import csv
import io
import os
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from fastapi import HTTPException, UploadFile, status

from api.repository import create_run, insert_results
from resume_screener.explain.explainer import build_explanation, compute_score_breakdown
from resume_screener.features.tfidf import rank_tfidf
from resume_screener.ingestion.exceptions import ResumeParseError
from resume_screener.ingestion.parser import extract_text
from resume_screener.matching.baseline import rank_keyword
from resume_screener.matching.scorer import rank_hybrid
from resume_screener.preprocessing.cleaner import preprocess_document
from resume_screener.utils.config_loader import load_yaml_config

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def validate_file_extension(filename: str) -> None:
    """Validate that filename has an approved document extension."""
    suffix = Path(filename).suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Unsupported file extension '{suffix}' for file '{filename}'. Allowed extensions: {sorted(list(ALLOWED_EXTENSIONS))}",
        )


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent path traversal attacks (e.g. ../../x)."""
    return os.path.basename(filename).strip()


async def save_upload_to_path(upload_file: UploadFile, destination: Path, max_bytes: int) -> int:
    """Save upload stream to disk enforcing maximum file size."""
    size = 0
    with open(destination, "wb") as f:
        while True:
            chunk = await upload_file.read(1024 * 64)
            if not chunk:
                break
            size += len(chunk)
            if size > max_bytes:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"File '{upload_file.filename}' exceeds maximum allowed size of {max_bytes // (1024 * 1024)} MB",
                )
            f.write(chunk)
    return size


async def process_screening_request(
    jd_text: Optional[str],
    jd_file: Optional[UploadFile],
    resumes: List[UploadFile],
    method: str,
    top_k: Optional[int],
    db_conn: Any,
    config: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Execute complete screening pipeline from multipart uploads to database persistence."""
    cfg = config or load_yaml_config("configs/config.yaml")
    max_mb = int(cfg.get("api", {}).get("max_file_size_mb", 10))
    max_bytes = max_mb * 1024 * 1024
    max_resumes = int(cfg.get("api", {}).get("max_resumes_per_request", 50))

    if not resumes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="No resume files were provided in request",
        )

    if len(resumes) > max_resumes:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"Uploaded {len(resumes)} resumes exceeds maximum limit of {max_resumes} per request",
        )

    # Validate all file extensions upfront
    for r_file in resumes:
        fname = r_file.filename or "unknown.txt"
        validate_file_extension(fname)

    if jd_file and jd_file.filename:
        validate_file_extension(jd_file.filename)

    with tempfile.TemporaryDirectory() as temp_dir:
        temp_path = Path(temp_dir)

        # 1. Resolve Job Description (Text or File)
        raw_jd_content = ""
        if jd_file and jd_file.filename:
            safe_jd_name = sanitize_filename(jd_file.filename)
            jd_dest = temp_path / safe_jd_name
            await save_upload_to_path(jd_file, jd_dest, max_bytes)
            try:
                raw_jd_content = extract_text(jd_dest)
            except Exception as e:
                raise HTTPException(
                    status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                    detail=f"Failed to extract text from JD file '{jd_file.filename}': {e}",
                )
        elif jd_text and jd_text.strip():
            raw_jd_content = jd_text.strip()
        else:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Either jd_text string or jd_file upload must be provided",
            )

        if not raw_jd_content.strip():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Job description text is empty after extraction",
            )

        clean_jd_content, _ = preprocess_document(raw_jd_content, config=cfg)

        # 2. Ingest and extract resume files
        raw_resumes: Dict[str, str] = {}
        clean_resumes: Dict[str, str] = {}
        failed_files: List[Dict[str, str]] = []

        used_filenames: Set[str] = set()
        for idx, r_file in enumerate(resumes, start=1):
            raw_name = sanitize_filename(r_file.filename or f"resume_{uuid.uuid4().hex[:8]}.txt")
            if raw_name in used_filenames:
                p = Path(raw_name)
                safe_name = f"{p.stem}_{idx}{p.suffix}"
            else:
                safe_name = raw_name
            used_filenames.add(safe_name)

            dest = temp_path / safe_name
            try:
                await save_upload_to_path(r_file, dest, max_bytes)
                extracted_raw = extract_text(dest)
                if not extracted_raw or not extracted_raw.strip():
                    failed_files.append(
                        {
                            "filename": safe_name,
                            "reason": "No extractable text found (empty or scanned image)",
                        }
                    )
                    continue
                raw_resumes[safe_name] = extracted_raw
                clean_txt, _ = preprocess_document(extracted_raw, config=cfg)
                clean_resumes[safe_name] = clean_txt
            except (ResumeParseError, ValueError, Exception) as exc:
                failed_files.append({"filename": safe_name, "reason": str(exc)})

        if not clean_resumes:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"No valid resumes could be extracted from {len(resumes)} uploaded files. Failures: {failed_files}",
            )

        # 3. Dispatch to Ranking Method
        method_lower = method.lower()
        if method_lower == "hybrid":
            ranked_results = rank_hybrid(
                jd_text=clean_jd_content,
                resumes=clean_resumes,
                config=cfg,
                raw_resumes=raw_resumes,
                raw_jd_text=raw_jd_content,
            )
        elif method_lower == "tfidf":
            raw_ranked = rank_tfidf(clean_jd_content, clean_resumes, config=cfg)
            # Wrap as compatible objects
            from resume_screener.matching.scorer import ScoringResult

            ranked_results = [
                ScoringResult(
                    resume_id=r["resume_id"],
                    final_score=r["score"],
                    tfidf_score=r["score"],
                    skill_score=0.0,
                    experience_score=0.0,
                    top_terms=r.get("top_terms", []),
                )
                for r in raw_ranked
            ]
        elif method_lower == "keyword":
            raw_ranked = rank_keyword(clean_jd_content, clean_resumes)
            from resume_screener.matching.scorer import ScoringResult

            ranked_results = [
                ScoringResult(
                    resume_id=r["resume_id"],
                    final_score=r["score"],
                    tfidf_score=0.0,
                    skill_score=0.0,
                    experience_score=0.0,
                )
                for r in raw_ranked
            ]
        else:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=f"Invalid ranking method '{method}'. Supported: 'hybrid', 'tfidf', 'keyword'",
            )

        # 4. Generate Explainability and Score Breakdowns
        scoring_weights = cfg.get("scoring", {}).get(
            "weights",
            {
                "w1_tfidf": 0.50,
                "w2_skills": 0.35,
                "w3_experience": 0.15,
            },
        )
        run_id = f"run_{uuid.uuid4().hex[:12]}"
        created_at = datetime.now(timezone.utc).isoformat()

        structured_results: List[Dict[str, Any]] = []
        for rank_idx, cand in enumerate(ranked_results, 1):
            expl = cand.explanation or build_explanation(cand, config=cfg)
            breakdown = compute_score_breakdown(cand, weights=scoring_weights)
            structured_results.append(
                {
                    "rank": rank_idx,
                    "resume_id": cand.resume_id,
                    "final_score": cand.final_score,
                    "tfidf_score": cand.tfidf_score,
                    "skill_score": cand.skill_score,
                    "experience_score": cand.experience_score,
                    "matched_skills": cand.matched_skills,
                    "missing_skills": cand.missing_skills,
                    "resume_years": cand.resume_years,
                    "top_terms": cand.top_terms,
                    "explanation": expl,
                    "score_breakdown": breakdown,
                }
            )

        # Slice to top_k if specified
        final_results = structured_results[:top_k] if top_k and top_k > 0 else structured_results

        # 5. Persist run and results to SQLite
        create_run(
            conn=db_conn,
            run_id=run_id,
            created_at=created_at,
            method=method_lower,
            jd_text=raw_jd_content[:2000],  # truncated summary of JD text for audit
            weights=scoring_weights,
            n_resumes=len(clean_resumes),
        )
        insert_results(conn=db_conn, run_id=run_id, results=structured_results)

        return {
            "run_id": run_id,
            "created_at": created_at,
            "method": method_lower,
            "top_k": top_k,
            "total_resumes": len(clean_resumes),
            "failed_files": failed_files,
            "results": final_results,
        }


def generate_run_csv_export(run_meta: Dict[str, Any], results: List[Dict[str, Any]]) -> str:
    """Generate RFC 4180 compliant CSV string for a screening run."""
    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(
        [
            "rank",
            "resume_id",
            "final_score",
            "tfidf_score",
            "skill_score",
            "experience_score",
            "resume_years",
            "matched_skills",
            "missing_skills",
            "top_terms",
            "explanation",
        ]
    )

    for r in results:
        writer.writerow(
            [
                r["rank"],
                r["resume_id"],
                r["final_score"],
                r["tfidf_score"],
                r["skill_score"],
                r["experience_score"],
                r["resume_years"],
                "; ".join(r.get("matched_skills", [])),
                "; ".join(r.get("missing_skills", [])),
                "; ".join(r.get("top_terms", [])),
                r.get("explanation", ""),
            ]
        )

    return output.getvalue()
