# AI-Based Resume Screening System

An explainable, modular Natural Language Processing (NLP) system designed to rank candidate resumes against job descriptions transparently. Combines semantic vector similarity, extracted technical skills matching, and candidate tenure calculation without black-box models or generative hallucinations.

---

## 🎯 Architectural Overview

The hybrid ranking score $S_{\text{hybrid}}$ is computed transparently:
$$S_{\text{hybrid}} = w_1 \cdot S_{\text{tfidf}} + w_2 \cdot S_{\text{skills}} + w_3 \cdot S_{\text{exp}}$$

- **$S_{\text{tfidf}}$**: Sublinear TF-IDF cosine similarity across unigrams and bigrams.
- **$S_{\text{skills}}$**: Exact & alias-normalized skill set matching against required and preferred JD requirements.
- **$S_{\text{exp}}$**: Continuous tenure fit matching extracted candidate years against JD minimum experience.
- **Explainability**: Every ranking produces a plain-English match rationale, matched skills (green chips), missing skills (red chips), and a stacked contribution breakdown.
- **Privacy by Design**: Raw resume text, candidate names, emails, phone numbers, and personal demographic attributes are scrubbed during preprocessing and never stored in the database.

---

## 🚀 Quick Start (Fresh Clone)

### Option A: Docker Compose (Recommended - Zero Local Setup)

Requires [Docker Desktop](https://www.docker.com/products/docker-desktop/).

```bash
# 1. Clone repository
git clone <repository-url>
cd "Sem first Project"

# 2. Build and launch backend API and frontend UI
docker compose up --build -d

# 3. Access applications:
# - Streamlit Web UI: http://localhost:8501
# - FastAPI Swagger Docs: http://127.0.0.1:8000/docs
# - API Healthcheck: http://127.0.0.1:8000/health

# Stop services
docker compose down
```

---

### Option B: Local Environment Setup

#### 1. Setup Virtual Environment & Install Dependencies

**On Linux / macOS:**
```bash
make install
```

**On Windows (PowerShell):**
```powershell
.\tasks.ps1 install
```

*(Manual setup alternative:)*
```bash
python -m venv .venv
# Windows: .\.venv\Scripts\activate
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
python -m spacy download en_core_web_sm
```

#### 2. Run the Applications

Open two terminal sessions:

**Terminal 1 — FastAPI Backend:**
```bash
# Linux/macOS:
make run-api
# Windows:
.\tasks.ps1 run-api
# Or directly:
uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```
API Documentation will be live at: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

**Terminal 2 — Streamlit Frontend:**
```bash
# Linux/macOS:
make run-ui
# Windows:
.\tasks.ps1 run-ui
# Or directly:
streamlit run frontend/app.py --server.port 8501
```
Recruiter UI will be live at: [http://localhost:8501](http://localhost:8501)

---

## 🧪 Testing and Verification

The test suite covers unit and end-to-end integration flows, including edge cases (corrupt files, unusual encodings, 0-byte inputs, concurrency, and duplicate filenames):

```bash
# Run full test suite with coverage report:
pytest --cov=src --cov=api --cov=frontend --cov-report=term-missing

# Run unit tests only:
pytest -m unit -v

# Run integration tests only:
pytest -m integration -v

# Run code style and format checks:
ruff check .
ruff format --check .
```

---

## 📊 Core API Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/health` | Healthcheck verifying API operational status and version. |
| `POST` | `/rank` | Multipart upload for JD (`jd_text` or `jd_file`) + resumes (`.pdf`, `.docx`, `.txt`). Returns ranked list with explanations. |
| `GET` | `/runs` | List past screening runs with timestamps, candidate counts, and methods. |
| `GET` | `/runs/{run_id}` | Retrieve full candidate results, score breakdowns, and explanations for a previous run. |
| `GET` | `/runs/{run_id}/export` | Download screening results as a standardized CSV report. |

---

## ⚖️ Ethics & Advisory Notice

> [!IMPORTANT]
> **Advisory Tool Only**: This software is strictly intended as a ranking aid for human recruiters and does not automate hiring decisions. Candidate names, contact details, and personal attributes are scrubbed during preprocessing. Final hiring decisions must always be made by a human reviewer in accordance with fair hiring practiceses.
