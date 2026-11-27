"""Unit tests for the naive keyword-count baseline ranker."""

from resume_screener.matching.baseline import (
    extract_unique_terms,
    rank_keyword,
    score_keyword_overlap,
)


JD_FIXTURE = "python machine learning sql docker git"

RESUMES_FIXTURE = {
    # Relevant: Matches 4/6 keywords
    "res_relevant": "senior engineer with python machine learning sql docker",
    # Partial: Matches 2/6 keywords
    "res_partial": "software developer with python and git",
    # Irrelevant: Matches 0/6 keywords
    "res_irrelevant": "marketing specialist managing google ads and seo campaigns",
}


def test_keyword_ranking_order() -> None:
    """Verify naive keyword baseline ranks relevant > partial > irrelevant."""
    rankings = rank_keyword(JD_FIXTURE, RESUMES_FIXTURE)

    order = [r["resume_id"] for r in rankings]
    assert order == ["res_relevant", "res_partial", "res_irrelevant"]


def test_keyword_scores_bounded_and_descending() -> None:
    """Verify keyword overlap scores are in [0.0, 1.0] and sorted descending."""
    rankings = rank_keyword(JD_FIXTURE, RESUMES_FIXTURE)

    scores = [r["score"] for r in rankings]
    for s in scores:
        assert 0.0 <= s <= 1.0
    assert scores == sorted(scores, reverse=True)


def test_identical_text_gets_perfect_overlap() -> None:
    """Verify identical terms achieve a score of 1.0."""
    rankings = rank_keyword(JD_FIXTURE, {"res_identical": JD_FIXTURE})
    assert rankings[0]["score"] == 1.0


def test_empty_resume_gets_zero_score() -> None:
    """Verify empty resume string receives a score of 0.0 without errors."""
    rankings = rank_keyword(JD_FIXTURE, {"res_empty": ""})
    assert rankings[0]["score"] == 0.0
