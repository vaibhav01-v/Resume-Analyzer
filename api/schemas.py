"""Pydantic request and response schemas for resume screening API."""

from __future__ import annotations

from typing import Dict, List, Optional

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str = "ok"
    version: str = "0.1.0"


class ScoreBreakdown(BaseModel):
    """Weighted contribution breakdown for stacked bar visualization."""

    tfidf_contribution: float
    skill_contribution: float
    experience_contribution: float
    total_score: float


class CandidateResultResponse(BaseModel):
    """Ranked candidate screening output model."""

    rank: int
    resume_id: str
    final_score: float
    tfidf_score: float
    skill_score: float
    experience_score: float
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    resume_years: float = 0.0
    top_terms: List[str] = Field(default_factory=list)
    explanation: str = ""
    score_breakdown: Optional[ScoreBreakdown] = None


class FailedFileResponse(BaseModel):
    """Details of a candidate file skipped during processing."""

    filename: str
    reason: str


class RankResponse(BaseModel):
    """Full response for POST /rank screening execution."""

    run_id: str
    created_at: str
    method: str
    top_k: Optional[int] = None
    total_resumes: int
    failed_files: List[FailedFileResponse] = Field(default_factory=list)
    results: List[CandidateResultResponse] = Field(default_factory=list)


class RunSummaryResponse(BaseModel):
    """Historical run summary item for GET /runs."""

    id: str
    created_at: str
    method: str
    n_resumes: int


class RunDetailResponse(BaseModel):
    """Full detail of a past screening run for GET /runs/{run_id}."""

    id: str
    created_at: str
    method: str
    jd_text: str
    weights: Dict[str, float]
    n_resumes: int
    results: List[CandidateResultResponse]
