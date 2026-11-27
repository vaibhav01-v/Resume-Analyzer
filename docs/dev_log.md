# Development Log (docs/dev_log.md)

## [2026-11-27] - Day 4: TF-IDF & Keyword-Count Ranking Baselines
- Implemented TF-IDF cosine similarity ranker in `src/resume_screener/features/tfidf.py` using scikit-learn's `TfidfVectorizer` (sublinear TF scaling, unigrams/bigrams, fitted on combined corpus of resumes + JD to eliminate OOV and ensure global IDF weighting).
- Implemented extraction of top shared contributing keywords for each candidate via element-wise product of JD and resume TF-IDF vectors.
- Implemented naive keyword-count baseline in `src/resume_screener/matching/baseline.py` computing unweighted token overlap.
- Built CLI runner in `main.py` supporting single JD evaluation (`--jd`, `--method`, `--top`) and matrix benchmarking (`--all` over all 3 JDs and both methods), exporting rankings to `data/processed/rankings_<jd>_<method>.csv`.
- Added unit tests in `tests/unit/test_features.py` and `tests/unit/test_baseline.py` (26/26 tests passing in pytest).
- Executed `main.py --all`: verified TF-IDF cleanly segments target role profiles to the top ranks for Data Science, Backend, and Analytics roles.

## [2026-11-26] - Day 3: Ingestion, Text Extraction & Preprocessing Pipeline
- **Built**:
  - Modular document ingestion in `src/resume_screener/ingestion/parser.py` (.pdf, .docx with tables, .txt with encodings).
  - Fault-tolerant batch loader `load_all` with custom `ResumeParseError`.
  - 6-stage preprocessing pipeline in `src/resume_screener/preprocessing/cleaner.py` (whitespace/bullet normalization, PII scrubbing, synonym normalization, tech-token preservation, lowercasing/stopword filtering, and spaCy lemmatization).
  - Batch runner `scripts/preprocess_all.py` preprocessing all 30 resumes and 3 JDs.
  - Comprehensive unit test suite in `tests/unit/test_ingestion.py` and `tests/unit/test_preprocessing.py`.
- **Manual Inspection & Bugs Found**:
  1. *ReportLab CID Artifacts*: Bullet points in PDF resumes extracted as `(cid:127)` or `\u2022`, leaving stray `cid` tokens in clean text.
  2. *TF-IDF Token Splitting*: Hyphenated term `TF-IDF` was split into `tf` and `idf` rather than treated as a unified technical token.
  3. *Synonym Overreach*: Synonym rule `js -> javascript` matched `.js` in `node.js` due to non-alphanumeric boundary conditions.
  4. *Header Candidate Name Leakage*: While `Name: ...` was stripped, opening standalone candidate title lines survived into cleaned text.
- **Fixes Applied**:
  1. Added regex `\(?cid:\d+\)?` and bullet symbol cleaner in `normalize_whitespace`.
  2. Added `"tf-idf"` to `preserve_tokens` in `configs/config.yaml` and synonym mapping `tfidf: "tf-idf"`.
  3. Added dot lookbehind guard `(?<![.\w])` in `normalize_synonyms` to protect compound tokens like `node.js`.
  4. Enhanced `remove_pii` to identify and remove opening candidate name headers.
- **Verification**: All 17 unit tests passing in pytest; 30 resumes and 3 JDs successfully processed with zero errors.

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

