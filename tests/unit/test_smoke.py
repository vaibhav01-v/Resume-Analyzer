"""Initial smoke test verifying that the package installs and imports correctly."""

import resume_screener


def test_package_import() -> None:
    """Verify package version is defined."""
    assert resume_screener.__version__ == "0.1.0"
