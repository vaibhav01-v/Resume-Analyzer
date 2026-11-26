"""Score explanation module generating matched skills, missing skills, and key keywords."""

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
        Dictionary containing:
            - 'matched_skills': List of overlapping skills
            - 'missing_skills': List of required skills not found
            - 'experience_summary': Dictionary with candidate vs required years
            - 'top_shared_keywords': List of key overlapping technical terms
    """
    pass
