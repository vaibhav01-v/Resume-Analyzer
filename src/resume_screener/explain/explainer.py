"""Score explanation module generating transparent reasoning breakdowns for candidate rankings."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Union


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


def build_explanation(result: Any) -> str:
    """Build a concise, transparent plain-English explanation string for a scored candidate.

    Example template:
        "Strong match: covers 6/8 required skills; missing docker, kubernetes; 5.0 years vs 3.0 required."

    Args:
        result: A ScoringResult object or dictionary containing scoring and feature details.

    Returns:
        A plain-English explanation sentence.
    """
    if hasattr(result, "final_score"):
        score = float(result.final_score)
        matched = list(getattr(result, "matched_skills", []))
        missing = list(getattr(result, "missing_skills", []))
        cand_yrs = float(getattr(result, "resume_years", getattr(result, "candidate_years", 0.0)))
        req_yrs = float(getattr(result, "required_years", 1.0))
    elif isinstance(result, dict):
        score = float(result.get("final_score", 0.0))
        matched = list(result.get("matched_skills", []))
        missing = list(result.get("missing_skills", []))
        cand_yrs = float(result.get("resume_years", result.get("candidate_years", 0.0)))
        req_yrs = float(result.get("required_years", 1.0))
    else:
        return ""

    # Tier assessment based on score
    if score >= 0.65:
        tier = "Strong match"
    elif score >= 0.40:
        tier = "Moderate match"
    else:
        tier = "Weak match"

    # Skills coverage clause
    total_req = len(matched) + len(missing)
    if total_req > 0:
        coverage_part = f"covers {len(matched)}/{total_req} required skills"
    else:
        coverage_part = "covers general requirements"

    # Missing skills clause
    if missing:
        missing_preview = ", ".join(missing[:2])
        if len(missing) > 2:
            missing_part = f"missing {missing_preview}, +{len(missing) - 2} more"
        else:
            missing_part = f"missing {missing_preview}"
    else:
        missing_part = "covers all required skills"

    # Experience clause
    exp_part = f"{cand_yrs:.1f} years vs {req_yrs:.1f} required"

    return f"{tier}: {coverage_part}; {missing_part}; {exp_part}."
