"""Dataset loader and validator for candidate ground-truth evaluation labels."""

from __future__ import annotations

import csv
from collections import Counter
from pathlib import Path
from typing import Dict, Tuple, Union


def load_ground_truth_labels(
    labels_path: Union[str, Path] = "data/labeled/labels.csv",
    processed_dir: Union[str, Path] = "data/processed",
    verbose: bool = True,
) -> Dict[str, Dict[str, int]]:
    """Load, validate, and structure human ground-truth candidate ratings.

    Format expected:
        jd_id, resume_id, relevance, notes
        Ratings in {0, 1, 2, 3}. Exactly 90 rows (3 JDs x 30 resumes).

    Args:
        labels_path: Path to labeled CSV file.
        processed_dir: Path to processed directory containing verified resumes/ and jds/.
        verbose: Whether to print label distribution and quality warnings.

    Returns:
        Nested dictionary mapping jd_id -> {resume_id: relevance_score}.

    Raises:
        FileNotFoundError: If labels file or processed directories are missing.
        ValueError: If row count is invalid, values are missing, or ratings not in {0,1,2,3}.
    """
    path = Path(labels_path)
    if not path.is_file():
        # Fallback to labels_ground_truth.csv if labels.csv not found
        fallback = path.parent / "labels_ground_truth.csv"
        if fallback.is_file():
            path = fallback
        else:
            raise FileNotFoundError(f"Ground-truth labels file not found: {path}")

    proc_dir = Path(processed_dir)
    resumes_dir = proc_dir / "resumes"
    jds_dir = proc_dir / "jds"

    existing_resume_ids = (
        {p.stem for p in resumes_dir.glob("*.txt")} if resumes_dir.exists() else set()
    )
    existing_jd_ids = {p.stem for p in jds_dir.glob("*.txt")} if jds_dir.exists() else set()

    labels_by_jd: Dict[str, Dict[str, int]] = {}
    notes_by_pair: Dict[Tuple[str, str], str] = {}
    total_rows = 0

    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        required_cols = {"jd_id", "resume_id", "relevance"}
        if not required_cols.issubset(set(reader.fieldnames or [])):
            raise ValueError(
                f"Labels file missing required columns: {required_cols - set(reader.fieldnames or [])}"
            )

        for row_idx, row in enumerate(reader, 1):
            total_rows += 1
            jd_id = row.get("jd_id", "").strip()
            resume_id = row.get("resume_id", "").strip()
            rel_str = row.get("relevance", "").strip()
            note = row.get("notes", "").strip()

            if not jd_id or not resume_id or not rel_str:
                raise ValueError(f"Missing value on row {row_idx} of {path}: {row}")

            try:
                rel = int(rel_str)
            except ValueError:
                raise ValueError(f"Invalid non-integer relevance '{rel_str}' on row {row_idx}")

            if rel not in {0, 1, 2, 3}:
                raise ValueError(
                    f"Relevance value {rel} outside valid domain [0, 3] on row {row_idx}"
                )

            if existing_jd_ids and jd_id not in existing_jd_ids:
                raise ValueError(
                    f"Referenced jd_id '{jd_id}' not found in processed JDs: {existing_jd_ids}"
                )
            if existing_resume_ids and resume_id not in existing_resume_ids:
                raise ValueError(
                    f"Referenced resume_id '{resume_id}' not found in processed resumes: {existing_resume_ids}"
                )

            if jd_id not in labels_by_jd:
                labels_by_jd[jd_id] = {}
            labels_by_jd[jd_id][resume_id] = rel
            notes_by_pair[(jd_id, resume_id)] = note

    if total_rows != 90:
        raise ValueError(
            f"Ground-truth dataset must contain exactly 90 labeled pairs, but found {total_rows}"
        )

    if verbose:
        print(
            f"\nLoaded {total_rows} validated ground-truth labels across {len(labels_by_jd)} JDs from: {path}"
        )
        print("-" * 75)
        print(
            f"{'JD Identifier':<30} {'Count 0':<10} {'Count 1':<10} {'Count 2':<10} {'Count 3':<10}"
        )
        print("-" * 75)
        for jd_id, rels in sorted(labels_by_jd.items()):
            counts = Counter(rels.values())
            c0, c1, c2, c3 = counts[0], counts[1], counts[2], counts[3]
            print(f"{jd_id:<30} {c0:<10} {c1:<10} {c2:<10} {c3:<10}")

            # Quality distribution warnings
            if c3 < 2:
                print(
                    f"  [WARNING] JD '{jd_id}' has scarce high-relevance candidates (count of 3s = {c3})!"
                )
            if c0 < 5:
                print(
                    f"  [WARNING] JD '{jd_id}' has scarce non-relevant negative examples (count of 0s = {c0})!"
                )
        print("-" * 75 + "\n")

    return labels_by_jd


def load_human_notes(
    labels_path: Union[str, Path] = "data/labeled/labels.csv",
) -> Dict[Tuple[str, str], str]:
    """Load annotation notes indexed by (jd_id, resume_id)."""
    path = Path(labels_path)
    if not path.is_file():
        path = path.parent / "labels_ground_truth.csv"
    notes: Dict[Tuple[str, str], str] = {}
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            jd_id = row.get("jd_id", "").strip()
            resume_id = row.get("resume_id", "").strip()
            notes[(jd_id, resume_id)] = row.get("notes", "").strip()
    return notes
