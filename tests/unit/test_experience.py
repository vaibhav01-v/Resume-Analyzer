"""Unit tests for experience parsing, tenure extraction, and fit scoring."""

from resume_screener.features.experience import (
    compute_experience_score,
    extract_required_years_from_jd,
    extract_years_of_experience,
)


def test_extract_explicit_years() -> None:
    """Verify extraction of explicit tenure phrases."""
    text1 = "Senior Data Scientist with 6 years experience architecting ML models."
    assert extract_years_of_experience(text1) == 6.0

    text2 = "Developer with 2.5 yrs of hands-on Python experience."
    assert extract_years_of_experience(text2) == 2.5

    text3 = "Lead Architect with over 8+ years of industry tenure."
    assert extract_years_of_experience(text3) == 8.0


def test_fresher_detection() -> None:
    """Verify that college graduates and freshers return 0.0 years."""
    text_fresher = "Recent graduate with strong academic capstone experience in Python."
    assert extract_years_of_experience(text_fresher) == 0.0

    text_grad = "Graduate software engineer with university projects in Django."
    assert extract_years_of_experience(text_grad) == 0.0


def test_date_range_fallback() -> None:
    """Verify that date ranges are parsed when explicit tenure is missing."""
    text = "Software Engineer | TechCorp (2021 - Present): Built backend microservices."
    years = extract_years_of_experience(text)
    assert years >= 4.0


def test_extract_required_years_from_jd() -> None:
    """Verify extraction of target experience from job descriptions."""
    jd1 = "Required Qualifications: Minimum 3+ years of professional data science experience."
    assert extract_required_years_from_jd(jd1) == 3.0

    jd2 = "Requirements: 1 to 2+ years of professional analytics experience."
    assert extract_required_years_from_jd(jd2) == 1.0


def test_compute_experience_score() -> None:
    """Verify bounded experience fit score calculation."""
    # Exceeds requirement -> 1.0 (capped)
    assert compute_experience_score(candidate_years=6.0, required_years=3.0) == 1.0

    # Exactly meets requirement -> 1.0
    assert compute_experience_score(candidate_years=3.0, required_years=3.0) == 1.0

    # Partial fit -> 1.5 / 3.0 = 0.50
    assert compute_experience_score(candidate_years=1.5, required_years=3.0) == 0.50

    # Fresher vs 3 yrs requirement -> 0.0
    assert compute_experience_score(candidate_years=0.0, required_years=3.0) == 0.0
