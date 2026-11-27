"""Candidate ranker module providing backward-compatible interface to scorer.py."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from resume_screener.matching.scorer import (
    ScoringResult,
    rank_hybrid,
    validate_scoring_weights,
)


def compute_composite_score(
    tfidf_score: float,
    skill_score: float,
    experience_score: float,
    weights: Dict[str, float],
) -> float:
    """Calculate weighted composite score from individual signal scores."""
    w1, w2, w3 = validate_scoring_weights(weights)
    composite = (w1 * tfidf_score) + (w2 * skill_score) + (w3 * experience_score)
    return round(max(0.0, min(1.0, float(composite))), 4)
