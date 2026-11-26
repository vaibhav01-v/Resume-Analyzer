"""Module for extracting text from resume documents (PDF, DOCX)."""

from pathlib import Path
from typing import Union


def extract_text_from_pdf(file_path: Union[str, Path]) -> str:
    """Extract raw text from a PDF file using pdfplumber.

    Args:
        file_path: Path to the target PDF document.

    Returns:
        Extracted plain text content as a single string.

    Raises:
        FileNotFoundError: If the specified file does not exist.
        ValueError: If the file is not a valid PDF or is unreadable.
    """
    pass


def extract_text_from_docx(file_path: Union[str, Path]) -> str:
    """Extract raw text from a DOCX file using python-docx.

    Args:
        file_path: Path to the target DOCX document.

    Returns:
        Extracted plain text content concatenated from document paragraphs.

    Raises:
        FileNotFoundError: If the specified file does not exist.
        ValueError: If the file is not a valid DOCX document.
    """
    pass


def extract_text(file_path: Union[str, Path]) -> str:
    """Detect file format and route to the corresponding document parser.

    Args:
        file_path: Path to the input file (PDF or DOCX).

    Returns:
        Extracted plain text content.

    Raises:
        ValueError: If the file format is unsupported.
    """
    pass
