"""Unit tests for TF-IDF feature extraction, cosine similarity ranking, and contributing keywords."""

from resume_screener.features.tfidf import rank_tfidf

CONFIG_FIXTURE = {
    "tfidf": {
        "ngram_range": [1, 2],
        "sublinear_tf": True,
        "max_features": 1000,
        "min_df": 1,
    }
}

JD_TEXT_FIXTURE = (
    "python machine learning scikit-learn data science natural language processing sql"
)

RESUMES_FIXTURE = {
    # Relevant: High overlap with core machine learning concepts
    "res_relevant": "experienced data scientist skilled in python machine learning scikit-learn natural language processing sql",
    # Partial: Web developer with python and sql, but no ML
    "res_partial": "backend developer building restful apis with python sql docker postgresql",
    # Irrelevant: Non-technical profile
    "res_irrelevant": "high school physics teacher managing classroom curriculum student grading lesson planning",
}


def test_tfidf_ranking_order() -> None:
    """Verify that rank order satisfies relevant > partial > irrelevant."""
    rankings = rank_tfidf(JD_TEXT_FIXTURE, RESUMES_FIXTURE, config=CONFIG_FIXTURE)

    assert len(rankings) == 3
    order = [r["resume_id"] for r in rankings]
    assert order == ["res_relevant", "res_partial", "res_irrelevant"]


def test_tfidf_scores_bounded_and_descending() -> None:
    """Verify that all scores lie in [0.0, 1.0] and are strictly descending."""
    rankings = rank_tfidf(JD_TEXT_FIXTURE, RESUMES_FIXTURE, config=CONFIG_FIXTURE)

    scores = [r["score"] for r in rankings]
    for score in scores:
        assert 0.0 <= score <= 1.0, f"Score {score} outside [0.0, 1.0]"

    # Verify descending sort
    assert scores == sorted(scores, reverse=True)
    assert scores[0] > scores[1] > scores[2]


def test_identical_text_gets_highest_score() -> None:
    """Verify that a resume identical to the JD achieves highest similarity (near 1.0)."""
    identical_resumes = {
        "res_exact": JD_TEXT_FIXTURE,
        "res_partial": "python sql",
    }
    rankings = rank_tfidf(JD_TEXT_FIXTURE, identical_resumes, config=CONFIG_FIXTURE)

    assert rankings[0]["resume_id"] == "res_exact"
    assert rankings[0]["score"] >= 0.99


def test_empty_resume_does_not_crash() -> None:
    """Verify that an empty resume string gets a score of 0.0 without errors."""
    resumes_with_empty = {
        "res_empty": "",
        "res_normal": "python data science",
    }
    rankings = rank_tfidf(JD_TEXT_FIXTURE, resumes_with_empty, config=CONFIG_FIXTURE)

    empty_rank = next(r for r in rankings if r["resume_id"] == "res_empty")
    assert empty_rank["score"] == 0.0
    assert empty_rank["top_terms"] == []


def test_top_contributing_terms_extracted() -> None:
    """Verify top shared contributing terms are accurately identified."""
    rankings = rank_tfidf(JD_TEXT_FIXTURE, RESUMES_FIXTURE, config=CONFIG_FIXTURE, top_k_terms=5)
    relevant = next(r for r in rankings if r["resume_id"] == "res_relevant")

    top_terms = relevant["top_terms"]
    assert len(top_terms) > 0
    # Core shared keywords should appear among top terms
    assert any(
        term in top_terms
        for term in ["python", "machine", "learning", "scikit", "scikit-learn", "sql"]
    )
