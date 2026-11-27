"""Score explanation module generating transparent reasoning breakdowns for candidate rankings."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

from resume_screener.utils.config_loader import load_yaml_config


def explain_candidate_match(
    candidate_skills: Set[str],
    jd_skills: Set[str],
    candidate_years: float,
    required_years: float,
    top_tfidf_features: List[str],
) -> Dict[str, Any]:
    """Generate detailed explainability breakdown for a candidate evaluation."""
    matched = sorted(list(candidate_skills.intersection(jd_skills)))
    missing = sorted(list(jd_skills.difference(candidate_skills)))

    exp_status = (
        "meets_or_exceeds"
        if candidate_years >= required_years
        else ("fresher_gap" if candidate_years == 0.0 else "below_requirement")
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


def compute_score_breakdown(
    result: Any,
    weights: Optional[Dict[str, float]] = None,
) -> Dict[str, float]:
    """Calculate each component's weighted contribution to the final score for stacked-bar UI rendering.

    Args:
        result: ScoringResult object or dictionary.
        weights: Optional dictionary mapping {w1_tfidf, w2_skills, w3_experience}.

    Returns:
        Dictionary mapping component contribution keys to rounded floats.
    """
    if weights is None:
        try:
            cfg = load_yaml_config("configs/config.yaml")
            weights = cfg.get("scoring", {}).get(
                "weights",
                {
                    "w1_tfidf": 0.50,
                    "w2_skills": 0.35,
                    "w3_experience": 0.15,
                },
            )
        except Exception:
            weights = {"w1_tfidf": 0.50, "w2_skills": 0.35, "w3_experience": 0.15}

    w1 = float(weights.get("w1_tfidf", 0.50))
    w2 = float(weights.get("w2_skills", 0.35))
    w3 = float(weights.get("w3_experience", 0.15))

    if hasattr(result, "tfidf_score"):
        tfidf = float(result.tfidf_score)
        skill = float(result.skill_score)
        exp = float(result.experience_score)
    elif isinstance(result, dict):
        tfidf = float(result.get("tfidf_score", 0.0))
        skill = float(result.get("skill_score", 0.0))
        exp = float(result.get("experience_score", 0.0))
    else:
        tfidf, skill, exp = 0.0, 0.0, 0.0

    c_tfidf = round(w1 * tfidf, 4)
    c_skill = round(w2 * skill, 4)
    c_exp = round(w3 * exp, 4)
    total = round(c_tfidf + c_skill + c_exp, 4)

    return {
        "tfidf_contribution": c_tfidf,
        "skill_contribution": c_skill,
        "experience_contribution": c_exp,
        "total_score": total,
    }


def build_explanation(
    result: Any,
    config: Optional[Dict[str, Any]] = None,
) -> str:
    """Build a comprehensive, transparent plain-English explanation string for a scored candidate.

    Includes:
    - Tier label from final_score thresholds in config (e.g. Strong >= 0.70, Moderate >= 0.45, Weak below)
    - Required skills covered as "covers x/y required skills"
    - Up to 5 matched skills and up to 5 missing skills
    - Years of experience versus required
    - Top 3 contributing terms

    Template-based only, zero LLM dependencies.
    """
    if hasattr(result, "final_score"):
        score = float(result.final_score)
        matched = list(getattr(result, "matched_skills", []))
        missing = list(getattr(result, "missing_skills", []))
        cand_yrs = float(getattr(result, "resume_years", getattr(result, "candidate_years", 0.0)))
        req_yrs = float(getattr(result, "required_years", 1.0))
        top_terms = list(getattr(result, "top_terms", []))
    elif isinstance(result, dict):
        score = float(result.get("final_score", 0.0))
        matched = list(result.get("matched_skills", []))
        missing = list(result.get("missing_skills", []))
        cand_yrs = float(result.get("resume_years", result.get("candidate_years", 0.0)))
        req_yrs = float(result.get("required_years", 1.0))
        top_terms = list(result.get("top_terms", []))
    else:
        return ""

    # Thresholds from config
    cfg = config
    if cfg is None:
        try:
            cfg = load_yaml_config("configs/config.yaml")
        except Exception:
            cfg = {}

    thresholds = cfg.get("scoring", {}).get(
        "thresholds",
        {
            "shortlist_score": 0.70,
            "review_score": 0.45,
        },
    )
    shortlist_th = float(thresholds.get("shortlist_score", 0.70))
    review_th = float(thresholds.get("review_score", 0.45))

    # Tier assessment based on configured thresholds
    if score >= shortlist_th:
        tier = "Strong match"
    elif score >= review_th:
        tier = "Moderate match"
    else:
        tier = "Weak match"

    # Skills coverage clause (total required skills = matched + missing)
    total_req = len(matched) + len(missing)
    if total_req > 0:
        coverage_part = f"covers {len(matched)}/{total_req} required skills"
    else:
        coverage_part = "covers general requirements"

    # Matched skills (up to 5)
    matched_clause = ""
    if matched:
        m_sample = ", ".join(matched[:5])
        matched_clause = f"; matched {m_sample}"

    # Missing skills (up to 5)
    if missing:
        missing_preview = ", ".join(missing[:5])
        if len(missing) > 5:
            missing_part = f"; missing {missing_preview}, +{len(missing) - 5} more"
        else:
            missing_part = f"; missing {missing_preview}"
    else:
        missing_part = "; covers all required skills"

    # Experience clause
    exp_part = f"; {cand_yrs:.1f} years vs {req_yrs:.1f} required"

    # Top contributing keywords (up to 3)
    terms_part = ""
    if top_terms:
        clean_terms = [t for t in top_terms if len(t.strip()) > 1][:3]
        if clean_terms:
            terms_part = f"; top terms: {', '.join(clean_terms)}"

    return f"{tier}: {coverage_part}{matched_clause}{missing_part}{exp_part}{terms_part}."
