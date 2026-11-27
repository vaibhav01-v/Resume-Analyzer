"""Weight tuning script executing grid search optimization strictly on the Tune half.

Optimizes:
  w1 (TF-IDF), w2 (Skills), w3 (Experience) with step 0.05 subject to w1 + w2 + w3 = 1.0.
Objective:
  Maximize mean NDCG@10 on the TUNE half across all 3 job descriptions.

Outputs:
  - Top 5 weight configurations
  - results/tuned_weights.json
  - Comparison on held-out TEST half vs original weights (0.50, 0.35, 0.15)
  - Overfitting warning if test performance drops significantly below tune.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from resume_screener.evaluation.loader import load_ground_truth_labels
from resume_screener.evaluation.metrics import ndcg_at_k, precision_at_k, spearman_correlation
from resume_screener.evaluation.splitter import load_saved_split
from resume_screener.ingestion.parser import extract_text, load_all
from resume_screener.matching.scorer import rank_hybrid
from resume_screener.utils.config_loader import load_yaml_config


def generate_weight_grid(step: float = 0.05) -> List[Tuple[float, float, float]]:
    """Generate all non-negative triples (w1, w2, w3) summing to 1.0 with given step size."""
    steps = int(round(1.0 / step))
    weights: List[Tuple[float, float, float]] = []
    for i in range(steps + 1):
        for j in range(steps + 1 - i):
            k = steps - i - j
            w1 = round(i * step, 4)
            w2 = round(j * step, 4)
            w3 = round(k * step, 4)
            if math_sum_is_one(w1, w2, w3):
                weights.append((w1, w2, w3))
    return weights


def math_sum_is_one(w1: float, w2: float, w3: float) -> bool:
    return abs((w1 + w2 + w3) - 1.0) < 1e-4


def evaluate_weights_on_subset(
    weights: Tuple[float, float, float],
    candidate_ids: List[str],
    labels: Dict[str, Dict[str, int]],
    clean_resumes: Dict[str, str],
    raw_resumes: Dict[str, str],
    clean_jds: Dict[str, str],
    raw_jds: Dict[str, str],
    config: Dict[str, Any],
) -> Dict[str, float]:
    """Evaluate candidate weights across all JDs on a specific candidate subset."""
    w1, w2, w3 = weights
    w_dict = {"w1_tfidf": w1, "w2_skills": w2, "w3_experience": w3}
    cfg = dict(config)
    cfg["scoring"] = dict(config.get("scoring", {}))
    cfg["scoring"]["weights"] = w_dict

    ndcgs: List[float] = []
    p5s: List[float] = []
    p10s: List[float] = []
    spearmans: List[float] = []

    sub_clean = {cid: clean_resumes[cid] for cid in candidate_ids if cid in clean_resumes}
    sub_raw = {cid: raw_resumes.get(cid, sub_clean[cid]) for cid in candidate_ids}

    for jd_id, rel_map in labels.items():
        clean_jd = clean_jds[jd_id]
        raw_jd = raw_jds.get(jd_id, clean_jd)
        sub_rel = {cid: rel_map[cid] for cid in candidate_ids if cid in rel_map}

        results = rank_hybrid(
            jd_text=clean_jd,
            resumes=sub_clean,
            config=cfg,
            raw_resumes=sub_raw,
            raw_jd_text=raw_jd,
        )
        ranked_ids = [r.resume_id for r in results]
        scores = [r.final_score for r in results]

        ndcgs.append(ndcg_at_k(ranked_ids, sub_rel, k=10))
        p5s.append(precision_at_k(ranked_ids, sub_rel, k=5, threshold=2))
        p10s.append(precision_at_k(ranked_ids, sub_rel, k=10, threshold=2))
        ordered_labels = [sub_rel.get(cid, 0) for cid in ranked_ids]
        spearmans.append(spearman_correlation(scores, ordered_labels))

    return {
        "mean_ndcg@10": round(float(np.mean(ndcgs)), 4),
        "mean_p@5": round(float(np.mean(p5s)), 4),
        "mean_p@10": round(float(np.mean(p10s)), 4),
        "mean_spearman": round(float(np.mean(spearmans)), 4),
    }


def main() -> int:
    config = load_yaml_config("configs/config.yaml")
    labels = load_ground_truth_labels("data/labeled/labels.csv", verbose=False)
    tune_ids, test_ids = load_saved_split("data/labeled/split.json")

    # Load corpus
    proc_resumes_dir = Path("data/processed/resumes")
    clean_resumes = {p.stem: p.read_text(encoding="utf-8") for p in proc_resumes_dir.glob("*.txt")}
    raw_resumes, _ = load_all(Path("data/raw"))

    proc_jds_dir = Path("data/processed/jds")
    clean_jds = {p.stem: p.read_text(encoding="utf-8") for p in proc_jds_dir.glob("*.txt")}
    raw_jds = {}
    for jd_id in clean_jds:
        p = Path("data/sample_jds") / f"{jd_id}.txt"
        raw_jds[jd_id] = extract_text(p) if p.exists() else clean_jds[jd_id]

    print(
        "\n========================================================================================="
    )
    print(f"  WEIGHT TUNING: GRID SEARCH (TUNE HALF ONLY, N = {len(tune_ids)} Resumes / JD)")
    print(
        "========================================================================================="
    )

    grid = generate_weight_grid(step=0.05)
    print(
        f"Evaluating {len(grid)} candidate weight triples (step = 0.05, constraint w1+w2+w3=1.0)..."
    )

    search_records: List[Dict[str, Any]] = []

    for idx, (w1, w2, w3) in enumerate(grid, 1):
        res = evaluate_weights_on_subset(
            weights=(w1, w2, w3),
            candidate_ids=tune_ids,
            labels=labels,
            clean_resumes=clean_resumes,
            raw_resumes=raw_resumes,
            clean_jds=clean_jds,
            raw_jds=raw_jds,
            config=config,
        )
        search_records.append(
            {
                "w1_tfidf": w1,
                "w2_skills": w2,
                "w3_experience": w3,
                "mean_ndcg@10": res["mean_ndcg@10"],
                "mean_p@5": res["mean_p@5"],
                "mean_p@10": res["mean_p@10"],
                "mean_spearman": res["mean_spearman"],
            }
        )

    # Sort descending by primary objective: mean NDCG@10 (tie-break by mean_spearman, mean_p@5)
    search_records.sort(
        key=lambda x: (x["mean_ndcg@10"], x["mean_spearman"], x["mean_p@5"]),
        reverse=True,
    )

    print("\nTop 5 Weight Combinations on TUNE Half:")
    print("-" * 80)
    print(
        f"{'Rank':<6} {'w1 (TF-IDF)':<14} {'w2 (Skills)':<14} {'w3 (Exp)':<12} {'NDCG@10':<12} {'Spearman':<10} {'P@5':<8}"
    )
    print("-" * 80)
    for rank_idx, r in enumerate(search_records[:5], 1):
        print(
            f"{rank_idx:<6} {r['w1_tfidf']:<14.2f} {r['w2_skills']:<14.2f} {r['w3_experience']:<12.2f} {r['mean_ndcg@10']:<12.4f} {r['mean_spearman']:<10.4f} {r['mean_p@5']:<8.4f}"
        )
    print("-" * 80)

    chosen = search_records[0]
    chosen_weights = (chosen["w1_tfidf"], chosen["w2_skills"], chosen["w3_experience"])
    print(
        f"\nChosen Weights from Tune Split: w1={chosen['w1_tfidf']}, w2={chosen['w2_skills']}, w3={chosen['w3_experience']} (Tune NDCG@10 = {chosen['mean_ndcg@10']})"
    )

    # Save to results/tuned_weights.json (DO NOT OVERWRITE configs/config.yaml)
    results_dir = Path("results")
    results_dir.mkdir(parents=True, exist_ok=True)
    out_json = results_dir / "tuned_weights.json"

    export_payload = {
        "chosen_weights": {
            "w1_tfidf": chosen["w1_tfidf"],
            "w2_skills": chosen["w2_skills"],
            "w3_experience": chosen["w3_experience"],
        },
        "tune_performance": chosen,
        "note": "Optimized strictly on 50% Tune partition (N=15/JD). Do NOT automatically commit to configs/config.yaml.",
    }
    with open(out_json, "w", encoding="utf-8") as f:
        json.dump(export_payload, f, indent=2)
    print(f"Saved optimal weight specifications to: {out_json}")

    # One-way evaluation on held-out TEST set
    print(
        "\n========================================================================================="
    )
    print(
        f"  HELD-OUT TEST EVALUATION: CHOSEN WEIGHTS vs BASELINE (N = {len(test_ids)} Resumes / JD)"
    )
    print(
        "========================================================================================="
    )

    baseline_weights = (0.50, 0.35, 0.15)
    test_baseline = evaluate_weights_on_subset(
        weights=baseline_weights,
        candidate_ids=test_ids,
        labels=labels,
        clean_resumes=clean_resumes,
        raw_resumes=raw_resumes,
        clean_jds=clean_jds,
        raw_jds=raw_jds,
        config=config,
    )

    test_tuned = evaluate_weights_on_subset(
        weights=chosen_weights,
        candidate_ids=test_ids,
        labels=labels,
        clean_resumes=clean_resumes,
        raw_resumes=raw_resumes,
        clean_jds=clean_jds,
        raw_jds=raw_jds,
        config=config,
    )

    print(
        f"{'Configuration':<25} {'Weights (w1/w2/w3)':<22} {'NDCG@10':<12} {'Spearman':<12} {'P@5':<10}"
    )
    print("-" * 80)
    print(
        f"{'Original Baseline':<25} {'0.50 / 0.35 / 0.15':<22} {test_baseline['mean_ndcg@10']:<12.4f} {test_baseline['mean_spearman']:<12.4f} {test_baseline['mean_p@5']:<10.4f}"
    )
    print(
        f"{'Tuned (from Tune half)':<25} {f'{chosen_weights[0]} / {chosen_weights[1]} / {chosen_weights[2]}':<22} {test_tuned['mean_ndcg@10']:<12.4f} {test_tuned['mean_spearman']:<12.4f} {test_tuned['mean_p@5']:<10.4f}"
    )
    print("-" * 80)

    # Generalization / Overfitting check
    tune_ndcg = chosen["mean_ndcg@10"]
    test_ndcg = test_tuned["mean_ndcg@10"]
    delta_ndcg = tune_ndcg - test_ndcg

    print(
        f"Generalization Gap: Tune NDCG ({tune_ndcg:.4f}) - Test NDCG ({test_ndcg:.4f}) = {delta_ndcg:+.4f}"
    )
    if delta_ndcg > 0.10:
        print(
            "  [WARNING] Test set performance is substantially lower than Tune set (>0.10 drop) — potential overfitting to tune sample!"
        )
    else:
        print("  [OK] Generalization gap is within expected boundaries for small sample N=15.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
