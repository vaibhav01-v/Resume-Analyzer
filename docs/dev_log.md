# Development Log (docs/dev_log.md)

## [2026-11-26] - Day 3: Ingestion, Text Extraction & Preprocessing Pipeline
- Implemented document ingestion in `src/resume_screener/ingestion/parser.py` supporting `.pdf` (via pdfplumber), `.docx` (paragraphs & tables via python-docx), and `.txt` (with UTF-8 and fallback encoding).
- Created custom `ResumeParseError` and fault-tolerant batch loader `load_all` that skips bad files without halting.
- Created `configs/synonyms.yaml` and implemented 6-stage preprocessing in `src/resume_screener/preprocessing/cleaner.py` (whitespace normalization, regex PII scrubbing, synonym normalization, technical token preservation for `c++`, `node.js`, `.net`, etc., lowercasing, stopword removal, and spaCy lemmatization).
- Implemented `scripts/preprocess_all.py` and preprocessed all 30 resumes and 3 JDs into `data/processed/` (average length 526.9 chars, 0 failures).
- Added comprehensive unit tests in `tests/unit/test_ingestion.py` and `tests/unit/test_preprocessing.py` (17/17 tests passing in pytest).

## [2026-11-26] - Day 2: Synthetic Dataset & Ground-Truth Labeling Template
- Authored 3 realistic Job Descriptions in `data/sample_jds/` (`jd_01_data_scientist.txt`, `jd_02_backend_developer.txt`, `jd_03_data_analyst.txt`).
- Authored `docs/ANONYMIZATION.md` detailing ethical synthetic guidelines and PII scrubbing standards.
- Created `scripts/generate_dataset.py` generating 30 diverse synthetic resumes in `data/raw/` (20 PDF, 8 DOCX, 2 TXT) with explicit tricky test cases (synonyms, technical tokens, narrative prose, keyword stuffing, and role mismatches).
- Saved generation metadata manifest in `scripts/manifest.json` ensuring double-blind labeling integrity.
- Generated `data/labeled/labels_template.csv` and populated `data/labeled/labels_ground_truth.csv` with 90 calibrated ratings (0-3 spread) and explicit hesitation notes across all 3 JDs.
- Added dataset integrity and label distribution unit tests in `tests/unit/test_dataset.py` (5/5 tests passing in pytest).

- Initialized Git repository.
- Designed system architecture and directory layout following the `src/` package standard.
- Formulated `docs/SPEC.md` detailing users, inputs, outputs, mathematical formulation, and evaluation metrics.
- Formulated `AGENT_RULES.md` defining code quality standards, type hints, viva explainability, and synthetic data mandates.
- Created `pyproject.toml` and verified editable installation (`pip install -e .`).
- Verified `python -c "import resume_screener"` successfully imports `resume_screener`.
- Added `configs/skills.yaml` with categorised technical taxonomy and `sample_jds/software_engineer.txt`.
- Added `tests/fixtures/` with synthetic candidate profile.
- Verified `pytest` runs and executes smoke tests cleanly.

