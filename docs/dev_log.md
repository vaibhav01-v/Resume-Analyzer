# Development Log (docs/dev_log.md)

## [2026-11-27] - Day 5: Skill Extraction, Experience Parsing & Hybrid Scoring
- **Built**:
  - Expanded `configs/skills.yaml` with ~200 categorized canonical technical and domain skills across 8 categories with alias mappings (ML, JS, Postgres, k8s, etc.).
  - Implemented skill extractor in `src/resume_screener/features/skill_extractor.py`:
    - Regex pattern matching with word boundary protections.
    - False-positive guards for short skills (`r`, `go`, `c`) to prevent matching substrings in words like `program`, `going`, or `algorithm`.
    - Section parser detecting `Required` vs `Preferred` requirements with fallback to 100% required when headers are absent.
    - Weighted skill matching with division-by-zero guards when preferred skills are absent.
  - Implemented experience parser in `src/resume_screener/features/experience.py`:
    - Regex extraction for explicit tenure statements (`5+ years`, `2.5 yrs`, `3-5 years`), date ranges (`2019 - 2023`), and `Jan 2020 - Present` using a fixed `reference_year: 2026` from `configs/config.yaml` for reproducible scoring.
    - Explicit fresher and recent-graduate detection returning 0.0 years.
    - Bounded experience fit score in $[0.0, 1.0]$ without extra credit for exceeding requirements.
    - Transparent documentation on edge-case limitations (overlapping roles, career breaks, internships).
  - Implemented hybrid composite scorer in `src/resume_screener/matching/scorer.py`:
    - Strict validation enforcing $w_1 + w_2 + w_3 = 1.0$ (configured at $0.50 / 0.35 / 0.15$).
    - `ScoringResult` structured object holding composite score, component scores, matched/missing skills, resume years, top terms, and plain-English explanation.
    - `rank_hybrid` function returning candidates sorted strictly descending.
  - Implemented transparent explanation engine in `src/resume_screener/explain/explainer.py`:
    - Template-based plain-English explanation function `build_explanation(result) -> str` (e.g., *"Strong match: covers 6/8 required skills; missing docker, kubernetes; 5.0 years vs 3.0 required."*). 100% deterministic, zero LLM dependencies.
  - Enhanced `main.py` CLI supporting `--method hybrid` (default), displaying aligned terminal breakdown tables with component scores, matched/missing skills, candidate explanations, and exporting rankings to `data/processed/rankings_<jd>_hybrid.csv`.
  - Added unit test suites in `tests/unit/test_skill_extractor.py`, `tests/unit/test_experience.py`, and `tests/unit/test_scorer.py` (48/48 tests passing in pytest).
- **Key Error-Analysis Observations & Sanity Check**:
  - *Keyword-Stuffing Gaming the Skill Dictionary*: `resume_07` demonstrated the classic vulnerability of unweighted dictionary matching: by listing 35+ buzzwords, its skill match score reached $0.92$, lifting its hybrid score despite having only assistant experience. In contrast, TF-IDF penalized it down to $0.15$.
  - *Senior Practitioners Elevated Over Academic Freshers*: In pure TF-IDF, academic freshers with dense capstone projects (`resume_04`) scored high overlap ($0.1639$). In hybrid scoring, the experience penalty ($0.00$ vs $1.00$) dropped the fresher to #8, while proven practitioners (`resume_02`, `resume_01`, `resume_05`, `resume_06`) claimed the top positions.
  - *Role Domain Separation*: For Backend (`jd_02`) and Analyst (`jd_03`), domain-specific candidates cleanly swept the top ranks, with all 6 data analyst resumes occupying ranks #1 to #5 and #7 in the Analyst JD.

## [2026-11-27] - Day 4: TF-IDF & Keyword-Count Ranking Baselines
- Implemented TF-IDF cosine similarity ranker in `src/resume_screener/features/tfidf.py` using scikit-learn's `TfidfVectorizer` (sublinear TF scaling, unigrams/bigrams, fitted on combined corpus of resumes + JD to eliminate OOV and ensure global IDF weighting).
- Implemented extraction of top shared contributing keywords for each candidate via element-wise product of JD and resume TF-IDF vectors.
- Implemented naive keyword-count baseline in `src/resume_screener/matching/baseline.py` computing unweighted token overlap.
- Built CLI runner in `main.py` supporting single JD evaluation (`--jd`, `--method`, `--top`) and matrix benchmarking (`--all` over all 3 JDs and both methods), exporting rankings to `data/processed/rankings_<jd>_<method>.csv`.
- Added unit tests in `tests/unit/test_features.py` and `tests/unit/test_baseline.py` (26/26 tests passing in pytest).
- Executed `main.py --all`: verified TF-IDF cleanly segments target role profiles to the top ranks for Data Science, Backend, and Analytics roles.

### Day 4 Error-Analysis Observations & Sanity Check Findings
- **Role Separation Sanity Check**:
  - For `jd_01_data_scientist`, all 8 Data Science resumes occupied the top 8 TF-IDF positions (`resume_02`, `resume_01`, `resume_05`, `resume_08`, `resume_06`, `resume_04`, `resume_03`, `resume_07`).
  - Irrelevant profiles sat strictly at the bottom (HR `resume_27` at #25, Teacher `resume_30` at #24, Sales `resume_29` at #29, Marketing `resume_28` at #30 with similarity < 0.02).
- **Tricky Case Analysis**:
  1. *Keyword-Stuffed Resume (`resume_07`)*: Under naive keyword overlap, `resume_07` scored in the top 10 across all 3 roles because dumping 35+ buzzwords inflates unweighted dictionary hits. Under TF-IDF, sublinear scaling ($1 + \log(\text{tf})$) and L2 vector normalization dropped `resume_07` to #8 for Data Science, below every true practitioner.
  2. *Narrative Sentence-Style Resumes (`resume_05` and `resume_21`)*: Scored exceptionally well (#3 and #2 in TF-IDF respectively). TF-IDF successfully captures semantic weight from continuous prose without requiring bullet points.
  3. *Synonym Normalization Impact*: `resume_01` (used "ML") and `resume_02` (used "machine learning") scored almost identically (#2 vs #1). Normalization strongly improved recall and prevented unfair vocabulary penalties.
- **Key Surprises for Evaluation & Viva**:
  - *TF-IDF Experience Blind Spot*: `resume_04` (Fresher, 0 yrs) ranked #6 in TF-IDF, outscoring `resume_03` (Junior, 1 yr), because dense academic capstone text provided high vocabulary overlap. This empirically proves the necessity of Day 5's dedicated experience scoring module ($w_3 \cdot S_{\text{exp}}$).
  - *Length Bias in Keyword Baseline*: Longer narrative resumes received higher scores in naive keyword matching simply due to higher unique token count, whereas TF-IDF cosine normalization neutralized this distortion.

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

