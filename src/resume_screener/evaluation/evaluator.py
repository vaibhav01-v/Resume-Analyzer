"""Ranking evaluation metrics: Precision@k, NDCG@k, and Spearman rank correlation."""

from typing import List


def compute_precision_at_k(
    predicted_ranks: List[str],
    ground_truth_relevant: List[str],
    k: int = 5,
) -> float:
    """Compute Precision at rank k.

    Args:
        predicted_ranks: Ordered list of candidate IDs produced by model.
        ground_truth_relevant: List of candidate IDs considered relevant by human judge.
        k: Cut-off rank.

    Returns:
        Precision@k score as float in [0.0, 1.0].
    """
    pass


def compute_ndcg_at_k(
    predicted_ranks: List[str],
    ground_truth_relevance_scores: dict[str, float],
    k: int = 5,
) -> float:
    """Compute Normalized Discounted Cumulative Gain at rank k.

    Args:
        predicted_ranks: Ordered list of candidate IDs produced by model.
        ground_truth_relevance_scores: Mapping from candidate ID to relevance grade.
        k: Cut-off rank.

    Returns:
        NDCG@k score as float in [0.0, 1.0].
    """
    pass


def compute_spearman_correlation(
    predicted_ranks: List[str],
    human_ranks: List[str],
) -> float:
    """Compute Spearman's rank correlation coefficient between model and human rankings.

    Args:
        predicted_ranks: Candidate IDs ordered by model score.
        human_ranks: Candidate IDs ordered by human evaluator.

    Returns:
        Spearman correlation coefficient in [-1.0, 1.0].
    """
    pass
