"""Score explanation module generating transparent reasoning breakdowns for candidate rankings."""

from __future__ import annotations

from typing import Any, Dict, List, Set


def explain_candidate_match(
    candidate_skills: Set[str],
    jd_skills: Set[str],
    candidate_years: float,
    required_years: float,
    top_tfidf_features: List[str],
) -> Dict[str, Any]:
    """Generate detailed explainability breakdown for a candidate evaluation.

    Args:
        candidate_skills: Set of skills detected in candidate resume.
        jd_skills: Set of required skills in JD.
        candidate_years: Candidate's estimated years of experience.
        required_years: Target experience required by JD.
        top_tfidf_features: Most significant shared TF-IDF words/bigrams.

    Returns:
        Dictionary containing matched skills, missing skills, experience summary, and top keywords.
    """
    matched = sorted(list(candidate_skills.intersection(jd_skills)))
    missing = sorted(list(jd_skills.difference(candidate_skills)))

    exp_status = "meets_or_exceeds" if candidate_years >= required_years else (
        "fresher_gap" if candidate_years == 0.0 else "below_requirement"
    )

    return {
        "matched_skills": matched,
        "missing_skills": missing,
        "matched_skills_count": len(matched),
        "total_required_skills": len(jd_skills),
        "experience": {
            "candidate_years": candidate_years,
            "required_years": required_years,
            "status": exp_status,
        },
        "top_shared_keywords": top_tfidf_features[:6],
    }
