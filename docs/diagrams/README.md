# Architectural and Process Diagrams

This directory contains formal system diagrams for the AI Resume Screening & Ranking project. Each diagram is provided in both source Mermaid format (`.mmd`) and embedded below for direct viewing in Markdown viewers.

---

## 1. System Architecture (`01_system_architecture.mmd`)
Illustrates the three-tier architecture: Streamlit Frontend, FastAPI Service Layer, Core Hybrid Pipeline, and SQLite Persistence.

```mermaid
flowchart TD
    subgraph CLIENT["Client Layer (Port 8501)"]
        UI[Streamlit Web App<br/>frontend/app.py]
        P1[Screen Page<br/>pages/1_Screen.py]
        P2[History Page<br/>pages/2_History.py]
        COMP[UI Components<br/>components.py]
        API_CLI[HTTP API Client<br/>api_client.py]
        UI --> P1 & P2
        P1 & P2 --> COMP
        P1 & P2 --> API_CLI
    end

    subgraph BACKEND["FastAPI Service Layer (Port 8000)"]
        API[FastAPI Application<br/>api/main.py]
        ROUTER[Endpoints<br/>/rank, /runs, /export, /health]
        MIDDLEWARE[CORS & Error Handlers]
        SCHEMAS[Pydantic Models<br/>RankResponse, CandidateDetail]
        API --> ROUTER
        ROUTER --> MIDDLEWARE
        ROUTER --> SCHEMAS
    end

    subgraph PIPELINE["Core Scoring & NLP Engine (src/)"]
        PIPE[ResumeScreeningPipeline<br/>src/pipeline.py]
        INGEST[Ingestion Engine<br/>src/ingestion.py]
        PREPROC[Preprocessor & PII Stripper<br/>src/preprocessing.py]
        TFIDF[TF-IDF Matcher<br/>src/tfidf_matcher.py]
        SKILLS[Skill Extractor<br/>src/skill_extractor.py]
        EXP[Experience Parser<br/>src/experience_parser.py]
        HYBRID[Hybrid Scorer<br/>src/hybrid_scorer.py]
        EXPLAIN[Explanation Generator<br/>src/explainer.py]

        PIPE --> INGEST --> PREPROC
        PREPROC --> TFIDF & SKILLS & EXP
        TFIDF & SKILLS & EXP --> HYBRID
        HYBRID --> EXPLAIN
    end

    subgraph DATA["Data & Persistence Layer"]
        DB[(SQLite Database<br/>data/screening.db)]
        TAXONOMY[Skill Taxonomy<br/>data/skill_taxonomy.json]
        CONFIG[System Config<br/>configs/config.yaml]
    end

    API_CLI -- "HTTP / JSON (REST)" --> API
    ROUTER --> PIPE
    ROUTER --> DB
    SKILLS --> TAXONOMY
    PIPE --> CONFIG
```

---

## 2. Pipeline Data Flow (`02_pipeline_data_flow.mmd`)
Traces data transformation from multi-format input documents through text cleaning, feature extraction, sub-score computation, and final deterministic ranking.

```mermaid
flowchart TD
    subgraph INGESTION["1. Document Ingestion"]
        A[Resume File<br/>.pdf / .docx / .txt] --> B{File Extension}
        B -->|.pdf| C1[pypdf / pdfplumber]
        B -->|.docx| C2[python-docx]
        B -->|.txt| C3[UTF-8 / chardet Reader]
        C1 --> D[Raw Text Extraction]
        C2 --> D
        C3 --> D
        D --> E{Text Extracted?}
        E -->|No / Scanned| E1[IngestionError: Empty / Unreadable]
        E -->|Yes| F[Raw Resume Text]
    end

    subgraph PREPROCESSING["2. Text Cleaning & Normalization"]
        F --> G[Regex Cleaning<br/>Strip URLs, Emails, Phone Nos, Symbols]
        G --> H[spaCy en_core_web_sm<br/>Tokenization, Lemmatization, Stopword Removal]
        H --> I[Normalized Clean Text]
    end

    subgraph FEATURES["3. Feature Extraction"]
        I --> J1[TF-IDF Vectorizer<br/>N-grams 1-2, sublinear tf]
        F --> J2[Skills Extractor<br/>spaCy PhraseMatcher on skill_taxonomy.json]
        F --> J3[Experience Parser<br/>Regex year patterns & graduation heuristic]

        JD_Raw[Job Description] --> JD_Clean[Cleaned JD]
        JD_Clean --> J1
        JD_Raw --> JD_Skills[Target Skills & Required/Preferred]
        JD_Raw --> JD_Exp[Target Min Experience]
    end

    subgraph SCORING["4. Multi-Component Scoring"]
        J1 --> K1[Cosine Similarity<br/>Score range: 0.0 - 1.0]
        J2 & JD_Skills --> K2[Skill Overlap Score<br/>Weighted Required: 0.8 / Preferred: 0.2]
        J3 & JD_Exp --> K3[Experience Fit Score<br/>Ratio min exp, capped at 1.0]
    end

    subgraph HYBRID["5. Hybrid Synthesis & Ranking"]
        K1 -->|w1 = 0.00| L[Composite Score Calculator<br/>Score = w1*TFIDF + w2*Skills + w3*Exp]
        K2 -->|w2 = 0.70| L
        K3 -->|w3 = 0.30| L
        L --> M[Deterministic Stable Sorter<br/>Sort by: Final Score DESC, Resume ID ASC]
        M --> N[Tier Classification<br/>Strong: >=0.70 | Moderate: >=0.45 | Weak: <0.45]
        N --> O[Ranked Candidates & Score Breakdown]
    end
```

