"""Module for extracting text from resume documents (PDF, DOCX, TXT)."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Dict, List, Tuple, Union

import docx
import pdfplumber

from resume_screener.ingestion.exceptions import ResumeParseError

logger = logging.getLogger(__name__)


def extract_pdf(file_path: Union[str, Path]) -> str:
    """Extract raw text from a PDF file using pdfplumber.

    Args:
        file_path: Path to the target PDF document.

    Returns:
        Extracted plain text content concatenated across all pages.

    Raises:
        ResumeParseError: If the file is unreadable, corrupt, or contains no extractable text.
    """
    path = Path(file_path)
    if not path.exists():
        raise ResumeParseError(
            f"PDF file does not exist: {path}", file_path=str(path), reason="file_not_found"
        )
    if path.stat().st_size == 0:
        raise ResumeParseError(
            f"PDF file is empty (0 bytes): {path}", file_path=str(path), reason="empty_file"
        )

    text_pages: List[str] = []
    try:
        with pdfplumber.open(path) as pdf:
            if not pdf.pages:
                raise ResumeParseError(
                    f"PDF has no pages: {path}", file_path=str(path), reason="no_pages"
                )

            for i, page in enumerate(pdf.pages):
                page_text = page.extract_text()
                if page_text:
                    text_pages.append(page_text)
    except Exception as exc:
        if isinstance(exc, ResumeParseError):
            raise
        raise ResumeParseError(
            f"Failed to read PDF {path}: {exc}", file_path=str(path), reason=str(exc)
        ) from exc

    full_text = "\n\n".join(text_pages).strip()
    if not full_text:
        logger.warning("PDF has no extractable text (possible scanned image): %s", path)
        raise ResumeParseError(
            f"No extractable text found in PDF (possible scanned image): {path}",
            file_path=str(path),
            reason="scanned_or_empty_text",
        )

    return full_text


def extract_docx(file_path: Union[str, Path]) -> str:
    """Extract raw text from a DOCX file using python-docx, including paragraphs and tables.

    Args:
        file_path: Path to the target DOCX document.

    Returns:
        Extracted plain text content.

    Raises:
        ResumeParseError: If the file is unreadable, empty, or not a valid DOCX document.
    """
    path = Path(file_path)
    if not path.exists():
        raise ResumeParseError(
            f"DOCX file does not exist: {path}", file_path=str(path), reason="file_not_found"
        )
    if path.stat().st_size == 0:
        raise ResumeParseError(
            f"DOCX file is empty (0 bytes): {path}", file_path=str(path), reason="empty_file"
        )

    try:
        doc = docx.Document(path)
    except Exception as exc:
        raise ResumeParseError(
            f"Failed to parse DOCX file {path}: {exc}", file_path=str(path), reason=str(exc)
        ) from exc

    text_segments: List[str] = []

    # 1. Extract paragraph content
    for p in doc.paragraphs:
        cleaned = p.text.strip()
        if cleaned:
            text_segments.append(cleaned)

    # 2. Extract table cell content
    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if row_cells:
                text_segments.append(" | ".join(row_cells))

    full_text = "\n".join(text_segments).strip()
    if not full_text:
        raise ResumeParseError(
            f"DOCX file contains no text content: {path}",
            file_path=str(path),
            reason="empty_document",
        )

    return full_text


def extract_txt(file_path: Union[str, Path]) -> str:
    """Extract raw text from a plain text file with UTF-8 and safe fallback decoding.

    Args:
        file_path: Path to the target TXT document.

    Returns:
        Extracted text content.

    Raises:
        ResumeParseError: If the file does not exist or is empty.
    """
    path = Path(file_path)
    if not path.exists():
        raise ResumeParseError(
            f"TXT file does not exist: {path}", file_path=str(path), reason="file_not_found"
        )
    if path.stat().st_size == 0:
        raise ResumeParseError(
            f"TXT file is empty (0 bytes): {path}", file_path=str(path), reason="empty_file"
        )

    try:
        return path.read_text(encoding="utf-8").strip()
    except UnicodeDecodeError:
        try:
            return path.read_text(encoding="latin-1").strip()
        except Exception as exc:
            raise ResumeParseError(
                f"Failed to decode text file {path}: {exc}",
                file_path=str(path),
                reason="encoding_error",
            ) from exc


def extract_text(file_path: Union[str, Path]) -> str:
    """Detect file format by extension and route to the corresponding document parser.

    Supported extensions: .pdf, .docx, .txt

    Args:
        file_path: Path to the input resume file.

    Returns:
        Extracted plain text content.

    Raises:
        ResumeParseError: If file is unsupported, corrupt, empty, or unparseable.
    """
    path = Path(file_path)
    suffix = path.suffix.lower()

    if suffix == ".pdf":
        return extract_pdf(path)
    elif suffix == ".docx":
        return extract_docx(path)
    elif suffix == ".txt":
        return extract_txt(path)
    else:
        raise ResumeParseError(
            f"Unsupported file extension '{suffix}' for file: {path}. Supported: .pdf, .docx, .txt",
            file_path=str(path),
            reason="unsupported_extension",
        )


def load_all(folder_path: Union[str, Path]) -> Tuple[Dict[str, str], List[Dict[str, str]]]:
    """Batch-load and parse all supported resume documents from a directory.

    Catches individual document failures without crashing the entire batch.

    Args:
        folder_path: Path to directory containing resume files.

    Returns:
        A tuple of:
            - dict: Mapping resume_id (filename without extension) to extracted raw text.
            - list: List of dicts describing failed files with keys 'filename' and 'reason'.
    """
    folder = Path(folder_path)
    resumes: Dict[str, str] = {}
    failed_files: List[Dict[str, str]] = []

    if not folder.exists() or not folder.is_dir():
        logger.error("Target folder does not exist or is not a directory: %s", folder)
        return resumes, [{"filename": str(folder), "reason": "directory_not_found"}]

    supported_suffixes = {".pdf", ".docx", ".txt"}
    candidates = sorted(
        [f for f in folder.iterdir() if f.is_file() and f.suffix.lower() in supported_suffixes]
    )

    for file_path in candidates:
        resume_id = file_path.stem
        try:
            text = extract_text(file_path)
            resumes[resume_id] = text
        except ResumeParseError as rpe:
            logger.warning("Skipping bad resume %s: %s", file_path.name, rpe.reason)
            failed_files.append({"filename": file_path.name, "reason": rpe.reason or str(rpe)})
        except Exception as exc:
            logger.warning("Unexpected error parsing %s: %s", file_path.name, exc)
            failed_files.append({"filename": file_path.name, "reason": str(exc)})

    return resumes, failed_files
