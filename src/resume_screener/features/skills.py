"""Skill extraction, taxonomy lookup, and Jaccard overlap scoring module."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union
import yaml


def load_skills_taxonomy(file_path: Union[str, Path] = "configs/skills.yaml") -> Dict[str, Any]:
    """Load the skills taxonomy YAML file.

    Returns:
        Dictionary containing skill categories and canonical skill configurations.
    """
    path = Path(file_path)
    if not path.is_file():
        raise FileNotFoundError(f"Skills taxonomy file not found: {path}")

    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}

    return data.get("categories", {})


def build_alias_lookup(taxonomy: Dict[str, Any]) -> Dict[str, str]:
    """Build a flattened mapping from every term (canonical name or alias) to its canonical skill name.

    Returns:
        Mapping: lowercase search string -> canonical skill name.
    """
    alias_map: Dict[str, str] = {}

    for category_name, skills in taxonomy.items():
        if not isinstance(skills, dict):
            continue
        for canonical_name, details in skills.items():
            canon_lower = canonical_name.strip().lower()
            alias_map[canon_lower] = canon_lower

            if isinstance(details, dict):
                aliases = details.get("aliases", [])
                for alias in aliases:
                    alias_lower = alias.strip().lower()
                    if alias_lower:
                        alias_map[alias_lower] = canon_lower

    return alias_map


def extract_skills_from_text(
    text: str,
    taxonomy: Optional[Dict[str, Any]] = None,
    alias_lookup: Optional[Dict[str, str]] = None,
) -> Set[str]:
    """Extract recognized canonical skills present in preprocessed or raw document text.

    Uses length-descending search order so multi-word skills (e.g. 'machine learning',
    'power bi') are extracted as unified entities rather than fragmented tokens.

    Args:
        text: Document text string.
        taxonomy: Optional category dictionary loaded from configs/skills.yaml.
        alias_lookup: Optional precomputed alias-to-canonical mapping.

    Returns:
        Set of detected unique canonical skill names.
    """
    if not text:
        return set()

    if alias_lookup is None:
        if taxonomy is None:
            taxonomy = load_skills_taxonomy()
        alias_lookup = build_alias_lookup(taxonomy)

    text_lower = text.lower()
    found_skills: Set[str] = set()

    # Search for longer phrases first to avoid greedy substring fragmentation
    sorted_aliases = sorted(alias_lookup.keys(), key=len, reverse=True)

    for search_term in sorted_aliases:
        canonical_name = alias_lookup[search_term]
        escaped_term = re.escape(search_term)

        # Boundary aware regex that safely handles symbols (+, #, .)
        pattern = rf"(?<![a-zA-Z0-9_]){escaped_term}(?![a-zA-Z0-9_])"
        if re.search(pattern, text_lower):
            found_skills.add(canonical_name)

    return found_skills


def compute_skill_match_score(
    candidate_skills: Set[str],
    jd_skills: Set[str],
) -> Tuple[float, Set[str], Set[str]]:
    """Compute the overlap ratio of candidate skills against required JD skills.

    Formula:
        Score = |Candidate Skills ∩ JD Skills| / |JD Skills|

    Args:
        candidate_skills: Set of canonical skills found in candidate resume.
        jd_skills: Set of canonical skills required by the job description.

    Returns:
        Tuple of:
            - score (float): Overlap ratio in [0.0, 1.0].
            - matched_skills (set[str]): Overlapping skills present in both.
            - missing_skills (set[str]): Required JD skills absent from candidate resume.
    """
    if not jd_skills:
        return 0.0, set(), set()

    matched = candidate_skills.intersection(jd_skills)
    missing = jd_skills.difference(candidate_skills)
    score = len(matched) / len(jd_skills)

    return round(float(score), 4), matched, missing
