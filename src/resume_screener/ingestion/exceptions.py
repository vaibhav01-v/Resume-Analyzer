"""Custom exceptions for the resume screening ingestion pipeline."""


class ResumeParseError(Exception):
    """Raised when a resume document cannot be read, parsed, or extracted."""

    def __init__(self, message: str, file_path: str = "", reason: str = ""):
        super().__init__(message)
        self.file_path = file_path
        self.reason = reason
