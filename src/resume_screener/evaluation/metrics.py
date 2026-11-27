"""Evaluation metrics for candidate ranking implemented from scratch using NumPy.

Core metrics:
- Precision@k
- Recall@k
- Normalized Discounted Cumulative Gain (NDCG@k)
- Spearman Rank Correlation (handling ties via fractional ranks)
"""

from __future__ import annotations

import math
from typing import Dict, List, Sequence, Union
import numpy as np


def precision_at_k(
    ranked_ids: Sequence[str],
    relevance: Dict[str, int],
    k: int,
    threshold: int = 2,
) -> float:
    """Calculate Precision@k: fraction of top-k retrieved candidates that are relevant.

    Args:
        ranked_ids: List of candidate IDs sorted in descending rank order.
        relevance: Mapping of candidate ID to ground truth relevance score (0-3).
        k: Rank cutoff threshold.
        threshold: Minimum ground truth score to qualify as relevant (default: 2).

    Returns:
        Precision score as float in [0.0, 1.0].
    """
    if k <= 0 or not ranked_ids:
        return 0.0

    top_k = ranked_ids[:k]
    relevant_retrieved = sum(1 for cid in top_k if relevance.get(cid, 0) >= threshold)
    return round(float(relevant_retrieved / k), 4)


def recall_at_k(
    ranked_ids: Sequence[str],
    relevance: Dict[str, int],
    k: int,
    threshold: int = 2,
) -> float:
    """Calculate Recall@k: fraction of total relevant candidates retrieved in top-k.

    Args:
        ranked_ids: List of candidate IDs sorted in descending rank order.
        relevance: Mapping of candidate ID to ground truth relevance score (0-3).
        k: Rank cutoff threshold.
        threshold: Minimum ground truth score to qualify as relevant (default: 2).

    Returns:
        Recall score as float in [0.0, 1.0].
    """
    if k <= 0 or not ranked_ids:
        return 0.0

    total_relevant = sum(1 for rel in relevance.values() if rel >= threshold)
    if total_relevant == 0:
        return 0.0

    top_k = ranked_ids[:k]
    relevant_retrieved = sum(1 for cid in top_k if relevance.get(cid, 0) >= threshold)
    return round(float(relevant_retrieved / total_relevant), 4)


def ndcg_at_k(
    ranked_ids: Sequence[str],
    relevance: Dict[str, int],
    k: int,
) -> float:
    """Calculate Normalized Discounted Cumulative Gain at rank k (NDCG@k).

    Formula:
        DCG@k = sum_{i=1}^k (2^{rel_i} - 1) / log2(i + 1)
        NDCG@k = DCG@k / IDCG@k

    Uses standard graded relevance gains (0, 1, 3, 7 for labels 0, 1, 2, 3).

    Args:
        ranked_ids: List of candidate IDs sorted in descending rank order.
        relevance: Mapping of candidate ID to ground truth relevance score (0-3).
        k: Rank cutoff threshold.

    Returns:
        NDCG score as float in [0.0, 1.0].
    """
    if k <= 0 or not ranked_ids:
        return 0.0

    top_k = ranked_ids[:k]
    # Compute DCG@k
    dcg = 0.0
    for idx, cid in enumerate(top_k, 1):
        rel = relevance.get(cid, 0)
        gain = (2 ** rel) - 1
        discount = math.log2(idx + 1)
        dcg += gain / discount

    # Compute Ideal DCG@k (IDCG) by sorting available relevance scores descending
    all_rels = sorted(relevance.values(), reverse=True)
    idcg = 0.0
    for idx, rel in enumerate(all_rels[:k], 1):
        gain = (2 ** rel) - 1
        discount = math.log2(idx + 1)
        idcg += gain / discount

    if idcg <= 0.0:
        return 0.0

    return round(float(min(1.0, dcg / idcg)), 4)


def _compute_fractional_ranks(values: Sequence[float]) -> np.ndarray:
    """Compute 1-based fractional ranks for values, assigning average rank to ties."""
    n = len(values)
    if n == 0:
        return np.array([], dtype=float)

    # Sort indices
    order = np.argsort(values)
    ranks = np.zeros(n, dtype=float)

    i = 0
    while i < n:
        j = i
        while j < n - 1 and values[order[j]] == values[order[j + 1]]:
            j += 1
        # 1-based ranks average
        avg_rank = (i + 1 + j + 1) / 2.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_rank
        i = j + 1

    return ranks


def spearman_correlation(
    scores: Sequence[float],
    labels: Sequence[float],
) -> float:
    """Calculate Spearman rank correlation coefficient between model scores and human labels.

    Converts scores and labels to fractional ranks (handling ties) and computes
    the Pearson correlation of the rank vectors.

    Args:
        scores: Continuous model similarity/composite scores.
        labels: Human ground truth relevance labels.

    Returns:
        Spearman correlation coefficient in [-1.0, 1.0]. Returns 0.0 if values have zero variance.
    """
    if len(scores) != len(labels) or len(scores) < 2:
        return 0.0

    rx = _compute_fractional_ranks(scores)
    ry = _compute_fractional_ranks(labels)

    # Pearson correlation on ranks
    cov = np.cov(rx, ry)
    var_x = cov[0, 0]
    var_y = cov[1, 1]

    if var_x <= 1e-12 or var_y <= 1e-12:
        return 0.0

    corr = cov[0, 1] / (math.sqrt(var_x) * math.sqrt(var_y))
    return round(float(np.clip(corr, -1.0, 1.0)), 4)
