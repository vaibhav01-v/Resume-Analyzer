"""Ablation study script evaluating 4 progressive candidate screening methods on Tune and Test splits.

Methods:
  A. Keyword-count baseline
  B. TF-IDF only
  C. TF-IDF + skills (w1=0.60, w2=0.40, w3=0.00)
  D. Full hybrid (TF-IDF + skills + experience) (w1=0.50, w2=0.35, w3=0.15)

Outputs:
  - Terminal summary table
  - results/ablation_results.csv
  - results/ablation_chart.png
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Any, Dict, List

# Headless matplotlib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from resume_screener.evaluation.loader import load_ground_truth_labels
from resume_screener.evaluation.metrics import (
    ndcg_at_k,
    precision_at_k,
    spearman_correlation,
)
from resume_screener.evaluation.splitter import load_saved_split
from resume_screener.features.tfidf import rank_tfidf
from resume_screener.ingestion.parser import extract_text, load_all
from resume_screener.matching.baseline import rank_keyword
from resume_screener.matching.scorer import rank_hybrid
from resume_screener.utils.config_loader import load_yaml_config


def evaluate_method_on_jd(
    method_key: str,
    jd_id: str,
    jd_clean_text: str,
    raw_jd_text: str,
    candidate_resumes: Dict[str, str],
    candidate_raw_resumes: Dict[str, str],
    relevance_map: Dict[str, int],
    config: Dict[str, Any],
) -> Dict[str, Any]:
    """Execute ranking for a specific method and compute performance metrics.

    Args:
        method_key: One of 'A_keyword', 'B_tfidf', 'C_tfidf_skills', 'D_full_hybrid'.
        jd_id: Job description identifier.
        jd_clean_text: Cleaned JD text.
        raw_jd_text: Unprocessed JD text.
        candidate_resumes: Cleaned text for candidate subset.
        candidate_raw_resumes: Raw text for candidate subset.
        relevance_map: Human ground truth relevance ratings.
        config: System configuration dictionary.

    Returns:
        Dictionary of computed metrics (P@5, P@10, NDCG@10, Spearman).
    """
    n_candidates = len(candidate_resumes)

    if method_key == "A_keyword":
        results = rank_keyword(jd_clean_text, candidate_resumes)
        ranked_ids = [r["resume_id"] for r in results]
        scores = [r["score"] for r in results]

    elif method_key == "B_tfidf":
        results = rank_tfidf(jd_clean_text, candidate_resumes, config=config)
        ranked_ids = [r["resume_id"] for r in results]
        scores = [r["score"] for r in results]

    elif method_key == "C_tfidf_skills":
        weights_c = {"w1_tfidf": 0.60, "w2_skills": 0.40, "w3_experience": 0.00}
        cfg_c = dict(config)
        cfg_c["scoring"] = dict(config.get("scoring", {}))
        cfg_c["scoring"]["weights"] = weights_c

        results = rank_hybrid(
            jd_clean_text,
            candidate_resumes,
            config=cfg_c,
            raw_resumes=candidate_raw_resumes,
            raw_jd_text=raw_jd_text,
        )
        ranked_ids = [r.resume_id for r in results]
        scores = [r.final_score for r in results]

    elif method_key == "D_full_hybrid":
        weights_d = config.get("scoring", {}).get(
            "weights", {"w1_tfidf": 0.50, "w2_skills": 0.35, "w3_experience": 0.15}
        )
        cfg_d = dict(config)
        cfg_d["scoring"] = dict(config.get("scoring", {}))
        cfg_d["scoring"]["weights"] = weights_d

        results = rank_hybrid(
            jd_clean_text,
            candidate_resumes,
            config=cfg_d,
            raw_resumes=candidate_raw_resumes,
            raw_jd_text=raw_jd_text,
        )
        ranked_ids = [r.resume_id for r in results]
        scores = [r.final_score for r in results]

    else:
        raise ValueError(f"Unknown method key: {method_key}")

    p5 = precision_at_k(ranked_ids, relevance_map, k=5, threshold=2)
    p10 = precision_at_k(ranked_ids, relevance_map, k=10, threshold=2)
    ndcg10 = ndcg_at_k(ranked_ids, relevance_map, k=10)

    # Align ground truth labels in order of ranked_ids for Spearman
    ordered_labels = [relevance_map.get(cid, 0) for cid in ranked_ids]
    spearman = spearman_correlation(scores, ordered_labels)

    return {
        "p@5": p5,
        "p@10": p10,
        "ndcg@10": ndcg10,
        "spearman": spearman,
        "n_evaluated": n_candidates,
    }


def generate_ablation_chart(
    test_results: List[Dict[str, Any]],
    output_path: Path,
) -> None:
    """Generate and save grouped bar chart comparing methods on the Test set."""
    output_path.parent.mkdir(parents=True, exist_ok=True)

    methods = ["A. Keyword", "B. TF-IDF", "C. TF-IDF+Skills", "D. Full Hybrid"]
    metrics_keys = ["p@5", "p@10", "ndcg@10", "spearman"]
    metric_labels = ["Precision@5", "Precision@10", "NDCG@10", "Spearman r"]

    # Filter for Average rows on Test split
    avg_rows = {
        row["method_name"]: row
        for row in test_results
        if row["split"] == "test" and row["jd_id"] == "AVERAGE"
    }

    x = np.arange(len(methods))
    width = 0.20

    fig, ax = plt.subplots(figsize=(10, 6))

    for idx, (m_key, m_label) in enumerate(zip(metrics_keys, metric_labels)):
        vals = [avg_rows.get(m, {}).get(m_key, 0.0) for m in methods]
        rects = ax.bar(x + (idx - 1.5) * width, vals, width, label=m_label)
        ax.bar_label(rects, padding=3, fmt="%.2f", fontsize=8)

    ax.set_ylabel("Score (0.0 - 1.0)", fontsize=11, fontweight="bold")
    ax.set_title(
        "Ablation Study: Progressive Method Performance (Held-Out Test Set, N=15/JD)",
        fontsize=12,
        fontweight="bold",
        pad=15,
    )
    ax.set_xticks(x)
    ax.set_xticklabels(methods, fontsize=10, fontweight="bold")
    ax.set_ylim(0.0, 1.15)
    ax.legend(loc="upper left", framealpha=0.9)
    ax.grid(axis="y", linestyle="--", alpha=0.5)

    plt.tight_layout()
    plt.savefig(output_path, dpi=300)
    plt.close()
    print(f"Saved ablation comparison chart to: {output_path}")


def main() -> int:
    config = load_yaml_config("configs/config.yaml")
    labels = load_ground_truth_labels("data/labeled/labels.csv", verbose=True)
    tune_ids, test_ids = load_saved_split("data/labeled/split.json")

    # Load all processed and raw resumes
    proc_resumes_dir = Path("data/processed/resumes")
    all_clean_resumes = {
        p.stem: p.read_text(encoding="utf-8") for p in proc_resumes_dir.glob("*.txt")
    }
    raw_resumes_dir = Path("data/raw")
    all_raw_resumes, _ = load_all(raw_resumes_dir)

    # Load JDs
    proc_jds_dir = Path("data/processed/jds")
    jd_ids = sorted(list(labels.keys()))

    methods = [
        ("A_keyword", "A. Keyword"),
        ("B_tfidf", "B. TF-IDF"),
        ("C_tfidf_skills", "C. TF-IDF+Skills"),
        ("D_full_hybrid", "D. Full Hybrid"),
    ]

    all_records: List[Dict[str, Any]] = []

    for split_name, candidate_ids in [("tune", tune_ids), ("test", test_ids)]:
        print(f"\n{'=' * 95}")
        print(
            f"  ABLATION RESULTS: [{split_name.upper()} HALF] (N = {len(candidate_ids)} Resumes / JD)"
        )
        print(f"{'=' * 95}")
        header = f"{'Method':<20} {'JD':<25} {'P@5':<10} {'P@10':<10} {'NDCG@10':<10} {'Spearman':<10} {'N':<5}"
        print(header)
        print("-" * len(header))

        for method_key, method_name in methods:
            jd_metrics: List[Dict[str, Any]] = []

            for jd_id in jd_ids:
                clean_jd = (proc_jds_dir / f"{jd_id}.txt").read_text(encoding="utf-8")
                raw_jd_path = Path("data/sample_jds") / f"{jd_id}.txt"
                raw_jd = extract_text(raw_jd_path) if raw_jd_path.exists() else clean_jd

                sub_clean = {
                    cid: all_clean_resumes[cid] for cid in candidate_ids if cid in all_clean_resumes
                }
                sub_raw = {cid: all_raw_resumes.get(cid, sub_clean[cid]) for cid in candidate_ids}
                relevance_map = {
                    cid: labels[jd_id][cid] for cid in candidate_ids if cid in labels[jd_id]
                }

                m = evaluate_method_on_jd(
                    method_key=method_key,
                    jd_id=jd_id,
                    jd_clean_text=clean_jd,
                    raw_jd_text=raw_jd,
                    candidate_resumes=sub_clean,
                    candidate_raw_resumes=sub_raw,
                    relevance_map=relevance_map,
                    config=config,
                )
                m["method_code"] = method_key
                m["method_name"] = method_name
                m["split"] = split_name
                m["jd_id"] = jd_id
                jd_metrics.append(m)
                all_records.append(m)

                print(
                    f"{method_name:<20} {jd_id:<25} {m['p@5']:<10.4f} {m['p@10']:<10.4f} {m['ndcg@10']:<10.4f} {m['spearman']:<10.4f} {m['n_evaluated']:<5}"
                )

            # Compute and print Average across the 3 JDs
            avg_p5 = round(float(np.mean([x["p@5"] for x in jd_metrics])), 4)
            avg_p10 = round(float(np.mean([x["p@10"] for x in jd_metrics])), 4)
            avg_ndcg = round(float(np.mean([x["ndcg@10"] for x in jd_metrics])), 4)
            avg_spearman = round(float(np.mean([x["spearman"] for x in jd_metrics])), 4)

            avg_record = {
                "method_code": method_key,
                "method_name": method_name,
                "split": split_name,
                "jd_id": "AVERAGE",
                "p@5": avg_p5,
                "p@10": avg_p10,
                "ndcg@10": avg_ndcg,
                "spearman": avg_spearman,
                "n_evaluated": len(candidate_ids),
            }
            all_records.append(avg_record)
            print(
                f"{method_name:<20} {'--> AVERAGE':<25} {avg_p5:<10.4f} {avg_p10:<10.4f} {avg_ndcg:<10.4f} {avg_spearman:<10.4f} {len(candidate_ids):<5}"
            )
            print("-" * len(header))

    # Export results to CSV
    results_dir = Path("results")
    results_dir.mkdir(parents=True, exist_ok=True)
    csv_out = results_dir / "ablation_results.csv"

    with open(csv_out, "w", newline="", encoding="utf-8") as f:
        fieldnames = [
            "split",
            "method_code",
            "method_name",
            "jd_id",
            "p@5",
            "p@10",
            "ndcg@10",
            "spearman",
            "n_evaluated",
        ]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in all_records:
            writer.writerow(r)
    print(f"\nExported ablation metrics to: {csv_out}")

    # Generate plot
    chart_out = results_dir / "ablation_chart.png"
    generate_ablation_chart(all_records, chart_out)

    return 0


if __name__ == "__main__":
    sys.exit(main())
