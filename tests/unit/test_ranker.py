"""Unit tests for composite scoring and hybrid ranking."""

import pytest
from resume_screener.matching.ranker import compute_composite_score, rank_hybrid


def test_compute_composite_score_valid() -> None:
    """Verify composite scoring formula with default weights (0.4, 0.4, 0.2)."""
    weights = {"w1_tfidf": 0.40, "w2_skills": 0.40, "w3_experience": 0.20}

    # 0.4 * 0.8 + 0.4 * 0.5 + 0.2 * 1.0 = 0.32 + 0.20 + 0.20 = 0.72
    score = compute_composite_score(
        tfidf_score=0.80,
        skill_score=0.50,
        experience_score=1.00,
        weights=weights,
    )
    assert score == 0.72


def test_composite_score_invalid_weights_raises_error() -> None:
    """Verify that weights not summing to 1.0 raise ValueError."""
    invalid_weights = {"w1_tfidf": 0.50, "w2_skills": 0.50, "w3_experience": 0.50}
    with pytest.raises(ValueError):
        compute_composite_score(0.5, 0.5, 0.5, invalid_weights)


def test_rank_hybrid_ordering_and_fields() -> None:
    """Verify hybrid ranking outputs complete explanation fields and sorted results."""
    jd_text = (
        "Required Skills: python, scikit-learn, sql, machine learning. "
        "Minimum 3+ years experience required."
    )
    resumes = {
        # Senior candidate: 6 yrs, all skills, high TF-IDF
        "cand_senior": (
            "Senior Data Scientist with 6 years experience. "
            "Skilled in python, scikit-learn, sql, machine learning, and statistics."
        ),
        # Junior candidate: 1 yr, some skills
        "cand_junior": (
            "Junior developer with 1 year experience in python and sql."
        ),
        # Fresher: 0 yrs, some skills
        "cand_fresher": (
            "Recent graduate with 0 years industry tenure. Knowledge of python and machine learning."
        ),
    }

    rankings = rank_hybrid(jd_text, resumes)

    assert len(rankings) == 3
    # Senior should rank #1 due to full skills + full experience
    assert rankings[0]["resume_id"] == "cand_senior"
    assert rankings[0]["final_score"] > rankings[1]["final_score"]

    # Verify presence of explanation fields
    for r in rankings:
        assert "final_score" in r
        assert "tfidf_score" in r
        assert "skill_score" in r
        assert "experience_score" in r
        assert "candidate_years" in r
        assert "matched_skills" in r
        assert "missing_skills" in r
        assert "explanation" in r
        assert 0.0 <= r["final_score"] <= 1.0
