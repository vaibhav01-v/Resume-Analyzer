# Agent Rules & Coding Standards

This project is a 10-day college project: **AI-Based Resume Screening System**.
Every line of code and decision must be explainable in an academic viva.

## 1. General Principles
- **Clarity over cleverness**: Write simple, readable, and explainable Python. Avoid overly complex abstractions.
- **Zero magic numbers**: Every threshold, weight, or model parameter must reside in `configs/config.yaml`.
- **Synthetic/Anonymized Data Only**: Never hardcode or commit real PII (names, phone numbers, email addresses, personal IDs).
- **No Faked Metrics**: Never hardcode evaluation metrics or fake test results.

## 2. Coding Standards
- **Python Version**: Target Python 3.11+.
- **Type Hints**: All functions and methods must include explicit input and return type annotations.
- **Docstrings**: Every module, class, and function must have a clear docstring explaining:
  - Purpose
  - Parameters (`Args:`)
  - Return value (`Returns:`)
  - Exceptions raised (`Raises:`)
- **Error Handling**: Use descriptive exceptions (`ValueError`, `FileNotFoundError`) with informative error messages.

## 3. Testing Requirements
- **Framework**: `pytest`.
- **Coverage**: Aim for high test coverage on core business logic (cleaner, tfidf, ranker, evaluation).
- **Structure**:
  - `tests/unit/`: Test individual functions in isolation.
  - `tests/integration/`: Test the complete ingestion-to-ranking pipeline.

## 4. Viva Defense Readiness
- Be prepared to explain:
  - Why TF-IDF with bigrams and sublinear TF was chosen.
  - How skill extraction handles multi-word skills (e.g., "machine learning").
  - Why rank metrics (NDCG, Precision@k, Spearman) are suitable for evaluation.
  - How the composite score weighting was selected and normalized.
