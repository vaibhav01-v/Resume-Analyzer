"""Text preprocessing module for cleaning, PII scrubbing, tech token preservation, and lemmatization."""

from __future__ import annotations

import logging
import re
from typing import Any, Dict, List, Optional, Set, Tuple

logger = logging.getLogger(__name__)

# Default spaCy cache
_SPACY_NLP: Any = None


def get_spacy_nlp(
    model_name: str = "en_core_web_sm", disable_pipes: Optional[List[str]] = None
) -> Any:
    """Lazy-load and cache the spaCy NLP pipeline with specified pipes disabled."""
    global _SPACY_NLP
    if _SPACY_NLP is None:
        import spacy

        pipes = disable_pipes if disable_pipes is not None else ["ner", "parser"]
        try:
            _SPACY_NLP = spacy.load(model_name, disable=pipes)
        except OSError:
            logger.warning("spaCy model '%s' not found. Loading blank 'en' model.", model_name)
            _SPACY_NLP = spacy.blank("en")
    return _SPACY_NLP


def normalize_whitespace(text: str) -> str:
    """Normalize bullet points, carriage returns, and collapse excess whitespace."""
    if not text:
        return ""
    # Strip ReportLab/pdfplumber CID artifacts like (cid:127) or cid:1
    text = re.sub(r"\(?cid:\d+\)?", " ", text, flags=re.IGNORECASE)
    # Standardize unicode bullets and list symbols to a space
    text = re.sub(
        r"[\u2022\u2023\u25e6\u2043\u2219\u25aa\u25ab\u25cf\u25cb\u25c6\u25b8\u25ba▪►•*]", " ", text
    )
    # Normalize carriage returns and non-breaking spaces
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
    # Replace multiple spaces with single space, preserve natural sentence structure
    text = re.sub(r"[ \t]+", " ", text)
    # Collapse 3+ newlines into 2
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def remove_pii(text: str) -> str:
    """Scrub emails, phone numbers, URLs, and top candidate name line from text."""
    if not text:
        return ""

    # 1. Remove Email addresses
    text = re.sub(r"[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+", " ", text)

    # 2. Remove Phone numbers (e.g. 555-0101, (555) 010-1234, +1-555-010-1234)
    text = re.sub(r"(?:\+?\d{1,3}[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b", " ", text)
    text = re.sub(r"\b\d{3}[-.\s]\d{4}\b", " ", text)

    # 3. Remove URLs & Profile Links
    text = re.sub(r"https?://\S+|www\.\S+|linkedin\.com/\S+|github\.com/\S+", " ", text)

    # 4. Remove obvious candidate header lines & first line if it's the applicant's name
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    cleaned_lines = []

    for i, line in enumerate(lines):
        # Drop the very first line if it's a short personal name header (1-4 words, no section keywords)
        if i == 0 and not any(
            kw in line.lower()
            for kw in ["summary", "overview", "experience", "skills", "job title", "department"]
        ):
            if len(line.split()) <= 4:
                continue

        # Ignore explicit Name: header lines
        if re.match(r"^\s*(?:Candidate\s+Name|Name|Full\s+Name)\s*:", line, re.IGNORECASE):
            continue

        # If line contains Email: or Phone: labels left over
        line = re.sub(r"\b(?:Email|Phone|Mobile|Tel|Cell)\s*:\s*", " ", line, flags=re.IGNORECASE)
        cleaned_lines.append(line)

    return "\n".join(cleaned_lines).strip()


def normalize_synonyms(text: str, synonyms: Dict[str, str]) -> str:
    """Map technology aliases, acronyms, and synonyms to their canonical form.

    Ensures that aliases like 'js' do not inadvertently match inside 'node.js'.
    """
    if not text or not synonyms:
        return text

    # Sort synonyms by length descending so longer multi-word phrases match first
    sorted_synonyms = sorted(synonyms.items(), key=lambda x: len(x[0]), reverse=True)

    for alias, canonical in sorted_synonyms:
        alias_clean = alias.strip().lower()
        escaped_alias = re.escape(alias_clean)
        # Avoid matching after a dot (e.g., prevent 'js' from matching inside 'node.js')
        pattern = rf"(?<![.\w]){escaped_alias}(?!\w)"
        text = re.sub(pattern, canonical, text, flags=re.IGNORECASE)

    return text


