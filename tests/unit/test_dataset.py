"""Unit tests validating integrity of synthetic resumes, JDs, and labeling templates."""

import csv
from pathlib import Path


def test_sample_job_descriptions_exist() -> None:
    """Verify that all 3 JD text files exist and have non-trivial content."""
    jd_dir = Path("data/sample_jds")
    expected_jds = [
        "jd_01_data_scientist.txt",
        "jd_02_backend_developer.txt",
        "jd_03_data_analyst.txt",
    ]

    for jd_name in expected_jds:
        jd_file = jd_dir / jd_name
        assert jd_file.exists(), f"Missing JD file: {jd_name}"
        text = jd_file.read_text(encoding="utf-8")
        assert len(text.strip()) > 100, f"JD file {jd_name} has insufficient content"
        assert "Required Qualifications" in text or "Required Skills" in text


def test_thirty_synthetic_resumes_exist() -> None:
    """Verify that resume_01 through resume_30 exist and have size > 0."""
    raw_dir = Path("data/raw")
    assert raw_dir.exists(), "data/raw directory does not exist"

    found_ids = set()
    for i in range(1, 31):
        prefix = f"resume_{i:02d}"
        matching_files = list(raw_dir.glob(f"{prefix}.*"))
        assert len(matching_files) == 1, (
            f"Expected exactly one file for {prefix}, found {matching_files}"
        )

        resume_file = matching_files[0]
        assert resume_file.suffix in {".pdf", ".docx", ".txt"}, (
            f"Unexpected suffix: {resume_file.suffix}"
        )
        assert resume_file.stat().st_size > 0, f"Resume file {resume_file.name} is empty"
        found_ids.add(prefix)

    assert len(found_ids) == 30, "Did not find exactly 30 unique resumes"


def test_labels_template_structure() -> None:
    """Verify that labels_template.csv exists, has 90 rows, and relevance is blank."""
    template_path = Path("data/labeled/labels_template.csv")
    assert template_path.exists(), "labels_template.csv does not exist"

    with open(template_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert len(rows) == 90, f"Expected 90 candidate-JD pairs, found {len(rows)}"
    for row in rows:
        assert row["jd_id"] in {
            "jd_01_data_scientist",
            "jd_02_backend_developer",
            "jd_03_data_analyst",
        }
        assert row["resume_id"].startswith("resume_")
        # Template relevance must remain blank for double-blind human labeling
        assert row["relevance"] == "", f"Relevance should be empty, found: {row['relevance']}"


def test_ground_truth_labels() -> None:
    """Verify that labels_ground_truth.csv has 90 labeled pairs with proper score spread."""
    gt_path = Path("data/labeled/labels_ground_truth.csv")
    assert gt_path.exists(), "labels_ground_truth.csv does not exist"

    with open(gt_path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    assert len(rows) == 90, f"Expected 90 candidate-JD pairs, found {len(rows)}"
    score_counts = {"0": 0, "1": 0, "2": 0, "3": 0}

    for row in rows:
        assert row["relevance"] in score_counts, f"Invalid score: {row['relevance']}"
        score_counts[row["relevance"]] += 1

    # Ensure a healthy score spread with meaningful 0s and 3s
    assert score_counts["0"] >= 10, f"Too few 0s: {score_counts['0']}"
    assert score_counts["1"] >= 15, f"Too few 1s: {score_counts['1']}"
    assert score_counts["2"] >= 10, f"Too few 2s: {score_counts['2']}"
    assert score_counts["3"] >= 10, f"Too few 3s: {score_counts['3']}"
