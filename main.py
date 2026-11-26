"""Main entry point for AI Resume Screening System CLI."""

import argparse
import sys
from pathlib import Path


def main() -> int:
    """CLI entrypoint to screen resumes against a given job description."""
    parser = argparse.ArgumentParser(
        description="AI-Based Resume Screening System - Command Line Interface"
    )
    parser.add_argument(
        "--jd",
        type=str,
        help="Path to job description text file",
        default="sample_jds/software_engineer.txt",
    )
    parser.add_argument(
        "--resumes",
        type=str,
        help="Path to directory containing resume documents (PDF/DOCX)",
        default="data/raw",
    )
    parser.add_argument(
        "--top-k",
        type=int,
        help="Number of top candidates to display",
        default=5,
    )

    args = parser.parse_args()
    print(f"AI Resume Screener initialized. Screening resumes from '{args.resumes}' against JD '{args.jd}'...")
    return 0


if __name__ == "__main__":
    sys.exit(main())
