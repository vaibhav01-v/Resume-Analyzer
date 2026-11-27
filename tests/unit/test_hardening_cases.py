"""Comprehensive edge-case tests for ingestion, preprocessing, scoring, and components."""

import pytest

from frontend.components import get_tier_label_and_color
from resume_screener.explain.explainer import compute_score_breakdown
from resume_screener.features.experience import extract_jd_min_years
from resume_screener.features.skill_extractor import (
    extract_jd_requirements,
    extract_skills,
    skill_match_score,
)
from resume_screener.features.tfidf import rank_tfidf
from resume_screener.ingestion.exceptions import ResumeParseError
from resume_screener.ingestion.parser import extract_text
from resume_screener.matching.scorer import rank_hybrid
from resume_screener.preprocessing.cleaner import preprocess_document

pytestmark = pytest.mark.unit


# ---------------------------------------------------------
# 1. Ingestion & Preprocessing Edge Cases
# ---------------------------------------------------------


def test_0_byte_txt_file(tmp_path):
    """0-byte text file should raise ResumeParseError."""
    p = tmp_path / "empty.txt"
    p.write_text("", encoding="utf-8")
    with pytest.raises(ResumeParseError, match="empty"):
        extract_text(p)


def test_0_byte_pdf_file(tmp_path):
    """0-byte PDF file should raise ResumeParseError."""
    p = tmp_path / "zero.pdf"
    p.write_bytes(b"")
    with pytest.raises(ResumeParseError, match="empty"):
        extract_text(p)


def test_corrupt_pdf_file(tmp_path):
    """Corrupt PDF byte sequence should raise ResumeParseError."""
    p = tmp_path / "corrupt.pdf"
    p.write_bytes(b"%PDF-1.4 header without trailer or root objects")
    with pytest.raises(ResumeParseError, match="Failed to read PDF"):
        extract_text(p)


def test_unusual_encoding_txt_file(tmp_path):
    """Text file with Latin-1/CP1252 characters should be safely handled."""
    p = tmp_path / "encoded.txt"
    # Write characters with accents in latin-1
    p.write_bytes("René Müller - Data Scientist, Zurich\nSkills: Python, ML.".encode("latin-1"))
    text = extract_text(p)
    assert "René" in text or "Data Scientist" in text


def test_non_english_and_symbols_only():
    """Text with only non-English characters or math symbols should not crash preprocessing."""
    symbols = "∑ ∏ ∫ ∮ ∇ ⊕ ⊗ ⊥ ⊨ ⊩ ∎ 0123456789 !@#$%^&*()_+"
    clean, tokens = preprocess_document(symbols)
    # Should safely clean without throwing NaN or crashing
    assert isinstance(clean, str)
    assert isinstance(tokens, list)

    chinese_text = "你好世界，数据科学家，Python机器学习开发"
    clean_c, tokens_c = preprocess_document(chinese_text)
    assert isinstance(clean_c, str)


def test_extremely_large_document():
    """Document with 300 repetitive lines should preprocess quickly without memory error."""
    large_text = (
        "Senior Data Scientist with 10 years experience in Python and Machine Learning.\n" * 300
    )
    clean, tokens = preprocess_document(large_text)
    assert len(tokens) > 200
    assert "python" in tokens or "machine learning" in clean


# ---------------------------------------------------------
# 2. Scoring Edge Cases
# ---------------------------------------------------------


def test_jd_with_no_recognizable_skills():
    """JD mentioning no technical skills in dictionary should not divide by zero."""
    jd_no_skills = "We are seeking a great cultural fit team player who communicates well and attends standups."
    reqs = extract_jd_requirements(jd_no_skills)
    assert len(reqs["required"]) == 0
    assert len(reqs["preferred"]) == 0

    # Match score with 0 requirements should return 0.0 or baseline without ZeroDivisionError
    score, matched, missing = skill_match_score({"python"}, reqs["required"], reqs["preferred"])
    assert score == 0.0
    assert missing == []


def test_jd_with_no_experience_requirement():
    """JD without an explicit experience clause defaults to 1.0 year minimum."""
    jd_no_exp = "Software Engineer with Python, Docker, and PostgreSQL skills."
    min_years = extract_jd_min_years(jd_no_exp)
    assert min_years == 1.0  # Safe default from experience module


