"""Skill extractor module with required/preferred JD section parsing and false-positive guards."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union
import yaml

from resume_screener.utils.config_loader import load_yaml_config

_TAXONOMY_CACHE: Optional[Dict[str, Any]] = None
_ALIAS_LOOKUP_CACHE: Optional[Dict[str, str]] = None


def load_skills_taxonomy(file_path: Union[str, Path] = "configs/skills.yaml", reload: bool = False) -> Dict[str, Any]:
    """Load the skills taxonomy YAML file."""
    global _TAXONOMY_CACHE, _ALIAS_LOOKUP_CACHE
    if reload:
        _TAXONOMY_CACHE = None
        _ALIAS_LOOKUP_CACHE = None
    if _TAXONOMY_CACHE is None:
        path = Path(file_path)
        if not path.is_file():
            raise FileNotFoundError(f"Skills taxonomy file not found: {path}")
        with open(path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        _TAXONOMY_CACHE = data.get("categories", {})
    return _TAXONOMY_CACHE


def get_alias_lookup(taxonomy: Optional[Dict[str, Any]] = None, reload: bool = False) -> Dict[str, str]:
    """Get or build flattened mapping from search term to canonical skill name."""
    global _ALIAS_LOOKUP_CACHE
    if reload:
        _ALIAS_LOOKUP_CACHE = None
    if _ALIAS_LOOKUP_CACHE is None:
        if taxonomy is None:
            taxonomy = load_skills_taxonomy()
        alias_map: Dict[str, str] = {}
        for category_name, skills in taxonomy.items():
            if not isinstance(skills, dict):
                continue
            for canonical_name, details in skills.items():
                canon_lower = canonical_name.strip().lower()
                alias_map[canon_lower] = canon_lower
                if isinstance(details, dict):
                    for alias in details.get("aliases", []):
                        alias_lower = alias.strip().lower()
                        if alias_lower:
                            alias_map[alias_lower] = canon_lower
        _ALIAS_LOOKUP_CACHE = alias_map
    return _ALIAS_LOOKUP_CACHE


def extract_skills(text: str) -> Set[str]:
    """Extract recognized canonical skills present in document text.

    Guards against false positives for short skills ('r', 'go', 'c') and ensures
    multi-word skills ('machine learning', 'power bi') and technical tokens
    ('c++', 'c#', 'node.js', '.net') are accurately matched.

    Args:
        text: Document text string.

    Returns:
        Set of detected canonical skill strings.
    """
    if not text:
        return set()

    alias_lookup = get_alias_lookup()
    text_lower = text.lower()
    found_skills: Set[str] = set()

    # Sort search terms by length descending to match longer multi-word phrases first
    sorted_terms = sorted(alias_lookup.keys(), key=len, reverse=True)

    for search_term in sorted_terms:
        canonical_name = alias_lookup[search_term]

        # 1. Special boundary handling for single-letter and short terms to prevent false positives
        if search_term == "r":
            # Match 'r' only when explicitly qualified or in list of languages (e.g., 'python, r, sql')
            pattern = r"(?:\b(?:language|programming|script|code)\s+r\b|\br\s+(?:language|programming|script)\b|(?<=[,\/])\s*r\s*(?=[,\/]|\band\b))"
        elif search_term == "c":
            # Standalone 'c' must be explicit programming language mention
            pattern = r"(?:\bc\s+(?:language|programming)\b|\b(?:language|programming)\s+c\b)"
        elif search_term == "go":
            # 'go' must not match 'going', 'algorithm', 'django', 'mongodb'
            pattern = r"(?<![a-zA-Z0-9_])go(?![a-zA-Z0-9_])"
            # Extra guard: discard if part of common English verbs unless adjacent to dev context
            if not re.search(pattern, text_lower):
                continue
            # If search_term is 'go', verify it's not a common grammatical word 'to go', 'will go'
            if re.search(r"\b(?:to|will|can|must|should|we)\s+go\b", text_lower):
                continue
        else:
            # General safe regex for symbols and multi-word terms
            escaped = re.escape(search_term)
            pattern = rf"(?<![a-zA-Z0-9_]){escaped}(?![a-zA-Z0-9_])"

        if re.search(pattern, text_lower):
            found_skills.add(canonical_name)

    return found_skills


def extract_jd_requirements(jd_text: str) -> Dict[str, Set[str]]:
    """Segment job description into required and preferred sections and extract skills.

    Detects headings like 'Required', 'Must have', 'Preferred', 'Nice to have'.
    If no section headings are found, treats all detected skills as 'required'.

    Args:
        jd_text: Job description text.

    Returns:
        Dict with keys 'required' (set of canonical skills) and 'preferred' (set of canonical skills).
    """
    if not jd_text:
        return {"required": set(), "preferred": set()}

    # Section header patterns
    req_pattern = r"(?i)(?:required\s*(?:skills|qualifications|requirements)?|must\s*haves?|minimum\s*qualifications|basic\s*qualifications|what\s+you(?:'ll|\s+will)?\s+need|core\s*requirements):?"
    pref_pattern = r"(?i)(?:preferred\s*(?:skills|qualifications)?|nice\s*to\s*have|good\s*to\s*have|desired\s*(?:skills|qualifications)?|bonus\s*(?:skills|qualifications|points)?|pluses?|plus):?"

    lines = jd_text.split("\n")
    required_lines: List[str] = []
    preferred_lines: List[str] = []
    current_section: Optional[str] = None
    has_headers = False

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        if re.search(req_pattern, stripped):
            current_section = "required"
            has_headers = True
            continue
        elif re.search(pref_pattern, stripped):
            current_section = "preferred"
            has_headers = True
            continue
        elif re.match(r"(?i)^(?:responsibilities|key\s*responsibilities|overview|role\s*overview|education):?", stripped):
            # Other structural sections reset requirement capture
            current_section = None
            continue

        if current_section == "required":
            required_lines.append(stripped)
        elif current_section == "preferred":
            preferred_lines.append(stripped)

    if not has_headers or (not required_lines and not preferred_lines):
        # Fallback: treat all detected skills in the entire JD as required
        all_skills = extract_skills(jd_text)
        return {"required": all_skills, "preferred": set()}

    req_text = " ".join(required_lines)
    pref_text = " ".join(preferred_lines)

    required_skills = extract_skills(req_text)
    preferred_skills = extract_skills(pref_text)

    # If preferred duplicates required, keep it in required only
    preferred_skills = preferred_skills - required_skills

    return {
        "required": required_skills,
        "preferred": preferred_skills,
    }


def skill_match_score(
    resume_skills: Set[str],
    required: Set[str],
    preferred: Optional[Set[str]] = None,
    req_weight: float = 0.80,
    pref_weight: float = 0.20,
) -> Tuple[float, List[str], List[str]]:
    """Calculate weighted skill match score handling required vs preferred skills.

    Formula:
        score = (matched_req / total_req) * req_weight + (matched_pref / total_pref) * pref_weight
        Handles division by zero when preferred is empty by allocating 100% weight to required.

    Args:
        resume_skills: Set of canonical skills found in candidate resume.
        required: Set of required canonical skills.
        preferred: Optional set of preferred canonical skills.
        req_weight: Relative weight for required skills (default: 0.80).
        pref_weight: Relative weight for preferred skills (default: 0.20).

    Returns:
        Tuple of (score, matched_skills_list, missing_skills_list).
    """
    pref_set = preferred or set()

    if not required and not pref_set:
        return 0.0, [], []

    matched_req = resume_skills.intersection(required)
    missing_req = required.difference(resume_skills)

    matched_pref = resume_skills.intersection(pref_set)
    missing_pref = pref_set.difference(resume_skills)

    # Compute required component
    req_ratio = len(matched_req) / len(required) if required else 0.0

    # Compute preferred component with division-by-zero guard
    if pref_set:
        pref_ratio = len(matched_pref) / len(pref_set)
        total_score = (req_ratio * req_weight) + (pref_ratio * pref_weight)
    else:
        # If no preferred skills exist in JD, required skills carry 100% of the score
        total_score = req_ratio

    total_matched = sorted(list(matched_req.union(matched_pref)))
    missing_skills = sorted(list(missing_req.union(missing_pref)))

    return round(float(total_score), 4), total_matched, missing_skills
