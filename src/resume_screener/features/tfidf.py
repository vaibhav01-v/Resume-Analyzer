"""TF-IDF feature extraction, cosine similarity ranking, and contributing term extraction."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def build_vectorizer(config: Optional[Dict[str, Any]] = None) -> TfidfVectorizer:
    """Instantiate a TfidfVectorizer using parameters from YAML configuration.

    Args:
        config: Configuration dictionary containing a 'tfidf' section.

    Returns:
        Configured, un-fitted TfidfVectorizer instance.
    """
    cfg = (config or {}).get("tfidf", {})
    ngram_range_raw = cfg.get("ngram_range", [1, 2])
    ngram_range: Tuple[int, int] = (int(ngram_range_raw[0]), int(ngram_range_raw[1]))
    sublinear_tf = bool(cfg.get("sublinear_tf", True))
    max_features = int(cfg.get("max_features", 5000))
    min_df = int(cfg.get("min_df", 1))

    return TfidfVectorizer(
        ngram_range=ngram_range,
        sublinear_tf=sublinear_tf,
        max_features=max_features,
        min_df=min_df,
    )


def rank_tfidf(
    jd_text: str,
    resumes: Dict[str, str],
    config: Optional[Dict[str, Any]] = None,
    top_k_terms: int = 10,
) -> List[Dict[str, Any]]:
    """Rank candidate resumes against a job description using TF-IDF and cosine similarity.

    Fits the vectorizer on the combined corpus (resumes + JD) so Inverse Document
    Frequency (IDF) reflects term rarity across the entire collection.

    Args:
        jd_text: Cleaned job description text.
        resumes: Mapping of candidate resume IDs to their cleaned text.
        config: Optional configuration dictionary.
        top_k_terms: Number of top shared contributing terms to return per candidate.

    Returns:
        List of dicts containing 'resume_id', 'score' (float in [0, 1]), and
        'top_terms' (list of top shared keywords), sorted by score descending.
    """
    if not resumes:
        return []

    resume_ids = list(resumes.keys())
    resume_docs = [resumes[rid] for rid in resume_ids]

    # Combine JD as document 0, followed by all candidate resumes
    all_docs = [jd_text] + resume_docs

    vectorizer = build_vectorizer(config)
    tfidf_matrix = vectorizer.fit_transform(all_docs)
    feature_names = vectorizer.get_feature_names_out()

    jd_vector = tfidf_matrix[0:1]  # Shape: (1, num_features)
    resume_vectors = tfidf_matrix[1:]  # Shape: (num_resumes, num_features)

    # Compute pairwise cosine similarity between JD vector and each resume vector
    similarities = cosine_similarity(resume_vectors, jd_vector).flatten()

    results: List[Dict[str, Any]] = []

    for i, resume_id in enumerate(resume_ids):
        score = float(similarities[i])
        # Guard against minor floating point precision overshoots
        score = max(0.0, min(1.0, score))

        # Identify top contributing terms (shared TF-IDF element-wise product)
        resume_vec = resume_vectors[i]
        element_product = jd_vector.multiply(resume_vec).toarray().flatten()

        top_indices = np.argsort(element_product)[::-1]
        top_terms: List[str] = []

        for idx in top_indices:
            if element_product[idx] <= 0:
                break
            top_terms.append(str(feature_names[idx]))
            if len(top_terms) >= top_k_terms:
                break

        results.append(
            {
                "resume_id": resume_id,
                "score": round(score, 4),
                "top_terms": top_terms,
            }
        )

    # Sort descending by score; break ties by resume_id for deterministic order
    results.sort(key=lambda x: (x["score"], x["resume_id"]), reverse=True)
    return results