def test_resume_with_no_skills_found():
    """Candidate with zero technical skills should receive 0 skill match score."""
    res_no_skills = (
        "Historical researcher focusing on ancient Roman architecture and classical archaeology."
    )
    skills = extract_skills(res_no_skills)
    # Ensure no technical skills hallucinated
    assert len(skills) == 0

    score, matched, missing = skill_match_score(skills, {"python", "sql"})
    assert score == 0.0
    assert len(missing) == 2


def test_identical_resumes_deterministic_tie_breaking():
    """Identical resumes must have stable, deterministic tie-breaking by resume_id."""
    clean_jd = "python docker sql"
    raw_jd = "Python Engineer with Docker and SQL. 3 years experience."

    identical_clean = "python developer docker sql experience"
    identical_raw = "Alice Smith - 3 years experience in Python, Docker, SQL."

    resumes_clean = {
        "candidate_z.pdf": identical_clean,
        "candidate_a.pdf": identical_clean,
        "candidate_m.pdf": identical_clean,
    }
    resumes_raw = {
        "candidate_z.pdf": identical_raw,
        "candidate_a.pdf": identical_raw,
        "candidate_m.pdf": identical_raw,
    }

    results = rank_hybrid(clean_jd, resumes_clean, raw_resumes=resumes_raw, raw_jd_text=raw_jd)
    # Scores must all be equal
    scores = [r.final_score for r in results]
    assert len(set(scores)) == 1

    # Order must be alphabetical tie-break: a, m, z
    ranked_ids = [r.resume_id for r in results]
    assert ranked_ids == ["candidate_a.pdf", "candidate_m.pdf", "candidate_z.pdf"]


def test_single_resume_batch():
    """Ranking a single resume batch (n=1) should not fail vectorizer fitting."""
    clean_jd = "python machine learning"
    raw_jd = "Python Data Scientist. 2 years experience."
    clean_res = {"solo.pdf": "python machine learning specialist"}
    raw_res = {"solo.pdf": "Solo - 3 years experience with Python and Machine Learning."}

    results = rank_hybrid(clean_jd, clean_res, raw_resumes=raw_res, raw_jd_text=raw_jd)
    assert len(results) == 1
    assert results[0].resume_id == "solo.pdf"
    assert results[0].final_score > 0.5


def test_empty_vocabulary_tfidf_fallback():
    """If document contains only words outside vocabulary, TF-IDF returns 0.0 without crash."""
    sims = rank_tfidf("python machine learning", {"blank.pdf": "qwerty asdfgh zxcvbn"})
    assert len(sims) == 1
    assert sims[0]["resume_id"] == "blank.pdf"
    assert sims[0]["score"] == 0.0


# ---------------------------------------------------------
# 3. Explainability and Component Edge Cases
# ---------------------------------------------------------


def test_tier_badge_classification_bounds():
    """Check edge boundaries for tier classification."""
    label_high, _, _ = get_tier_label_and_color(0.70)
    assert label_high == "Strong Match"

    label_mid, _, _ = get_tier_label_and_color(0.45)
    assert label_mid == "Moderate Match"

    label_low, _, _ = get_tier_label_and_color(0.449)
    assert label_low == "Weak Match"


def test_compute_score_breakdown():
    """compute_score_breakdown outputs correct sum matching final_score."""
    res_dict = {
        "tfidf_score": 0.80,
        "skill_score": 0.60,
        "experience_score": 1.00,
    }
    weights = {"w1_tfidf": 0.50, "w2_skills": 0.35, "w3_experience": 0.15}
    breakdown = compute_score_breakdown(res_dict, weights=weights)
    # 0.5*0.8 + 0.35*0.6 + 0.15*1.0 = 0.40 + 0.21 + 0.15 = 0.76
    assert abs(breakdown["tfidf_contribution"] - 0.40) < 1e-4
    assert abs(breakdown["skill_contribution"] - 0.21) < 1e-4
    assert abs(breakdown["experience_contribution"] - 0.15) < 1e-4
    assert abs(breakdown["total_score"] - 0.76) < 1e-4
