"""Main CLI entrypoint for AI Resume Screener baseline ranking.

Supports running TF-IDF cosine similarity or naive keyword overlap
against individual job descriptions or across all available JDs.
"""

from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from resume_screener.features.tfidf import rank_tfidf
from resume_screener.matching.baseline import rank_keyword
from resume_screener.utils.config_loader import load_yaml_config


def load_processed_resumes(resumes_dir: Path) -> Dict[str, str]:
    """Load pre-cleaned resume text files from processed directory."""
    resumes: Dict[str, str] = {}
    if not resumes_dir.exists():
        raise FileNotFoundError(f"Processed resumes directory not found: {resumes_dir}")

    for file_path in sorted(resumes_dir.glob("*.txt")):
        resumes[file_path.stem] = file_path.read_text(encoding="utf-8")
    return resumes


def resolve_jd_text_and_id(jd_arg: str, processed_jds_dir: Path) -> tuple[str, str]:
    """Resolve job description file argument to (jd_id, clean_jd_text)."""
    arg_path = Path(jd_arg)
    jd_id = arg_path.stem

    # Look for matching processed JD file first
    candidate_path = processed_jds_dir / f"{jd_id}.txt"
    if candidate_path.exists():
        return jd_id, candidate_path.read_text(encoding="utf-8")

    # If user passed path directly to a file
    if arg_path.exists():
        return jd_id, arg_path.read_text(encoding="utf-8")

    raise FileNotFoundError(f"Could not locate job description for '{jd_arg}'. Checked: {candidate_path}")


def save_rankings_csv(
    rankings: List[Dict[str, Any]],
    output_path: Path,
    method: str,
) -> None:
    """Save ranked candidate results to CSV format."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        if method == "tfidf":
            writer.writerow(["rank", "resume_id", "score", "top_terms"])
            for rank_idx, item in enumerate(rankings, 1):
                terms_str = "; ".join(item.get("top_terms", []))
                writer.writerow([rank_idx, item["resume_id"], item["score"], terms_str])
        else:
            writer.writerow(["rank", "resume_id", "score"])
            for rank_idx, item in enumerate(rankings, 1):
                writer.writerow([rank_idx, item["resume_id"], item["score"]])


def print_rankings_table(
    jd_id: str,
    method: str,
    rankings: List[Dict[str, Any]],
    top_k: int = 10,
) -> None:
    """Render a clean, aligned ASCII table of top candidate rankings."""
    subset = rankings[:top_k]
    print(f"\n==========================================================================================")
    print(f"  RANKINGS: JD = [{jd_id}] | METHOD = [{method.upper()}] | SHOWING TOP {len(subset)}")
    print(f"==========================================================================================")

    if method == "tfidf":
        header = f"{'Rank':<6} {'Resume ID':<14} {'Score':<8} {'Top Contributing Keywords':<50}"
        print(header)
        print("-" * len(header))
        for i, row in enumerate(subset, 1):
            terms = ", ".join(row.get("top_terms", [])[:6])
            print(f"{i:<6} {row['resume_id']:<14} {row['score']:<8.4f} {terms:<50}")
    else:
        header = f"{'Rank':<6} {'Resume ID':<14} {'Score (Overlap)':<16}"
        print(header)
        print("-" * len(header))
        for i, row in enumerate(subset, 1):
            print(f"{i:<6} {row['resume_id']:<14} {row['score']:<16.4f}")

    print("==========================================================================================\n")


def run_ranking(
    jd_id: str,
    jd_text: str,
    resumes: Dict[str, str],
    method: str,
    config: Dict[str, Any],
    top_k: int,
    processed_dir: Path,
) -> List[Dict[str, Any]]:
    """Execute ranking for a single JD and save results to CSV."""
    if method == "tfidf":
        rankings = rank_tfidf(jd_text, resumes, config=config)
    elif method == "keyword":
        rankings = rank_keyword(jd_text, resumes)
    else:
        raise ValueError(f"Unknown method '{method}'. Supported: 'tfidf', 'keyword'")

    print_rankings_table(jd_id, method, rankings, top_k=top_k)

    # Save to data/processed/rankings_<jd>_<method>.csv
    csv_file = processed_dir / f"rankings_{jd_id}_{method}.csv"
    save_rankings_csv(rankings, csv_file, method=method)
    print(f"  -> Exported full rankings to: {csv_file}")
    return rankings


def main() -> int:
    parser = argparse.ArgumentParser(
        description="AI-Based Resume Screening System - Baseline Ranker (TF-IDF & Keyword)"
    )
    parser.add_argument(
        "--jd",
        type=str,
        help="Path or name of job description (e.g. data/sample_jds/jd_01_data_scientist.txt)",
        default="data/sample_jds/jd_01_data_scientist.txt",
    )
    parser.add_argument(
        "--method",
        type=str,
        choices=["tfidf", "keyword"],
        default="tfidf",
        help="Ranking baseline method to evaluate ('tfidf' or 'keyword')",
    )
    parser.add_argument(
        "--top",
        type=int,
        default=10,
        help="Number of top candidates to display in terminal table (default: 10)",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run all 3 job descriptions with both TF-IDF and keyword methods",
    )

    args = parser.parse_args()

    config = load_yaml_config("configs/config.yaml")
    processed_dir = Path(config.get("paths", {}).get("processed_data_dir", "data/processed"))
    resumes_dir = processed_dir / "resumes"
    jds_dir = processed_dir / "jds"

    resumes = load_processed_resumes(resumes_dir)
    print(f"Loaded {len(resumes)} preprocessed candidate resumes from: {resumes_dir}")

    if args.all:
        available_jds = sorted(list(jds_dir.glob("*.txt")))
        if not available_jds:
            print(f"Error: No processed JDs found in {jds_dir}. Run scripts/preprocess_all.py first.")
            return 1

        print(f"Running full matrix: {len(available_jds)} JDs x 2 Methods (TF-IDF, Keyword)...")
        for jd_file in available_jds:
            jd_id = jd_file.stem
            jd_text = jd_file.read_text(encoding="utf-8")
            for method in ["tfidf", "keyword"]:
                run_ranking(jd_id, jd_text, resumes, method, config, args.top, processed_dir)
        return 0

    # Single JD execution
    jd_id, jd_text = resolve_jd_text_and_id(args.jd, jds_dir)
    run_ranking(jd_id, jd_text, resumes, args.method, config, args.top, processed_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
