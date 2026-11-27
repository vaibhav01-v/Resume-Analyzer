"""Experience extraction module using regex pattern matching and date range parsing."""

from __future__ import annotations

import re
from typing import Optional


def extract_years_of_experience(text: str) -> float:
    """Extract estimated total years of professional experience from resume text.

    Combines:
    1. Explicit tenure statements (e.g. '6 years experience', '2.5 yrs', '4+ years')
    2. Role header annotations (e.g. 'Senior (6 yrs)', 'Experience: 3 years')
    3. Date range aggregations (e.g. '2020 - Present' -> 6 yrs, '2018 - 2021' -> 3 yrs)

    Args:
        text: Raw or cleaned candidate resume text.

    Returns:
        Estimated total years of experience as float (e.g. 4.0). Freshers return 0.0.
    """
    if not text:
        return 0.0

    text_clean = text.lower()

    # 1. Check for explicit fresher indicators
    fresher_patterns = [
        r"\bfresher\b",
        r"\brecent\s+graduate\b",
        r"\bgraduate\s+software\b",
        r"\bgraduate\s+analyst\b",
        r"\b0\s*(?:years?|yrs?)\b",
    ]
    for fp in fresher_patterns:
        if re.search(fp, text_clean):
            # If explicit 0 years or fresher is stated, verify if tenure > 0 exists
            explicit_tenure = re.findall(r"\b([1-9]\d*(?:\.\d+)?)\+?\s*(?:years?|yrs?)\b", text_clean)
            if not explicit_tenure:
                return 0.0

    # 2. Match explicit numeric tenure mentions (e.g. '6 years', '2.5 yrs', '3+ years', 'experience 4 years')
    explicit_matches = re.findall(
        r"(?:experience\s*:\s*|role\s*:\s*[^|\n]+\|\s*|with\s+|over\s+)?(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)(?:\s+(?:of\s+)?(?:experience|professional|industry|hands-on|tenure|background))?",
        text_clean,
    )
    if explicit_matches:
        numeric_values = [float(m) for m in explicit_matches if float(m) < 40]
        if numeric_values:
            # The highest stated experience figure is typically the total candidate career tenure
            return max(numeric_values)

    # 3. Date range parsing fallback: e.g. '2021 - Present', '2018 - 2021', '2020 to 2024'
    CURRENT_YEAR = 2026
    date_matches = re.findall(r"\b(20\d{2})\s*(?:[-–—to]+)\s*(present|current|20\d{2})\b", text_clean)

    if date_matches:
        total_range_years = 0.0
        for start_str, end_str in date_matches:
            start_yr = int(start_str)
            end_yr = CURRENT_YEAR if end_str in {"present", "current"} else int(end_str)
            span = max(0, end_yr - start_yr)
            total_range_years += span

        if total_range_years > 0:
            return min(float(total_range_years), 30.0)

    return 0.0


def extract_required_years_from_jd(jd_text: str) -> float:
    """Extract target required minimum years of experience from a job description.

    Args:
        jd_text: Cleaned or raw job description text.

    Returns:
        Required years as a float (e.g. 3.0). Defaults to 1.0 if not explicitly detected.
    """
    if not jd_text:
        return 1.0

    text_lower = jd_text.lower()

    # Search for patterns like '3+ years', 'minimum 2 years', '1 to 2+ years'
    range_match = re.search(r"(\d+)\s*(?:to|-)\s*(\d+)\+?\s*(?:years?|yrs?)", text_lower)
    if range_match:
        # Use the lower bound of the required range (e.g., 1 to 2 years -> 1.0)
        return float(range_match.group(1))

    match = re.search(r"(?:minimum\s+|at\s+least\s+)?(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)", text_lower)
    if match:
        return float(match.group(1))

    return 1.0


def compute_experience_score(
    candidate_years: float,
    required_years: float,
) -> float:
    """Compute normalized experience fit score bounded in [0.0, 1.0].

    Formula:
        If candidate_years >= required_years -> 1.0 (capped)
        If candidate_years == 0 -> 0.0
        Else -> candidate_years / required_years

    Args:
        candidate_years: Candidate's estimated years of experience.
        required_years: Job description target required experience in years.

    Returns:
        Float score in [0.0, 1.0].
    """
    if required_years <= 0:
        return 1.0

    if candidate_years <= 0.0:
        return 0.0

    ratio = candidate_years / required_years
    return round(min(1.0, float(ratio)), 4)
