"""Unit tests for evaluation metrics, rank correlation, data loader, and train/test splitter."""

import math
import numpy as np
import pytest
from scipy.stats import spearmanr

from resume_screener.evaluation.loader import load_ground_truth_labels
from resume_screener.evaluation.metrics import (
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
    spearman_correlation,
)
from resume_screener.evaluation.splitter import get_stratified_resume_split, load_saved_split


def test_precision_and_recall_perfect_ranking() -> None:
    """Verify precision and recall when all top-k items are relevant."""
    ranked = ["doc_A", "doc_B", "doc_C", "doc_D"]
    relevance = {"doc_A": 3, "doc_B": 2, "doc_C": 2, "doc_D": 0}

    # Top 3 are all >= 2 (relevant) -> Precision@3 = 1.0
    p3 = precision_at_k(ranked, relevance, k=3, threshold=2)
    assert p3 == 1.0

    # Total relevant in corpus is 3. Top 3 retrieved all 3 -> Recall@3 = 1.0
    r3 = recall_at_k(ranked, relevance, k=3, threshold=2)
    assert r3 == 1.0

    # At k=4, 3 out of 4 are relevant -> P@4 = 0.75, Recall@4 = 1.0
    assert precision_at_k(ranked, relevance, k=4, threshold=2) == 0.75
    assert recall_at_k(ranked, relevance, k=4, threshold=2) == 1.0


def test_ndcg_perfect_and_reversed_ranking() -> None:
    """Verify NDCG@k is 1.0 for ideal ranking and significantly lower for inverted ranking."""
    ideal_ranked = ["doc_3", "doc_2", "doc_1", "doc_0"]
    reversed_ranked = ["doc_0", "doc_1", "doc_2", "doc_3"]
    relevance = {"doc_3": 3, "doc_2": 2, "doc_1": 1, "doc_0": 0}

    # Ideal ranking must yield NDCG = 1.0
    assert ndcg_at_k(ideal_ranked, relevance, k=4) == 1.0

    # Reversed ranking must be lower
    ndcg_rev = ndcg_at_k(reversed_ranked, relevance, k=4)
    assert 0.0 < ndcg_rev < 0.70


def test_metrics_edge_cases_no_relevant_and_large_k() -> None:
    """Verify zero crash on edge cases: k > len, no relevant items, empty lists."""
    relevance_all_zeros = {"doc_A": 0, "doc_B": 0}
    ranked = ["doc_A", "doc_B"]

    # When no relevant items exist
    assert precision_at_k(ranked, relevance_all_zeros, k=2, threshold=2) == 0.0
    assert recall_at_k(ranked, relevance_all_zeros, k=2, threshold=2) == 0.0
    assert ndcg_at_k(ranked, relevance_all_zeros, k=2) == 0.0

    # When k is larger than list length
    rel = {"doc_A": 3}
    assert precision_at_k(["doc_A"], rel, k=10) == 0.10  # 1 / 10
    assert recall_at_k(["doc_A"], rel, k=10) == 1.0     # 1 / 1
    assert ndcg_at_k(["doc_A"], rel, k=10) == 1.0

    # Empty inputs
    assert precision_at_k([], {}, k=5) == 0.0
    assert recall_at_k([], {}, k=5) == 0.0
    assert ndcg_at_k([], {}, k=5) == 0.0


def test_spearman_correlation_matches_scipy() -> None:
    """Verify custom Spearman correlation matches scipy.stats.spearmanr on identical data."""
    scores = [0.95, 0.82, 0.75, 0.60, 0.40, 0.15]
    labels = [3.0, 2.0, 3.0, 1.0, 0.0, 0.0]

    custom_corr = spearman_correlation(scores, labels)
    scipy_corr, _ = spearmanr(scores, labels)

    assert math.isclose(custom_corr, scipy_corr, abs_tol=1e-3)

    # Identical monotonic ordering -> 1.0
    assert spearman_correlation([1.0, 2.0, 3.0], [10.0, 20.0, 30.0]) == 1.0

    # Reverse monotonic ordering -> -1.0
    assert spearman_correlation([1.0, 2.0, 3.0], [30.0, 20.0, 10.0]) == -1.0

    # Zero variance returns 0.0
    assert spearman_correlation([0.5, 0.5, 0.5], [1.0, 2.0, 3.0]) == 0.0


def test_ground_truth_loader_validation() -> None:
    """Verify ground truth loader accurately validates 90 rows and rating domains."""
    labels = load_ground_truth_labels("data/labeled/labels.csv", verbose=False)
    assert len(labels) == 3
    assert "jd_01_data_scientist" in labels
    assert "jd_02_backend_developer" in labels
    assert "jd_03_data_analyst" in labels

    total_pairs = sum(len(rels) for rels in labels.values())
    assert total_pairs == 90

    for jd, rels in labels.items():
        assert len(rels) == 30
        for rid, score in rels.items():
            assert score in {0, 1, 2, 3}


def test_split_reproducibility_and_disjointness() -> None:
    """Verify that train/test split is strictly disjoint and deterministic."""
    tune_1, test_1 = get_stratified_resume_split(seed=42, split_output_path=None)
    tune_2, test_2 = get_stratified_resume_split(seed=42, split_output_path=None)

    assert tune_1 == tune_2
    assert test_1 == test_2

    # Exactly 15 in each half
    assert len(tune_1) == 15
    assert len(test_1) == 15

    # Strictly disjoint
    assert len(set(tune_1).intersection(set(test_1))) == 0