---

## 3. Use Case Diagram (`03_use_case_diagram.mmd`)
Outlines the recruiter interactions supported by the application.

```mermaid
flowchart LR
    Recruiter((Recruiter / HR User))

    subgraph SYSTEM["Resume Screening System"]
        UC1([Submit Job Description<br/>Paste text or upload file])
        UC2([Upload Batch of Resumes<br/>PDF, DOCX, TXT])
        UC3([Select Ranking Method<br/>Hybrid, TF-IDF, Keyword])
        UC4([Trigger Screening & Ranking])
        UC5([View Ranked Results & Tier Badges])
        UC6([Inspect Per-Candidate Detail<br/>Score breakdown, skills match, experience])
        UC7([Export Results to CSV])
        UC8([Browse Past Screening Runs])
        UC9([Review Bias & Fairness Disclaimer])
    end

    Recruiter --> UC1
    Recruiter --> UC2
    Recruiter --> UC3
    Recruiter --> UC4
    Recruiter --> UC5
    Recruiter --> UC6
    Recruiter --> UC7
    Recruiter --> UC8
    Recruiter --> UC9
```

---

## 4. Sequence Diagram: `POST /rank` (`04_sequence_rank_request.mmd`)
Details the exact execution path across the UI, API, Core Pipeline, and SQLite DB when ranking a batch.

```mermaid
sequenceDiagram
    autonumber
    actor Recruiter as Recruiter (User)
    participant UI as Streamlit UI (Browser)
    participant Client as api_client.py
    participant FastAPI as FastAPI (/rank Endpoint)
    participant Core as ResumeScreeningPipeline
    participant DB as SQLite DB (screening.db)

    Recruiter->>UI: Selects JD, uploads resumes, chooses method ('hybrid'), clicks 'Rank'
    UI->>UI: Validate file sizes & non-empty inputs
    UI->>Client: rank_resumes(jd_text, files, method, top_k)
    Client->>FastAPI: POST /rank (multipart/form-data: jd_text, files, method, top_k)

    FastAPI->>FastAPI: Enforce limits (max 50 files, 5MB per file, valid extensions)
    FastAPI->>Core: screen_batch(jd_text, files, method)

    loop For each resume file
        Core->>Core: Ingest file (pypdf / python-docx / txt)
        Core->>Core: Clean text & remove PII (spaCy, regex)
        Core->>Core: Extract features (TF-IDF, PhraseMatcher skills, regex exp)
        Core->>Core: Compute sub-scores (cosine sim, weighted skills, exp fit)
        Core->>Core: Compute hybrid composite score & tier
    end

    Core->>Core: Deterministic sort (score DESC, filename ASC)
    Core-->>FastAPI: Return RankingBatchResult (ranked candidates + failed files)

    FastAPI->>DB: INSERT INTO runs (id, created_at, method, jd_text, total_resumes, successful_count, failed_count)
    FastAPI->>DB: INSERT INTO candidates (run_id, resume_id, rank, score, tier, breakdown_json, skills_json)
    FastAPI-->>Client: 200 OK (JSON with run_id, ranked list, failed list, summary)

    Client-->>UI: Return parsed RankResponse
    UI->>UI: Save to st.session_state
    UI->>Recruiter: Render summary metrics, ranked table, interactive detail expanders
```

