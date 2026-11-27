# Bug and Hardening Log (Day 9)

This document records the edge cases, bugs, and concurrency challenges discovered during the Day 9 audit, along with root cause analysis, code fixes, and covering regression tests.

---

### Bug 1: Duplicate Filename Collision in Multipart Request
- **Severity**: Medium
- **Symptom**: When a recruiter submitted multiple resumes sharing identical filenames (e.g. two candidates both naming their submission `resume.txt` or `cv.pdf`), the temporary directory extraction overwrote the first file with the second. Consequently, only the second candidate was scored, and the first was silently dropped.
- **Root Cause**: `api/services.py` saved uploads using `sanitize_filename(r_file.filename)` directly as the destination filename without checking if the filename was already used within the current request batch.
- **Fix**: Implemented in-flight filename deduplication using a `used_filenames: Set[str]` set. If a filename is already seen, an indexed suffix `_{idx}` is appended (e.g. `resume_2.txt`) before writing to disk.
- **Covering Test**: `tests/integration/test_api_edge_cases.py::test_duplicate_filenames_in_one_request`

---

### Bug 2: Non-Deterministic Tie-Breaking for Equal-Score Resumes
- **Severity**: Low
- **Symptom**: When multiple candidates received identical composite scores, their ranked order was non-deterministic across executions, depending on dictionary hash iteration. In addition, using Python's standard `sort(reverse=True)` on a tuple `(score, resume_id)` caused candidate IDs to sort in reverse alphabetical order (Z to A) rather than conventional ascending order (A to Z).
- **Root Cause**: Sorting in `src/resume_screener/matching/scorer.py` lacked explicit secondary and tertiary tie-breaking keys with consistent polarity.
- **Fix**: Replaced comparator in `rank_hybrid` with a multi-key tuple using score negation for ascending stability:
  ```python
  scored_candidates.sort(
      key=lambda x: (-x.final_score, -x.skill_score, -x.experience_score, x.resume_id)
  )
  ```
  This guarantees highest `final_score` first, followed by `skill_score`, `experience_score`, and deterministic alphabetical tie-break (`resume_id` A to Z).
- **Covering Test**: `tests/unit/test_hardening_cases.py::test_identical_resumes_deterministic_tie_breaking`

---

### Bug 3: Database Contention & Lifespan Isolation in FastAPI Tests
- **Severity**: Medium
- **Symptom**: Integration tests executing concurrent `TestClient` sessions risked database lock contention on the global `"data/screening.db"` file, and reloading the spaCy pipeline inside every test lifespan caused significant test suite latency.
- **Root Cause**: `api.main:lifespan` executed `init_db()` against the hardcoded default database path without consulting application instance state overrides.
- **Fix**:
  1. Updated `api.main:create_app` to accept an optional `db_path: Optional[str]`, stored on `app.state.db_path`.
  2. Updated `lifespan` to invoke `init_db(db_path=getattr(app.state, "db_path", None))`.
  3. Cached the loaded spaCy model globally across lifespan cycles (`_CACHED_NLP`) so tests reuse the warm in-memory model rather than reloading `en_core_web_sm` from disk on every client instantiation.
- **Covering Test**: `tests/integration/test_api_edge_cases.py::test_concurrent_screening_requests`

---

### Bug 4: Empty Vocabulary & Out-of-Taxonomy Graceful Degradation
- **Severity**: Low
- **Symptom**: Resumes consisting entirely of non-English symbols, non-technical vocations, or zero matchable keywords could trigger division-by-zero or empty vector errors during cosine similarity or skill ratio calculations.
- **Root Cause**: Strict set intersection and TF-IDF matrix generation needed explicit fallback checks when vocabulary overlap is zero.
- **Fix**: Verified and hardened `skill_extractor.py`, `experience.py`, and `tfidf.py` to ensure zero division is caught and returns float `0.0` safely. Default minimum JD experience defaults to `1.0` year when unstated.
- **Covering Tests**:
  - `tests/unit/test_hardening_cases.py::test_jd_with_no_recognizable_skills`
  - `tests/unit/test_hardening_cases.py::test_jd_with_no_experience_requirement`
  - `tests/unit/test_hardening_cases.py::test_resume_with_no_skills_found`
  - `tests/unit/test_hardening_cases.py::test_empty_vocabulary_tfidf_fallback`
  - `tests/unit/test_hardening_cases.py::test_single_resume_batch`
