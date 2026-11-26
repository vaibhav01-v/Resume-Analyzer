# Development Log (docs/dev_log.md)

## [2026-11-26] - Day 1: Project Setup & Baseline Verification
- Initialized Git repository.
- Designed system architecture and directory layout following the `src/` package standard.
- Formulated `docs/SPEC.md` detailing users, inputs, outputs, mathematical formulation, and evaluation metrics.
- Formulated `AGENT_RULES.md` defining code quality standards, type hints, viva explainability, and synthetic data mandates.
- Created `pyproject.toml` and verified editable installation (`pip install -e .`).
- Verified `python -c "import resume_screener"` successfully imports `resume_screener`.
- Added `configs/skills.yaml` with categorised technical taxonomy and `sample_jds/software_engineer.txt`.
- Added `tests/fixtures/` with synthetic candidate profile.
- Verified `pytest` runs and executes smoke tests cleanly.

