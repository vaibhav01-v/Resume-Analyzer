"""Unit tests for skill extraction, JD requirement parsing, and alias mapping."""

from resume_screener.features.skill_extractor import (
    extract_jd_requirements,
    extract_skills,
    get_alias_lookup,
    load_skills_taxonomy,
    skill_match_score,
)


def test_alias_mapping_and_canonical_resolution() -> None:
    """Verify that acronyms like 'ML', 'JS', 'k8s' resolve to canonical skill names."""
    taxonomy = load_skills_taxonomy("configs/skills.yaml")
    lookup = get_alias_lookup(taxonomy)

    assert lookup["ml"] == "machine learning"
    assert lookup["machine learning"] == "machine learning"
    assert lookup["js"] == "javascript"
    assert lookup["postgres"] == "postgresql"
    assert lookup["psql"] == "postgresql"
    assert lookup["k8s"] == "kubernetes"
    assert lookup["sklearn"] == "scikit-learn"


def test_extract_skills_canonical_and_symbols() -> None:
    """Verify 'ML' and 'machine learning' both yield 'machine learning', and c++, node.js are detected."""
    text1 = "Extensive experience with ML, scikit-learn, c++, and node.js in production."
    skills1 = extract_skills(text1)
    assert "machine learning" in skills1
    assert "scikit-learn" in skills1
    assert "c++" in skills1
    assert "node.js" in skills1

    text2 = "Applied machine learning and deep learning models using tensorflow."
    skills2 = extract_skills(text2)
    assert "machine learning" in skills2
    assert "deep learning" in skills2
    assert "tensorflow" in skills2


def test_no_false_positives_for_short_skills() -> None:
    """Verify no false positive for 'r' or 'go' inside other words like 'program' or 'going'."""
    text_clean = "We are going to write a clean computer program with algorithms."
    skills = extract_skills(text_clean)
    assert "r" not in skills
    assert "go" not in skills

    # Explicit programming languages should be matched
    text_lang_r = "Developed statistical models in Python and R programming."
    skills_r = extract_skills(text_lang_r)
    assert "r" in skills_r

    text_lang_go = "Engineered microservices using go and docker."
    skills_go = extract_skills(text_lang_go)
    assert "go" in skills_go


def test_extract_jd_requirements_required_vs_preferred() -> None:
    """Verify JD parsing splits into required and preferred sets accurately."""
    jd_text = """
    Job Title: Senior Data Scientist

    Required Qualifications:
    - Strong proficiency in Python, SQL, and Machine Learning
    - Hands-on experience with scikit-learn and pandas

    Preferred Qualifications:
    - Familiarity with Docker and Kubernetes
    - Experience deploying on AWS
    """
    reqs = extract_jd_requirements(jd_text)
    required = reqs["required"]
    preferred = reqs["preferred"]

    assert "python" in required
    assert "sql" in required
    assert "machine learning" in required
    assert "scikit-learn" in required

    assert "docker" in preferred
    assert "kubernetes" in preferred
    assert "aws" in preferred

    # Required and preferred should not overlap
    assert len(required.intersection(preferred)) == 0


def test_extract_jd_requirements_good_to_have_variant() -> None:
    """Verify variants like 'Good to have' and 'Must have' are detected case-insensitively."""
    jd_variant = """
    Must Have:
    - Experience in python and fastapi

    Good to have:
    - Knowledge of redis and docker
    """
    reqs = extract_jd_requirements(jd_variant)
    assert "python" in reqs["required"]
    assert "fastapi" in reqs["required"]
    assert "redis" in reqs["preferred"]
    assert "docker" in reqs["preferred"]


def test_extract_jd_requirements_fallback_when_no_headers() -> None:
    """When no headers exist, all extracted skills are treated as required."""
    jd_plain = "We are seeking a developer with python, fastapi, and postgresql skills."
    reqs = extract_jd_requirements(jd_plain)
    assert "python" in reqs["required"]
    assert "fastapi" in reqs["required"]
    assert "postgresql" in reqs["required"]
    assert len(reqs["preferred"]) == 0


def test_skill_match_score_and_division_by_zero_handling() -> None:
    """Verify skill match formula, zero division guards, and missing skills reporting."""
    required = {"python", "sql", "docker"}
    preferred = {"kubernetes", "aws"}

    # Perfect match on both
    resume_all = {"python", "sql", "docker", "kubernetes", "aws"}
    score, matched, missing = skill_match_score(
        resume_all, required, preferred, req_weight=0.8, pref_weight=0.2
    )
    assert score == 1.0
    assert len(missing) == 0

    # Partial match: 2/3 required (0.8 * 0.6667 = 0.5333), 1/2 preferred (0.2 * 0.5 = 0.1) -> ~0.6333
    resume_partial = {"python", "sql", "kubernetes"}
    score_part, matched_part, missing_part = skill_match_score(
        resume_partial, required, preferred, req_weight=0.8, pref_weight=0.2
    )
    assert 0.63 <= score_part <= 0.64
    assert "docker" in missing_part
    assert "python" in matched_part

    # Preferred is empty (division by zero guard) -> required carries 100%
    score_no_pref, matched_np, missing_np = skill_match_score({"python"}, {"python", "sql"}, set())
    assert score_no_pref == 0.5
    assert missing_np == ["sql"]

    # Both empty
    score_empty, matched_e, missing_e = skill_match_score(set(), set(), set())
    assert score_empty == 0.0
    assert matched_e == []
    assert missing_e == []
