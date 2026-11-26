"""Batch preprocessing runner for resumes and job descriptions.

Reads raw resumes from data/raw/ and JDs from data/sample_jds/,
runs them through the cleaning and normalization pipeline,
and saves the clean plain text to data/processed/ (resumes/ and jds/).
Prints a comprehensive length and error summary.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Add src to sys.path so package imports cleanly
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from resume_screener.ingestion.parser import extract_text, load_all
from resume_screener.preprocessing.cleaner import preprocess_document
from resume_screener.utils.config_loader import load_yaml_config


def main() -> int:
    config = load_yaml_config("configs/config.yaml")
    synonyms_config = load_yaml_config("configs/synonyms.yaml")
    synonyms = synonyms_config.get("synonyms", {})

    processed_dir = Path(config.get("paths", {}).get("processed_data_dir", "data/processed"))
    resumes_out_dir = processed_dir / "resumes"
    jds_out_dir = processed_dir / "jds"

    resumes_out_dir.mkdir(parents=True, exist_ok=True)
    jds_out_dir.mkdir(parents=True, exist_ok=True)

    print("==========================================================")
    print("      AI RESUME SCREENER - PREPROCESSING PIPELINE         ")
    print("==========================================================")

    # 1. Process Resumes
    raw_resumes_dir = Path(config.get("paths", {}).get("raw_data_dir", "data/raw"))
    print(f"\n[1/2] Loading and preprocessing resumes from: {raw_resumes_dir}")
    raw_resumes, failed_resumes = load_all(raw_resumes_dir)

    lengths: list[int] = []
    processed_resumes_count = 0
    shortest_resume = ("", float("inf"))
    longest_resume = ("", 0)

    for resume_id, raw_text in raw_resumes.items():
        clean_text, tokens = preprocess_document(raw_text, config=config, synonyms=synonyms)
        out_file = resumes_out_dir / f"{resume_id}.txt"
        out_file.write_text(clean_text, encoding="utf-8")

        char_len = len(clean_text)
        lengths.append(char_len)
        processed_resumes_count += 1

        if char_len < shortest_resume[1]:
            shortest_resume = (resume_id, char_len)
        if char_len > longest_resume[1]:
            longest_resume = (resume_id, char_len)

    # 2. Process Job Descriptions
    raw_jds_dir = Path(config.get("paths", {}).get("sample_jds_dir", "data/sample_jds"))
    print(f"[2/2] Loading and preprocessing JDs from: {raw_jds_dir}")
    jd_files = sorted(list(raw_jds_dir.glob("*.txt")))
    processed_jds_count = 0

    for jd_path in jd_files:
        jd_id = jd_path.stem
        raw_jd_text = extract_text(jd_path)
        clean_jd_text, _ = preprocess_document(raw_jd_text, config=config, synonyms=synonyms)
        jd_out_file = jds_out_dir / f"{jd_id}.txt"
        jd_out_file.write_text(clean_jd_text, encoding="utf-8")
        processed_jds_count += 1

    # 3. Print Summary Report
    print("\n---------------- PREPROCESSING SUMMARY -------------------")
    print(f"Resumes successfully processed: {processed_resumes_count}")
    print(f"Resumes failed:                 {len(failed_resumes)}")
    if failed_resumes:
        for f in failed_resumes:
            print(f"  - Failed file: {f['filename']} (Reason: {f['reason']})")

    print(f"Job descriptions processed:     {processed_jds_count}")

    if lengths:
        avg_len = sum(lengths) / len(lengths)
        print(f"Average cleaned resume length:  {avg_len:.1f} characters")
        print(f"Shortest cleaned resume:        {shortest_resume[0]} ({shortest_resume[1]} chars)")
        print(f"Longest cleaned resume:         {longest_resume[0]} ({longest_resume[1]} chars)")
    print("----------------------------------------------------------")
    print(f"Cleaned documents written to: '{processed_dir}'")
    return 0


if __name__ == "__main__":
    sys.exit(main())
