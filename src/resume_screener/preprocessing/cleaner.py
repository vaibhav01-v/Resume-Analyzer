"""Text cleaning utilities including PII removal, stopword filtering, and tech-token preservation."""

from typing import List, Optional


def remove_pii(text: str) -> str:
    """Scrub sensitive personal information (emails, phone numbers, URLs) from text.

    Args:
        text: Raw document text string.

    Returns:
        Sanitized text with synthetic placeholders (e.g., [EMAIL], [PHONE]).
    """
    pass


def clean_text(
    text: str,
    preserve_tokens: Optional[List[str]] = None,
    lowercase: bool = True,
) -> str:
    """Normalize text while preserving technical keywords such as 'c++', 'node.js', and '.net'.

    Args:
        text: Input string.
        preserve_tokens: List of technical tokens that must not be stripped or split.
        lowercase: Whether to convert non-protected tokens to lowercase.

    Returns:
        Cleaned and normalized text string ready for feature extraction.
    """
    pass


def tokenize_and_lemmatize(
    text: str,
    remove_stopwords: bool = True,
) -> List[str]:
    """Tokenize and reduce words to their base lemma form.

    Args:
        text: Cleaned text string.
        remove_stopwords: Whether to drop standard English stopwords.

    Returns:
        List of lemmatized token strings.
    """
    pass
