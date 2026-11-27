"""Stratified train/test splitting for candidate resumes.

Partitions candidate resumes 50/50 into:
- Tune half: used strictly for weight grid search tuning.
- Test half: held out for final evaluation reporting (never tuned on).
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np

from resume_screener.utils.config_loader import load_yaml_config


def get_stratified_resume_split(
    manifest_path: Union[str, Path] = "scripts/manifest.json",
    seed: int = 42,
    split_output_path: Optional[Union[str, Path]] = "data/labeled/split.json",
) -> Tuple[List[str], List[str]]:
    """Partition 30 candidate resumes into stratified 50/50 Tune and Test halves.

    Stratification groups:
    - Data Science (resumes 01-08) -> 4 tune, 4 test
    - Backend Engineering (resumes 09-16) -> 4 tune, 4 test
    - Data Analysis (resumes 17-22) -> 3 tune, 3 test
    - Other / Distractors (resumes 23-30) -> 4 tune, 4 test

    Total: 15 Tune resumes, 15 Test resumes.

    Args:
        manifest_path: Path to dataset manifest.json.
        seed: Random seed for deterministic reproducibility.
        split_output_path: Optional path to save split JSON file.

    Returns:
        Tuple of (tune_ids, test_ids).
    """
    path = Path(manifest_path)
    if not path.is_file():
        raise FileNotFoundError(f"Dataset manifest not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        manifest: List[Dict[str, Any]] = json.load(f)

    # Group candidate IDs by stratum
    strata: Dict[str, List[str]] = {
        "ds": [m["id"] for m in manifest if 1 <= int(m["id"].split("_")[1]) <= 8],
        "backend": [m["id"] for m in manifest if 9 <= int(m["id"].split("_")[1]) <= 16],
        "analyst": [m["id"] for m in manifest if 17 <= int(m["id"].split("_")[1]) <= 22],
        "distractors": [m["id"] for m in manifest if 23 <= int(m["id"].split("_")[1]) <= 30],
    }

    rng = np.random.default_rng(seed)
    tune_ids: List[str] = []
    test_ids: List[str] = []

    for group_name, ids in strata.items():
        shuffled = list(ids)
        rng.shuffle(shuffled)
        half = len(shuffled) // 2
        tune_ids.extend(shuffled[:half])
        test_ids.extend(shuffled[half:])

    tune_ids.sort()
    test_ids.sort()

    # Integrity verification
    assert len(tune_ids) == 15, f"Expected 15 tune candidates, got {len(tune_ids)}"
    assert len(test_ids) == 15, f"Expected 15 test candidates, got {len(test_ids)}"
    assert set(tune_ids).isdisjoint(set(test_ids)), "Tune and Test sets must be strictly disjoint!"

    if split_output_path:
        out_p = Path(split_output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        split_data = {
            "random_seed": seed,
            "strategy": "stratified_by_resume_role",
            "tune_ids": tune_ids,
            "test_ids": test_ids,
            "counts": {
                "tune": len(tune_ids),
                "test": len(test_ids),
                "total": len(tune_ids) + len(test_ids),
            },
        }
        with open(out_p, "w", encoding="utf-8") as f:
            json.dump(split_data, f, indent=2)

    return tune_ids, test_ids


def load_saved_split(
    split_path: Union[str, Path] = "data/labeled/split.json",
) -> Tuple[List[str], List[str]]:
    """Load verified train/test split from JSON file."""
    path = Path(split_path)
    if not path.is_file():
        cfg = load_yaml_config("configs/config.yaml")
        seed = int(cfg.get("app", {}).get("random_seed", 42))
        return get_stratified_resume_split(seed=seed, split_output_path=path)

    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["tune_ids"], data["test_ids"]