def protect_tech_tokens(text: str, preserve_tokens: List[str]) -> Tuple[str, Dict[str, str]]:
    """Substitute fragile technical tokens (c++, c#, .net, node.js, ci/cd) with safe alphanumeric placeholders.

    Returns:
        (text_with_placeholders, placeholder_to_token_map)
    """
    if not text or not preserve_tokens:
        return text, {}

    # Sort tokens by length descending
    sorted_tokens = sorted(preserve_tokens, key=len, reverse=True)
    placeholder_map: Dict[str, str] = {}
    current_text = text

    for i, token in enumerate(sorted_tokens):
        token_lower = token.strip().lower()
        placeholder = f"__techtoken{i}__"
        escaped_token = re.escape(token_lower)

        # Boundaries that account for symbols (+, #, .)
        pattern = rf"(?<![a-zA-Z0-9_]){escaped_token}(?![a-zA-Z0-9_])"
        if re.search(pattern, current_text, flags=re.IGNORECASE):
            current_text = re.sub(pattern, placeholder, current_text, flags=re.IGNORECASE)
            placeholder_map[placeholder] = token_lower

    return current_text, placeholder_map


def clean_and_tokenize(
    text: str,
    placeholder_map: Optional[Dict[str, str]] = None,
    remove_stopwords: bool = True,
    stopwords: Optional[Set[str]] = None,
) -> List[str]:
    """Lowercase, strip non-alphanumeric symbols, remove stopwords, and restore protected tokens."""
    if not text:
        return []

    text = text.lower()
    # Match words, alphanumeric tokens, and placeholders __techtoken\d+__
    raw_tokens = re.findall(r"__techtoken\d+__|[a-z][a-z0-9_-]*|\d+", text)

    # Standard English stop words
    if stopwords is None:
        from spacy.lang.en.stop_words import STOP_WORDS

        stopwords = set(STOP_WORDS)

    placeholder_map = placeholder_map or {}
    clean_tokens: List[str] = []

    for token in raw_tokens:
        # If token is a protected placeholder, restore it directly (immune to stopword removal)
        if token in placeholder_map:
            clean_tokens.append(placeholder_map[token])
            continue

        # Skip pure digits (unless needed in context) and single-letter stray chars (except meaningful ones)
        if token.isdigit() or len(token) <= 1:
            continue

        # Filter stopwords
        if remove_stopwords and token in stopwords:
            continue

        clean_tokens.append(token)

    return clean_tokens


def lemmatize_tokens(
    tokens: List[str],
    nlp: Any = None,
    protected_tokens: Optional[Set[str]] = None,
) -> List[str]:
    """Lemmatize tokens using spaCy, ensuring protected technical tokens remain intact."""
    if not tokens:
        return []

    if nlp is None:
        nlp = get_spacy_nlp()

    protected = protected_tokens or set()
    lemmatized: List[str] = []

    # Process non-protected tokens through spaCy lemmatizer
    for token in tokens:
        if token in protected:
            lemmatized.append(token)
        else:
            doc = nlp(token)
            lemma = doc[0].lemma_ if doc else token
            lemmatized.append(lemma.lower() if lemma else token)

    return lemmatized


def preprocess_document(
    text: str,
    config: Optional[Dict[str, Any]] = None,
    synonyms: Optional[Dict[str, str]] = None,
) -> Tuple[str, List[str]]:
    """Execute the full end-to-end preprocessing pipeline on a document.

    Pipeline stages:
    1. Whitespace & bullet normalization
    2. PII removal (email, phone, URL, candidate name)
    3. Synonym canonicalization (e.g. ML -> machine learning)
    4. Technical token protection (c++, c#, .net, node.js, scikit-learn)
    5. Tokenization, lowercasing, and stopword removal
    6. Lemmatization via spaCy

    Returns:
        A tuple of (clean_text, tokens):
            - clean_text (str): Space-separated string for TF-IDF.
            - tokens (list[str]): List of normalized tokens for skill matching.
    """
    if not text:
        return "", []

    cfg = config or {}
    preserve_list = cfg.get("preprocessing", {}).get(
        "preserve_tokens",
        ["c++", "c#", ".net", "node.js", "vue.js", "react.js", "scikit-learn", "ci/cd"],
    )
    remove_sw = cfg.get("preprocessing", {}).get("remove_stopwords", True)

    # 1. Whitespace normalization
    step1 = normalize_whitespace(text)

    # 2. PII removal
    step2 = remove_pii(step1)

    # 3. Synonym normalization
    syn_map = synonyms or {}
    step3 = normalize_synonyms(step2, syn_map)

    # 4. Protect technical tokens
    step4, placeholder_map = protect_tech_tokens(step3, preserve_list)

    # 5. Tokenization & stopword removal
    step5_tokens = clean_and_tokenize(
        step4,
        placeholder_map=placeholder_map,
        remove_stopwords=remove_sw,
    )

    # 6. Lemmatization
    protected_set = set(preserve_list)
    final_tokens = lemmatize_tokens(step5_tokens, protected_tokens=protected_set)

    # Clean text string representation for TF-IDF
    clean_text = " ".join(final_tokens)
    return clean_text, final_tokens
