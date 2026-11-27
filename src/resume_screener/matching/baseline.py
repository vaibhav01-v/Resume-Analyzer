"""Naive keyword-count baseline ranker for benchmarking against TF-IDF."""

from __future__ import annotations

import re
from typing import Any, Dict, List, Set


def extract_unique_terms(text: str) -> Set[str]:
    """Tokenize text into unique lowercase words.

    Args:
        text: Input text string.

    Returns:
        Set of unique words.
    """
    if not text:
        return set()
    return set(re.findall(r"[a-z0-9_+#.-]+", text.lower()))


def score_keyword_overlap(jd_terms: Set[str], resume_terms: Set[str]) -> float:
    """Compute naive keyword overlap ratio between JD and resume.

    Formula: len(resume_terms ∩ jd_terms) / len(jd_terms)

    Args:
        jd_terms: Set of unique words in job description.
        resume_terms: Set of unique words in resume.

    Returns:
        Overlap score as a float in [0.0, 1.0].
    """
    if not jd_terms:
        return 0.0
    matched = resume_terms.intersection(jd_terms)
    return len(matched) / len(jd_terms)


def rank_keyword(
    jd_text: str,
    resumes: Dict[str, str],
) -> List[Dict[str, Any]]:
    """Rank resumes using unweighted keyword overlap against the JD.

    Args:
        jd_text: Cleaned job description text.
        resumes: Mapping of resume IDs to cleaned resume text.

    Returns:
        List of dicts containing 'resume_id' and 'score', sorted descending by score.
    """
    jd_terms = extract_unique_terms(jd_text)
    results: List[Dict[str, Any]] = []

    for resume_id, text in resumes.items():
        resume_terms = extract_unique_terms(text)
        score = score_keyword_overlap(jd_terms, resume_terms)
        results.append(
            {
                "resume_id": resume_id,
                "score": round(score, 4),
            }
        )

    # Sort descending by score, deterministic tie-breaking
    results.sort(key=lambda x: (x["score"], x["resume_id"]), reverse=True)
    return results
