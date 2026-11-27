"""Hybrid candidate scoring and ranking module combining TF-IDF, skills, and experience."""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from resume_screener.explain.explainer import explain_candidate_match
from resume_screener.features.experience import (
    compute_experience_score,
    extract_required_years_from_jd,
    extract_years_of_experience,
)
from resume_screener.features.skills import (
    build_alias_lookup,
    compute_skill_match_score,
    extract_skills_from_text,
    load_skills_taxonomy,
)
from resume_screener.features.tfidf import rank_tfidf


def compute_composite_score(
    tfidf_score: float,
    skill_score: float,
    experience_score: float,
    weights: Dict[str, float],
) -> float:
    """Calculate weighted composite score from individual signal scores.

    Formula:
        Final Score = w1 * tfidf_score + w2 * skill_score + w3 * experience_score

    Args:
        tfidf_score: Cosine similarity score in [0.0, 1.0].
        skill_score: Jaccard skill overlap score in [0.0, 1.0].
        experience_score: Normalized experience fit score in [0.0, 1.0].
        weights: Dictionary mapping weight keys ('w1_tfidf', 'w2_skills', 'w3_experience') to floats.

    Returns:
        Final composite score as float in [0.0, 1.0].

    Raises:
        ValueError: If weights do not sum approximately to 1.0.
    """
    w1 = float(weights.get("w1_tfidf", 0.40))
    w2 = float(weights.get("w2_skills", 0.40))
    w3 = float(weights.get("w3_experience", 0.20))

    weight_sum = w1 + w2 + w3
    if not (0.99 <= weight_sum <= 1.01):
        raise ValueError(f"Scoring weights must sum to 1.0, but got {weight_sum:.4f}")

    composite = (w1 * tfidf_score) + (w2 * skill_score) + (w3 * experience_score)
    return round(max(0.0, min(1.0, float(composite))), 4)


def rank_hybrid(
    jd_text: str,
    resumes: Dict[str, str],
    config: Optional[Dict[str, Any]] = None,
    taxonomy: Optional[Dict[str, Any]] = None,
    raw_resumes: Optional[Dict[str, str]] = None,
    raw_jd_text: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Rank candidate resumes using a weighted combination of TF-IDF, skills, and experience.

    Args:
        jd_text: Cleaned job description text.
        resumes: Mapping of resume_id to cleaned resume text.
        config: Optional full configuration dictionary.
        taxonomy: Optional skills taxonomy dictionary.
        raw_resumes: Optional mapping of resume_id to un-tokenized raw text (preserves numbers/dates).
        raw_jd_text: Optional raw job description text.

    Returns:
        Sorted list of candidate score dictionaries with comprehensive explanation fields.
    """
    if not resumes:
        return []

    cfg = config or {}
    weights = cfg.get("scoring", {}).get("weights", {
        "w1_tfidf": 0.40,
        "w2_skills": 0.40,
        "w3_experience": 0.20,
    })

    # 1. Compute TF-IDF similarities and top keywords
    tfidf_results = rank_tfidf(jd_text, resumes, config=cfg)
    tfidf_map = {r["resume_id"]: (r["score"], r["top_terms"]) for r in tfidf_results}

    # 2. Extract JD required skills and required experience
    if taxonomy is None:
        taxonomy = load_skills_taxonomy()
    alias_lookup = build_alias_lookup(taxonomy)

    # Use raw JD if available to reliably extract required tenure numbers
    jd_source_text = raw_jd_text if raw_jd_text is not None else jd_text
    jd_skills = extract_skills_from_text(jd_source_text, alias_lookup=alias_lookup)
    required_years = extract_required_years_from_jd(jd_source_text)

    ranked_candidates: List[Dict[str, Any]] = []

    for resume_id, resume_text in resumes.items():
        tfidf_score, top_terms = tfidf_map.get(resume_id, (0.0, []))

        # Use raw resume text for experience parsing so numbers/date ranges are fully intact
        raw_text = raw_resumes.get(resume_id, resume_text) if raw_resumes else resume_text

        # 3. Extract candidate skills and compute overlap
        cand_skills = extract_skills_from_text(raw_text, alias_lookup=alias_lookup)
        skill_score, matched_skills, missing_skills = compute_skill_match_score(cand_skills, jd_skills)

        # 4. Extract experience and compute tenure fit
        cand_years = extract_years_of_experience(raw_text)
        exp_score = compute_experience_score(cand_years, required_years)

        # 5. Calculate composite score
        final_score = compute_composite_score(tfidf_score, skill_score, exp_score, weights)

        # 6. Build structured explanation
        explanation = explain_candidate_match(
            candidate_skills=cand_skills,
            jd_skills=jd_skills,
            candidate_years=cand_years,
            required_years=required_years,
            top_tfidf_features=top_terms,
        )

        ranked_candidates.append({
            "resume_id": resume_id,
            "final_score": final_score,
            "tfidf_score": tfidf_score,
            "skill_score": skill_score,
            "experience_score": exp_score,
            "candidate_years": cand_years,
            "required_years": required_years,
            "matched_skills": sorted(list(matched_skills)),
            "missing_skills": sorted(list(missing_skills)),
            "top_terms": top_terms,
            "explanation": explanation,
        })

    # Sort descending by final score; tie-break by skill_score, then experience_score, then resume_id
    ranked_candidates.sort(
        key=lambda x: (x["final_score"], x["skill_score"], x["experience_score"], x["resume_id"]),
        reverse=True,
    )

    return ranked_candidates

