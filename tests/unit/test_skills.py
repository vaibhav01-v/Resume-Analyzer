"""Unit tests for skills taxonomy loading, skill extraction, and overlap scoring."""

from resume_screener.features.skills import (
    build_alias_lookup,
    compute_skill_match_score,
    extract_skills_from_text,
    load_skills_taxonomy,
)


def test_load_skills_taxonomy_and_aliases() -> None:
    """Verify that skills taxonomy loads categories and alias mapping properly."""
    taxonomy = load_skills_taxonomy("configs/skills.yaml")
    assert "programming_languages" in taxonomy
    assert "ml_ai_data_science" in taxonomy
    assert "databases" in taxonomy

    alias_lookup = build_alias_lookup(taxonomy)
    # Check that canonical names map to themselves
    assert alias_lookup["python"] == "python"
    assert alias_lookup["postgresql"] == "postgresql"
    # Check that aliases map to canonical names
    assert alias_lookup["ml"] == "machine learning"
    assert alias_lookup["postgres"] == "postgresql"
    assert alias_lookup["js"] == "javascript"
    assert alias_lookup["sklearn"] == "scikit-learn"


def test_extract_skills_multi_word_and_symbols() -> None:
    """Verify that multi-word skills and symbolic terms extract cleanly."""
    taxonomy = load_skills_taxonomy("configs/skills.yaml")
    text = (
        "Experienced software developer skilled in c++, node.js, and python. "
        "Built predictive models using scikit-learn, natural language processing, "
        "and tf-idf vectors stored in postgresql databases."
    )
    skills = extract_skills_from_text(text, taxonomy=taxonomy)

    expected = {
        "c++",
        "node.js",
        "python",
        "scikit-learn",
        "natural language processing",
        "tf-idf",
        "postgresql",
    }
    for item in expected:
        assert item in skills, f"Expected '{item}' in extracted skills: {skills}"


def test_compute_skill_match_score() -> None:
    """Verify skill match scoring, matched sets, and missing sets."""
    cand_skills = {"python", "sql", "scikit-learn", "docker"}
    jd_skills = {"python", "sql", "scikit-learn", "statistics", "natural language processing"}

    score, matched, missing = compute_skill_match_score(cand_skills, jd_skills)

    # 3 out of 5 matches -> 0.60
    assert score == 0.60
    assert matched == {"python", "sql", "scikit-learn"}
    assert missing == {"statistics", "natural language processing"}


def test_empty_jd_skills_returns_zero() -> None:
    """Verify that empty JD requirements return 0.0 score safely."""
    score, matched, missing = compute_skill_match_score({"python"}, set())
    assert score == 0.0
    assert matched == set()
    assert missing == set()
