"""Unit tests for hybrid candidate scorer, weight validation, and explanation formatting."""

import pytest

from resume_screener.explain.explainer import build_explanation
from resume_screener.matching.scorer import (
    ScoringResult,
    rank_hybrid,
    score_resume,
    validate_scoring_weights,
)


def test_validate_scoring_weights() -> None:
    """Verify that scoring weights must sum to 1.0 and raise ValueError otherwise."""
    valid_weights = {"w1_tfidf": 0.50, "w2_skills": 0.35, "w3_experience": 0.15}
    w1, w2, w3 = validate_scoring_weights(valid_weights)
    assert (w1, w2, w3) == (0.50, 0.35, 0.15)

    invalid_weights = {"w1_tfidf": 0.50, "w2_skills": 0.50, "w3_experience": 0.50}
    with pytest.raises(ValueError, match="Scoring weights must sum to 1.0"):
        validate_scoring_weights(invalid_weights)


def test_score_resume_structure_and_bounds() -> None:
    """Verify score_resume outputs a well-structured ScoringResult within bounds [0.0, 1.0]."""
    weights = {"w1_tfidf": 0.50, "w2_skills": 0.35, "w3_experience": 0.15}
    clean_text = "Experienced python developer with scikit-learn and sql."
    raw_text = "Senior Developer with 4 years experience in Python, SQL, and Scikit-Learn."

    res = score_resume(
        resume_id="cand_01",
        clean_resume_text=clean_text,
        raw_resume_text=raw_text,
        tfidf_score=0.85,
        top_terms=["python", "scikit-learn", "sql"],
        jd_required_skills={"python", "sql", "scikit-learn"},
        jd_preferred_skills={"docker"},
        required_years=3.0,
        weights=weights,
    )

    assert isinstance(res, ScoringResult)
    assert res.resume_id == "cand_01"
    assert 0.0 <= res.final_score <= 1.0
    assert 0.0 <= res.tfidf_score <= 1.0
    assert 0.0 <= res.skill_score <= 1.0
    assert 0.0 <= res.experience_score <= 1.0
    assert res.resume_years == 4.0
    assert res.required_years == 3.0
    assert "python" in res.matched_skills
    assert "scikit-learn" in res.matched_skills
    assert "docker" in res.missing_skills
    assert len(res.explanation) > 0


def test_rank_hybrid_ordering_synthetic_profiles() -> None:
    """Verify rank_hybrid correctly orders strong, partial, and weak candidates."""
    jd_text = (
        "Required Skills: python, scikit-learn, sql, machine learning. "
        "Preferred Skills: docker. "
        "Minimum 3+ years experience required."
    )

    clean_resumes = {
        "senior_match": "python scikit-learn sql machine learning docker data pipeline",
        "junior_partial": "python sql basic database queries",
        "unrelated_fresher": "sales marketing customer outreach communication",
    }

    raw_resumes = {
        "senior_match": "Senior Data Scientist with 5 years experience in Python, Scikit-Learn, SQL, and Machine Learning.",
        "junior_partial": "Junior Developer with 1 year experience in Python and SQL.",
        "unrelated_fresher": "Recent Graduate with 0 years experience looking for sales roles.",
    }

    rankings = rank_hybrid(
        jd_text=jd_text,
        resumes=clean_resumes,
        raw_resumes=raw_resumes,
        raw_jd_text=jd_text,
    )

    assert len(rankings) == 3
    # Check strict descending order
    assert rankings[0].resume_id == "senior_match"
    assert rankings[1].resume_id == "junior_partial"
    assert rankings[2].resume_id == "unrelated_fresher"

    assert rankings[0].final_score > rankings[1].final_score
    assert rankings[1].final_score > rankings[2].final_score


def test_build_explanation_template() -> None:
    """Verify plain-English explanation structure."""
    result = ScoringResult(
        resume_id="test_cand",
        final_score=0.78,
        tfidf_score=0.82,
        skill_score=0.75,
        experience_score=1.0,
        matched_skills=["python", "sql", "scikit-learn"],
        missing_skills=["docker", "kubernetes"],
        resume_years=5.0,
        required_years=3.0,
        top_terms=["python", "scikit-learn"],
    )

    explanation = build_explanation(result)
    assert "Strong match:" in explanation
    assert "covers 3/5 required skills" in explanation
    assert "missing docker, kubernetes" in explanation
    assert "5.0 years vs 3.0 required" in explanation