---

## 5. Database Entity-Relationship Diagram (`05_database_schema_er.mmd`)
Displays the normalized schema in `data/screening.db` storing run history and candidate audit trails.

```mermaid
erDiagram
    RUNS ||--o{ CANDIDATES : contains
    RUNS ||--o{ FAILED_FILES : records

    RUNS {
        TEXT id PK "UUID string, e.g. 550e8400-e29b-41d4-a716-446655440000"
        TEXT created_at "ISO 8601 timestamp (UTC)"
        TEXT method "Screening method: 'hybrid', 'tfidf', or 'keyword'"
        TEXT jd_text "Full raw text of the Job Description"
        INTEGER total_resumes "Total number of files submitted in batch"
        INTEGER successful_count "Number of resumes successfully processed"
        INTEGER failed_count "Number of files skipped due to ingestion errors"
    }

    CANDIDATES {
        INTEGER id PK "Auto-increment primary key"
        TEXT run_id FK "References RUNS(id) ON DELETE CASCADE"
        TEXT resume_id "Filename of the candidate resume"
        INTEGER rank "Deterministic rank position (1 to N)"
        REAL final_score "Composite or method score (0.0 to 1.0)"
        TEXT tier "Classification: 'Strong', 'Moderate', or 'Weak'"
        REAL tfidf_score "Cosine similarity score (0.0 to 1.0)"
        REAL skill_score "Skill overlap score (0.0 to 1.0)"
        REAL exp_score "Experience fit score (0.0 to 1.0)"
        REAL exp_years "Parsed years of experience"
        TEXT matched_skills "JSON array of matched skill strings"
        TEXT missing_skills "JSON array of missing required/preferred skills"
        TEXT top_terms "JSON array of top distinctive TF-IDF keywords"
        TEXT explanation "Human-readable textual explanation of the score"
    }

    FAILED_FILES {
        INTEGER id PK "Auto-increment primary key"
        TEXT run_id FK "References RUNS(id) ON DELETE CASCADE"
        TEXT filename "Filename of the rejected or unreadable file"
        TEXT reason "Specific failure description (e.g. Empty file, scanned PDF)"
    }
```

---

## 6. Hybrid Scoring Formula (`06_hybrid_scoring_formula.mmd`)
Illustrates how sub-scores are computed, weighted with the optimal parameters, and mapped to tiers.

```mermaid
flowchart TD
    subgraph INPUTS["Input Document Features"]
        JD[Job Description Features]
        CV[Resume Features]
    end

    subgraph SUB_SCORES["Individual Component Scoring (Normalized 0.0 - 1.0)"]
        JD & CV --> TFIDF["1. TF-IDF Cosine Similarity S_tfidf<br/>S_tfidf = (v_jd · v_cv) / (||v_jd|| * ||v_cv||)"]
        JD & CV --> SKILL["2. Weighted Skill Overlap S_skill<br/>S_skill = 0.8 * (Req_matched / Req_total) + 0.2 * (Pref_matched / Pref_total)"]
        JD & CV --> EXP["3. Experience Fit Score S_exp<br/>S_exp = min(1.0, Exp_cv / Exp_jd_required)"]
    end

    subgraph TUNED_WEIGHTS["Empirically Tuned Optimal Weights (Grid Search on Tune Split)"]
        W1["w1 = 0.00<br/>(TF-IDF Weight)"]
        W2["w2 = 0.70<br/>(Skill Weight)"]
        W3["w3 = 0.30<br/>(Experience Weight)"]
        SUM["Constraint: w1 + w2 + w3 = 1.0"]
    end

    subgraph AGGREGATION["Final Score Formula"]
        TFIDF & W1 --> COMPUTE
        SKILL & W2 --> COMPUTE
        EXP & W3 --> COMPUTE
        COMPUTE["Composite Final Score S:<br/>S = (w1 * S_tfidf) + (w2 * S_skill) + (w3 * S_exp)<br/>S = (0.00 * S_tfidf) + (0.70 * S_skill) + (0.30 * S_exp)"]
    end

    subgraph TIERS["Tier Threshold Mapping"]
        COMPUTE --> TIER_CHECK{Score Check}
        TIER_CHECK -->|S >= 0.70| STRONG["Strong Match (Green)"]
        TIER_CHECK -->|0.45 <= S < 0.70| MODERATE["Moderate Match (Yellow)"]
        TIER_CHECK -->|S < 0.45| WEAK["Weak Match (Red)"]
    end
```
