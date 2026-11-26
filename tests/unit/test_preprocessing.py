"""Unit tests for text preprocessing, token protection, synonym normalization, and PII removal."""

from resume_screener.preprocessing.cleaner import (
    normalize_synonyms,
    normalize_whitespace,
    preprocess_document,
    protect_tech_tokens,
    remove_pii,
)


SYNONYMS_FIXTURE = {
    "ml": "machine learning",
    "postgres": "postgresql",
    "js": "javascript",
    "k8s": "kubernetes",
}

CONFIG_FIXTURE = {
    "preprocessing": {
        "preserve_tokens": ["c++", "c#", ".net", "node.js", "scikit-learn", "ci/cd"],
        "remove_stopwords": True,
        "lowercase": True,
    }
}


def test_tech_tokens_survive_preprocessing() -> None:
    """Verify that c++, c#, node.js, scikit-learn, and .net survive cleaning intact."""
    text = (
        "Experienced developing microservices in c++ and c#. "
        "Built backend with node.js and used scikit-learn for ML models. "
        "Migrated legacy services to .net with automated ci/cd pipelines."
    )
    clean_text, tokens = preprocess_document(text, config=CONFIG_FIXTURE, synonyms=SYNONYMS_FIXTURE)

    for token in ["c++", "c#", "node.js", "scikit-learn", ".net", "ci/cd"]:
        assert token in tokens, f"Expected token '{token}' to survive in tokens list: {tokens}"
        assert token in clean_text, f"Expected '{token}' to be present in clean_text: {clean_text}"


def test_synonym_normalization() -> None:
    """Verify that 'ML' and 'machine learning' converge to the same canonical tokens and Postgres becomes postgresql."""
    text1 = "Skilled in ML algorithms and Postgres databases."
    text2 = "Skilled in machine learning algorithms and postgresql databases."

    clean1, tokens1 = preprocess_document(text1, config=CONFIG_FIXTURE, synonyms=SYNONYMS_FIXTURE)
    clean2, tokens2 = preprocess_document(text2, config=CONFIG_FIXTURE, synonyms=SYNONYMS_FIXTURE)

    # Both should converge to identical token representations ('machine', 'learn')
    assert tokens1 == tokens2, f"Expected {tokens1} to match {tokens2}"
    assert "machine" in tokens1
    assert "learn" in tokens1
    assert "postgresql" in tokens1
    assert "postgres" not in tokens1



def test_pii_removal() -> None:
    """Verify emails, phone numbers, and URLs are stripped from output."""
    text = (
        "Candidate Name: John Doe\n"
        "Email: john.doe@example.com | Phone: (555) 019-2834\n"
        "Check my portfolio at https://johndoe.dev or linkedin.com/in/johndoe.\n"
        "Software engineer with 4 years Python experience."
    )
    cleaned = remove_pii(text)

    assert "john.doe@example.com" not in cleaned
    assert "555" not in cleaned
    assert "019-2834" not in cleaned
    assert "https://" not in cleaned
    assert "linkedin.com" not in cleaned
    assert "Candidate Name: John Doe" not in cleaned
    assert "Software engineer with 4 years Python experience" in cleaned


def test_clean_text_lowercase_and_no_stopwords() -> None:
    """Verify clean_text is completely lowercase and has English stopwords removed."""
    text = "The developer was responsible for building an API with Python and FastAPI."
    clean_text, tokens = preprocess_document(text, config=CONFIG_FIXTURE, synonyms=SYNONYMS_FIXTURE)

    assert clean_text == clean_text.lower(), "Clean text must be lowercase"

    # Stopwords should be removed
    stopwords = {"the", "was", "for", "an", "with", "and"}
    for sw in stopwords:
        assert sw not in tokens, f"Stopword '{sw}' was unexpectedly found in tokens: {tokens}"

    assert "developer" in tokens
    assert "api" in tokens
    assert "python" in tokens
    assert "fastapi" in tokens
