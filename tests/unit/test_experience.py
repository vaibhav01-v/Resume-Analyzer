"""Unit tests for experience parsing, tenure extraction, and fit scoring."""

from resume_screener.features.experience import (
    compute_experience_score,
    experience_score,
    extract_jd_min_years,
    extract_required_years_from_jd,
    extract_resume_years,
    extract_years_of_experience,
)


def test_extract_explicit_years() -> None:
    """Verify extraction of explicit tenure phrases ('5+ years', '2.5 yrs')."""
    text1 = "Senior Data Scientist with 5+ years experience architecting ML models."
    assert extract_resume_years(text1) == 5.0

    text2 = "Developer with 2.5 yrs of hands-on Python experience."
    assert extract_resume_years(text2) == 2.5

    text3 = "Lead Architect with over 8 years of industry tenure."
    assert extract_resume_years(text3) == 8.0

    text4 = "Looking for candidate with 3-5 years background."
    assert extract_resume_years(text4) == 3.0


def test_date_range_parsing() -> None:
    """Verify '2019 - 2023' -> 4 years, and 'Jan 2020 - Present' -> 2026 - 2020 = 6 years."""
    # 2019 - 2023 -> 4.0
    text_range = "Software Engineer | TechCorp (2019 - 2023): Built distributed pipelines."
    assert extract_resume_years(text_range) == 4.0

    # Jan 2020 - Present -> 2026 - 2020 = 6.0 (using reference_year = 2026)
    text_present = "Senior Developer | SoftInc (Jan 2020 - Present): Cloud migration."
    assert extract_resume_years(text_present) == 6.0


def test_merge_overlapping_date_intervals() -> None:
    """Verify that overlapping concurrent roles are merged and not double-counted."""
    from resume_screener.features.experience import merge_date_intervals
    intervals = [(2018, 2021), (2020, 2023), (2024, 2026)]
    merged = merge_date_intervals(intervals)
    assert merged == [(2018, 2023), (2024, 2026)]
    total_span = sum(end - start for start, end in merged)
    # 2018 to 2023 (5 yrs) + 2024 to 2026 (2 yrs) = 7 yrs (instead of 3 + 3 + 2 = 8)
    assert total_span == 7.0


def test_fresher_detection() -> None:
    """Verify that college graduates and freshers return 0.0 years."""
    text_fresher = "Recent graduate with strong academic capstone experience in Python."
    assert extract_resume_years(text_fresher) == 0.0

    text_entry = "Entry level programmer passionate about machine learning."
    assert extract_resume_years(text_entry) == 0.0

    text_zero = "Candidate with 0 years of experience looking for internship."
    assert extract_resume_years(text_zero) == 0.0


def test_extract_jd_min_years() -> None:
    """Verify extraction of target experience from job descriptions."""
    jd1 = "Required Qualifications: Minimum 3+ years of professional data science experience."
    assert extract_jd_min_years(jd1) == 3.0

    jd2 = "Requirements: 1 to 2+ years of professional analytics experience."
    assert extract_jd_min_years(jd2) == 1.0

    jd3 = "No explicit experience listed, open to all."
    assert extract_jd_min_years(jd3) == 1.0  # default fallback


def test_experience_fit_score() -> None:
    """Verify bounded experience fit score in [0.0, 1.0] without extra credit for exceeding."""
    # Exceeds requirement (6 vs 3) -> 1.0 (capped, no bonus)
    assert experience_score(resume_years=6.0, required_years=3.0) == 1.0

    # Exactly meets requirement (3 vs 3) -> 1.0
    assert experience_score(resume_years=3.0, required_years=3.0) == 1.0

    # Partial fit (1.5 vs 3.0) -> 0.50
    assert experience_score(resume_years=1.5, required_years=3.0) == 0.50

    # Fresher (0 vs 3) -> 0.0
    assert experience_score(resume_years=0.0, required_years=3.0) == 0.0

    # When required is 0 or negative -> 1.0
    assert experience_score(resume_years=2.0, required_years=0.0) == 1.0
