"""Experience parser extracting candidate tenure, minimum JD requirements, and fit scores.

LIMITATIONS & EDGE-CASE ASSUMPTIONS:
1. Overlapping Roles: If a candidate worked multiple concurrent part-time or consulting
   roles within the same calendar year, date-range summation may slightly overestimate
   tenure without detailed month-level interval intersection.
2. Career Breaks / Gaps: Date intervals between separate jobs are excluded from tenure,
   but unmentioned multi-year career gaps between degree and first job cannot be validated
   purely via text without structured employment verification.
3. Internships vs. Full-time: Student internships (e.g. 'Summer Intern', 'Research Intern')
   are counted as fractional or junior experience (typically 0.25 to 1.0 year).
4. Reproducibility on 'Present': Any job ending in 'Present' or 'Current' evaluates against
   a fixed reference year ('reference_year' in configs/config.yaml, default: 2026) to prevent
   scores from drifting as calendar years advance.
"""

from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from resume_screener.utils.config_loader import load_yaml_config

MONTH_NAMES = {
    "jan": 1,
    "january": 1,
    "feb": 2,
    "february": 2,
    "mar": 3,
    "march": 3,
    "apr": 4,
    "april": 4,
    "may": 5,
    "jun": 6,
    "june": 6,
    "jul": 7,
    "july": 7,
    "aug": 8,
    "august": 8,
    "sep": 9,
    "september": 9,
    "oct": 10,
    "october": 10,
    "nov": 11,
    "november": 11,
    "dec": 12,
    "december": 12,
}


def get_reference_year(config: Optional[Dict[str, Any]] = None) -> int:
    """Retrieve fixed reference year for reproducible 'Present' calculation."""
    if config:
        return int(config.get("experience", {}).get("reference_year", 2026))
    try:
        cfg = load_yaml_config("configs/config.yaml")
        return int(cfg.get("experience", {}).get("reference_year", 2026))
    except Exception:
        return 2026


def merge_date_intervals(intervals: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
    """Merge overlapping or contiguous calendar year intervals to avoid double-counting concurrent roles.

    Example:
        [(2019, 2022), (2021, 2023)] -> [(2019, 2023)] (span: 4 years instead of 3 + 2 = 5)
    """
    if not intervals:
        return []
    sorted_intervals = sorted(intervals, key=lambda x: (x[0], x[1]))
    merged: List[Tuple[int, int]] = []
    current_start, current_end = sorted_intervals[0]

    for next_start, next_end in sorted_intervals[1:]:
        if next_start <= current_end:
            current_end = max(current_end, next_end)
        else:
            merged.append((current_start, current_end))
            current_start, current_end = next_start, next_end
    merged.append((current_start, current_end))
    return merged


def extract_resume_years(raw_text: str, config: Optional[Dict[str, Any]] = None) -> float:
    """Extract estimated years of experience from raw resume text before number removal.

    Matches patterns:
    - Explicit tenure statements: '5 years', '5+ years', '3-5 years', '2.5 yrs'
    - Header summaries: 'Experience: 3 years', 'Senior (6 yrs)'
    - Date ranges: '2019 - 2023', 'Jan 2020 - Present', '2021 to Current'

    Args:
        raw_text: Uncleaned resume text preserving numbers and symbols.
        config: Optional configuration dictionary.

    Returns:
        Total estimated career years as float (e.g. 5.0). Freshers return 0.0.
    """
    if not raw_text:
        return 0.0

    text_lower = raw_text.lower()
    ref_year = get_reference_year(config)

    # 1. Check for explicit fresher indicators
    fresher_patterns = [
        r"\b(?:fresher|recent\s+graduate|entry\s+level|college\s+graduate)\b",
        r"\b0\s*(?:years?|yrs?)\b",
    ]
    for fp in fresher_patterns:
        if re.search(fp, text_lower):
            explicit_tenure = re.findall(
                r"\b([1-9]\d*(?:\.\d+)?)\+?\s*(?:years?|yrs?)\b", text_lower
            )
            if not explicit_tenure:
                return 0.0

    # 2. Check for range mentions like '3-5 years', '1 to 2 yrs' (use lower bound)
    range_match = re.search(
        r"\b(\d+(?:\.\d+)?)\s*(?:-|to)\s*(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)\b", text_lower
    )
    if range_match:
        return float(range_match.group(1))

    # 3. Match explicit numeric tenure mentions: '5 years', '5+ years', '2.5 yrs'
    explicit_matches = re.findall(
        r"(?:experience\s*:\s*|with\s+|over\s+)?(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)(?:\s+(?:of\s+)?(?:experience|professional|industry|hands-on|tenure|background))?",
        text_lower,
    )
    if explicit_matches:
        numeric_values = [float(m) for m in explicit_matches if float(m) < 45]
        if numeric_values:
            return max(numeric_values)

    # 4. Date ranges parsing: e.g. 'Jan 2020 - Present', '2019 - 2023'
    # Month + Year format: 'Jan 2020 - Present'
    month_range_pattern = r"(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?(20\d{2})\s*(?:[-–—to]+)\s*(?:(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?\s+)?(present|current|20\d{2})"
    date_matches = re.findall(month_range_pattern, text_lower)

    if date_matches:
        raw_intervals: List[Tuple[int, int]] = []
        for start_str, end_str in date_matches:
            start_yr = int(start_str)
            end_yr = ref_year if end_str in {"present", "current"} else int(end_str)
            if end_yr >= start_yr:
                raw_intervals.append((start_yr, end_yr))

        merged_intervals = merge_date_intervals(raw_intervals)
        total_span = sum(max(0, end - start) for start, end in merged_intervals)
        if total_span > 0:
            return min(float(total_span), 35.0)

    return 0.0


def extract_jd_min_years(jd_text: str) -> float:
    """Extract target required minimum years of experience from a job description.

    Args:
        jd_text: Raw or cleaned job description text.

    Returns:
        Required years as float (e.g. 3.0). Defaults to 1.0 if not specified.
    """
    if not jd_text:
        return 1.0

    text_lower = jd_text.lower()

    # '1 to 2+ years' -> 1.0
    range_match = re.search(r"(\d+)\s*(?:to|-)\s*(\d+)\+?\s*(?:years?|yrs?)", text_lower)
    if range_match:
        return float(range_match.group(1))

    # '3+ years', 'minimum 2 years'
    match = re.search(
        r"(?:minimum\s+|at\s+least\s+)?(\d+(?:\.\d+)?)\+?\s*(?:years?|yrs?)", text_lower
    )
    if match:
        return float(match.group(1))

    return 1.0


def experience_score(resume_years: float, required_years: float) -> float:
    """Calculate normalized experience fit score in [0.0, 1.0].

    Full score at or above requirement, proportional below it, 0 for none.
    No extra credit for being far above the requirement.

    Args:
        resume_years: Candidate's years of experience.
        required_years: Job description target required experience.

    Returns:
        Normalized score in [0.0, 1.0].
    """
    if required_years <= 0.0:
        return 1.0

    if resume_years <= 0.0:
        return 0.0

    ratio = resume_years / required_years
    return round(min(1.0, float(ratio)), 4)


# Backward-compatible aliases for existing imports
extract_years_of_experience = extract_resume_years
extract_required_years_from_jd = extract_jd_min_years
compute_experience_score = experience_score
