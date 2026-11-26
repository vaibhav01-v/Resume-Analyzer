# Development Log (docs/dev_log.md)

## [2026-11-26] - Day 2: Synthetic Dataset & Ground-Truth Labeling Template
- Authored 3 realistic Job Descriptions in `data/sample_jds/` (`jd_01_data_scientist.txt`, `jd_02_backend_developer.txt`, `jd_03_data_analyst.txt`).
- Authored `docs/ANONYMIZATION.md` detailing ethical synthetic guidelines and PII scrubbing standards.
- Created `scripts/generate_dataset.py` generating 30 diverse synthetic resumes in `data/raw/` (20 PDF, 8 DOCX, 2 TXT) with explicit tricky test cases (synonyms, technical tokens, narrative prose, keyword stuffing, and role mismatches).
- Saved generation metadata manifest in `scripts/manifest.json` ensuring double-blind labeling integrity.
- Generated `data/labeled/labels_template.csv` containing 90 unassigned evaluation pairs and `data/labeled/LABELING_GUIDE.md` defining a 4-tier rubric.
- Added dataset integrity unit tests in `tests/unit/test_dataset.py` verifying file existence, non-emptiness, and template structure (4/4 tests passing in pytest).

- Initialized Git repository.
- Designed system architecture and directory layout following the `src/` package standard.
- Formulated `docs/SPEC.md` detailing users, inputs, outputs, mathematical formulation, and evaluation metrics.
- Formulated `AGENT_RULES.md` defining code quality standards, type hints, viva explainability, and synthetic data mandates.
- Created `pyproject.toml` and verified editable installation (`pip install -e .`).
- Verified `python -c "import resume_screener"` successfully imports `resume_screener`.
- Added `configs/skills.yaml` with categorised technical taxonomy and `sample_jds/software_engineer.txt`.
- Added `tests/fixtures/` with synthetic candidate profile.
- Verified `pytest` runs and executes smoke tests cleanly.

