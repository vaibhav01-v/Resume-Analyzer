# AI-Based Resume Screening System

An explainable, modular Natural Language Processing (NLP) system designed to rank anonymized candidate resumes against job descriptions.

## 🎯 Goal
To provide transparent, explainable candidate ranking combining:
1. **TF-IDF Cosine Similarity** (unigrams + bigrams with sublinear TF scaling).
2. **Skill Taxonomy Extraction** (Jaccard match ratio against JD requirements).
3. **Experience Matching** (Rule-based parsing of candidate tenure vs. job requirements).

All weights and thresholds are fully configurable in `configs/config.yaml`.

---

## 📂 Repository Structure
```text
resume-screening/
├── README.md                 # Project overview and instructions
├── requirements.txt         # Minimal, pinned dependencies
├── .gitignore               # Git ignore rules
├── .env.example             # Template environment variables
├── configs/
│   └── config.yaml          # Centralized scoring weights and thresholds
├── data/
│   ├── raw/                 # Raw PDFs and DOCXs (anonymized/synthetic)
│   ├── processed/           # Parsed and cleaned text
│   └── labeled/             # Benchmark human rankings for evaluation
├── docs/
│   ├── SPEC.md              # Detailed mathematical and technical specification
│   └── dev_log.md           # Engineering changelog
├── src/resume_screener/     # Core NLP package
│   ├── ingestion/           # Document extraction (PDF, DOCX)
│   ├── preprocessing/       # PII scrubbing, tech token preservation, cleaning
│   ├── features/            # TF-IDF, skills extraction, experience parsing
│   ├── matching/            # Composite weighted scoring and ranking
│   ├── evaluation/          # Precision@k, NDCG, Spearman correlation
│   ├── explain/             # Explainability breakdown (matched vs missing skills)
│   └── utils/               # Config loaders and helpers
├── api/                     # FastAPI backend
├── frontend/                # Streamlit user interface
├── tests/
│   ├── unit/                # Unit tests for functions
│   └── integration/         # End-to-end pipeline tests
└── models/                  # Serialized vectorizers and taxonomies
```

---

## 🚀 Quick Setup

### 1. Prerequisites
- Python 3.11+
- Git

### 2. Virtual Environment Setup
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment (Windows PowerShell)
.venv\Scripts\Activate.ps1

# Activate virtual environment (Linux/macOS)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Running Tests
```bash
pytest
```
