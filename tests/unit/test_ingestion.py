"""Unit tests for document ingestion and text extraction."""

from pathlib import Path

import pytest

from resume_screener.ingestion.exceptions import ResumeParseError
from resume_screener.ingestion.parser import (
    extract_docx,
    extract_pdf,
    extract_text,
    extract_txt,
    load_all,
)


def test_extract_pdf_valid() -> None:
    """Verify that a valid PDF resume extracts non-empty text."""
    pdf_path = Path("data/raw/resume_01.pdf")
    assert pdf_path.exists(), "Sample PDF not found"
    text = extract_pdf(pdf_path)
    assert isinstance(text, str)
    assert len(text) > 50
    assert "Morgan Davis" in text


def test_extract_docx_valid() -> None:
    """Verify that a valid DOCX resume extracts non-empty text."""
    docx_path = Path("data/raw/resume_04.docx")
    assert docx_path.exists(), "Sample DOCX not found"
    text = extract_docx(docx_path)
    assert isinstance(text, str)
    assert len(text) > 50
    assert "Casey Patel" in text


def test_extract_txt_valid() -> None:
    """Verify that a valid TXT resume extracts non-empty text."""
    txt_path = Path("data/raw/resume_15.txt")
    assert txt_path.exists(), "Sample TXT not found"
    text = extract_txt(txt_path)
    assert isinstance(text, str)
    assert len(text) > 50
    assert "Chloe Bennett" in text


def test_extract_text_dispatcher() -> None:
    """Verify extract_text routes properly by extension."""
    assert "Morgan Davis" in extract_text("data/raw/resume_01.pdf")
    assert "Casey Patel" in extract_text("data/raw/resume_04.docx")
    assert "Chloe Bennett" in extract_text("data/raw/resume_15.txt")


def test_empty_file_raises_resume_parse_error(tmp_path: Path) -> None:
    """Verify that a 0-byte file raises ResumeParseError."""
    empty_pdf = tmp_path / "empty.pdf"
    empty_pdf.touch()

    with pytest.raises(ResumeParseError) as exc_info:
        extract_pdf(empty_pdf)
    assert "empty" in str(exc_info.value).lower() or exc_info.value.reason == "empty_file"


def test_corrupt_file_raises_resume_parse_error(tmp_path: Path) -> None:
    """Verify that a corrupt non-PDF/non-DOCX file raises ResumeParseError."""
    corrupt_pdf = tmp_path / "corrupt.pdf"
    corrupt_pdf.write_bytes(b"NOT_A_VALID_PDF_HEADER_DATA_1234567890")

    with pytest.raises(ResumeParseError):
        extract_pdf(corrupt_pdf)

    corrupt_docx = tmp_path / "corrupt.docx"
    corrupt_docx.write_bytes(b"NOT_A_VALID_ZIP_PK_DATA")

    with pytest.raises(ResumeParseError):
        extract_docx(corrupt_docx)


def test_unsupported_extension_raises_resume_parse_error(tmp_path: Path) -> None:
    """Verify that unsupported extensions raise ResumeParseError."""
    bad_file = tmp_path / "resume.xyz"
    bad_file.write_text("dummy", encoding="utf-8")

    with pytest.raises(ResumeParseError) as exc_info:
        extract_text(bad_file)
    assert "unsupported" in exc_info.value.reason


def test_load_all_batch_isolation(tmp_path: Path) -> None:
    """Verify that load_all skips corrupt files and returns them in the failure list."""
    # Create 1 valid txt file and 1 corrupt pdf file
    good_file = tmp_path / "candidate_good.txt"
    good_file.write_text("Valid resume text for candidate.", encoding="utf-8")

    bad_file = tmp_path / "candidate_bad.pdf"
    bad_file.write_bytes(b"GARBAGE_CONTENT_CORRUPT")

    resumes, failed = load_all(tmp_path)

    assert "candidate_good" in resumes
    assert resumes["candidate_good"] == "Valid resume text for candidate."
    assert len(failed) == 1
    assert failed[0]["filename"] == "candidate_bad.pdf"
