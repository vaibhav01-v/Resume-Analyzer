"""Hybrid candidate scoring and ranking module combining TF-IDF, skills taxonomy, and experience."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List, Optional, Set, Tuple

from resume_screener.explain.explainer import build_explanation
from resume_screener.features.experience import (
    experience_score,
    extract_jd_min_years,
    extract_resume_years,
)
from resume_screener.features.skill_extractor import (
    extract_jd_requirements,
    extract_skills,
    skill_match_score,
)
from resume_screener.features.tfidf import rank_tfidf
from resume_screener.utils.config_loader import load_yaml_config


@dataclass
class ScoringResult:
    """Structured result object for candidate scoring."""

    resume_id: str
    final_score: float
    tfidf_score: float
    skill_score: float
    experience_score: float
    matched_skills: List[str] = field(default_factory=list)
    missing_skills: List[str] = field(default_factory=list)
    resume_years: float = 0.0
    required_years: float = 1.0
    top_terms: List[str] = field(default_factory=list)
    explanation: str = ""

    @property
    def candidate_years(self) -> float:
        return self.resume_years

    # Allow dict-like access for backwards compatibility
    def __contains__(self, item: str) -> bool:
        if item == "candidate_years":
            return True
        return hasattr(self, item)

    def __getitem__(self, item: Any) -> Any:
        if isinstance(item, str):
            if item == "candidate_years":
                return self.resume_years
            return getattr(self, item)
        raise TypeError(f"attribute name must be string, not '{type(item).__name__}'")

    def get(self, item: str, default: Any = None) -> Any:
        return getattr(self, item, default)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def validate_scoring_weights(weights: Dict[str, float]) -> Tuple[float, float, float]:
    """Validate that scoring weights sum to 1.0 within floating point tolerance.

    Args:
        weights: Dictionary mapping weight keys to floats.

    Returns:
        Tuple of (w1, w2, w3).

    Raises:
        ValueError: If weights do not sum approximately to 1.0.
    """
    w1 = float(weights.get("w1_tfidf", 0.50))
    w2 = float(weights.get("w2_skills", 0.35))
    w3 = float(weights.get("w3_experience", 0.15))

    weight_sum = w1 + w2 + w3
    if abs(weight_sum - 1.0) > 0.01:
        raise ValueError(
            f"Scoring weights must sum to 1.0, but got {weight_sum:.4f} (w1={w1}, w2={w2}, w3={w3})"
        )

    return w1, w2, w3


def score_resume(
    resume_id: str,
    clean_resume_text: str,
    raw_resume_text: str,
    tfidf_score: float,
    top_terms: List[str],
    jd_required_skills: Set[str],
    jd_preferred_skills: Set[str],
    required_years: float,
    weights: Dict[str, float],
    skill_weights: Optional[Dict[str, float]] = None,
    config: Optional[Dict[str, Any]] = None,
) -> ScoringResult:
    """Score an individual candidate resume across TF-IDF, skills, and experience signals.

    Args:
        resume_id: Identifier of the candidate resume.
        clean_resume_text: Normalized resume text.
        raw_resume_text: Unprocessed resume text (preserving digits and dates).
        tfidf_score: Precomputed TF-IDF cosine similarity.
        top_terms: Salient matching TF-IDF tokens.
        jd_required_skills: Set of required canonical skills from JD.
        jd_preferred_skills: Set of preferred canonical skills from JD.
        required_years: Target experience required by JD.
        weights: Final composite weights {w1_tfidf, w2_skills, w3_experience}.
        skill_weights: Optional relative weights for required vs preferred skills.
        config: Optional configuration dictionary.

    Returns:
        ScoringResult object containing component scores and plain-English explanation.
    """
    w1, w2, w3 = validate_scoring_weights(weights)

    # 1. Skill extraction and matching
    # Combine clean and raw to ensure no missed aliases
    combined_resume_text = f"{clean_resume_text}\n{raw_resume_text}"
    resume_skills = extract_skills(combined_resume_text)

    s_weights = skill_weights or {}
    req_w = float(s_weights.get("required_weight", 0.80))
    pref_w = float(s_weights.get("preferred_weight", 0.20))

    skill_score, matched_skills, missing_skills = skill_match_score(
        resume_skills=resume_skills,
        required=jd_required_skills,
        preferred=jd_preferred_skills,
        req_weight=req_w,
        pref_weight=pref_w,
    )

    # 2. Experience extraction and tenure fit
    cand_years = extract_resume_years(raw_resume_text, config=config)
    exp_score = experience_score(cand_years, required_years)

    # 3. Composite score calculation
    final_score = round(
        max(0.0, min(1.0, (w1 * tfidf_score) + (w2 * skill_score) + (w3 * exp_score))),
        4,
    )

    result = ScoringResult(
        resume_id=resume_id,
        final_score=final_score,
        tfidf_score=round(tfidf_score, 4),
        skill_score=round(skill_score, 4),
        experience_score=round(exp_score, 4),
        matched_skills=matched_skills,
        missing_skills=missing_skills,
        resume_years=cand_years,
        required_years=required_years,
        top_terms=top_terms,
    )

    # 4. Generate plain-English explanation
    result.explanation = build_explanation(result)
    return result


def rank_hybrid(
    jd_text: str,
    resumes: Dict[str, str],
    config: Optional[Dict[str, Any]] = None,
    raw_resumes: Optional[Dict[str, str]] = None,
    raw_jd_text: Optional[str] = None,
    taxonomy: Optional[Dict[str, Any]] = None,
) -> List[ScoringResult]:
    """Rank candidate resumes using a weighted combination of TF-IDF, skills, and experience.

    Args:
        jd_text: Cleaned job description text.
        resumes: Mapping of resume_id to cleaned resume text.
        config: Optional configuration dictionary (loads configs/config.yaml by default).
        raw_resumes: Optional mapping of resume_id to raw text (preserves numbers/dates).
        raw_jd_text: Optional raw job description text.
        taxonomy: Optional skills taxonomy dictionary.

    Returns:
        Sorted list of ScoringResult objects sorted descending by final_score.
    """
    if not resumes:
        return []

    cfg = config or load_yaml_config("configs/config.yaml")
    weights = cfg.get("scoring", {}).get(
        "weights",
        {
            "w1_tfidf": 0.50,
            "w2_skills": 0.35,
            "w3_experience": 0.15,
        },
    )
    skill_weights = cfg.get("scoring", {}).get(
        "skill_weights",
        {
            "required_weight": 0.80,
            "preferred_weight": 0.20,
        },
    )

    # Validate weights upfront
    validate_scoring_weights(weights)

    # 1. Compute TF-IDF similarities
    tfidf_results = rank_tfidf(jd_text, resumes, config=cfg)
    tfidf_map = {r["resume_id"]: (r["score"], r["top_terms"]) for r in tfidf_results}

    # 2. Extract JD requirements
    jd_source = raw_jd_text if raw_jd_text is not None else jd_text
    jd_reqs = extract_jd_requirements(jd_source)
    required_years = extract_jd_min_years(jd_source)

    # 3. Score each candidate
    scored_candidates: List[ScoringResult] = []
    for resume_id, clean_text in resumes.items():
        tfidf_score, top_terms = tfidf_map.get(resume_id, (0.0, []))
        raw_text = raw_resumes.get(resume_id, clean_text) if raw_resumes else clean_text

        result = score_resume(
            resume_id=resume_id,
            clean_resume_text=clean_text,
            raw_resume_text=raw_text,
            tfidf_score=tfidf_score,
            top_terms=top_terms,
            jd_required_skills=jd_reqs["required"],
            jd_preferred_skills=jd_reqs["preferred"],
            required_years=required_years,
            weights=weights,
            skill_weights=skill_weights,
            config=cfg,
        )
        scored_candidates.append(result)

    # Sort descending by final score, tie-break deterministically:
    # higher final_score first, then skill_score, experience_score, and alphabetical resume_id ascending
    scored_candidates.sort(
        key=lambda x: (-x.final_score, -x.skill_score, -x.experience_score, x.resume_id)
    )

    return scored_candidates
