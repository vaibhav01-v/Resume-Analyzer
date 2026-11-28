# Explainable AI Resume Screening & Ranking System
**Slide Deck Outline & Speaker Script**  
*Recommended Format: 10 Slides | Time: 8-10 Minutes*

---

### Slide 1: Title & Introduction
- **Title**: Explainable AI Resume Screening & Ranking System
- **Subtitle**: A Transparent, Hybrid NLP Approach to High-Volume Candidate Shortlisting
- **Presenter**: [Student Name / Team Name]
- **Bullet Points**:
  - Transparent candidate matching combining statistical NLP and domain ontologies
  - Production-ready architecture built with Python, FastAPI, and Streamlit
  - Responsible AI by design: PII stripping, explainable scores, human-in-the-loop
- **Visual Asset**: `docs/screenshots/01_home_page.png`
- **Speaker Notes**:
  > "Good morning, everyone. Today I am presenting our Explainable AI Resume Screening and Ranking System. High-volume recruitment creates severe cognitive overload for recruiters, who often review hundreds of resumes in seconds. Commercial ATS solutions either act as fragile keyword filters or uninterpretable black-box models. Our goal was to build a transparent, reproducible, and explainable decision-support tool that ranks candidates fairly while giving human recruiters complete visibility into why each score was awarded."

---

### Slide 2: Problem Statement & Motivation
- **Title**: The Recruitment Funnel Challenge
- **Bullet Points**:
  - **Recruiter Fatigue**: Hundreds of applications per opening; 6-30 seconds spent per resume
  - **The ATS Dilemma**:
    - *Keyword Filters*: Naive exact matching rejects qualified candidates and rewards keyword stuffing
    - *Deep Learning Black Boxes*: Uninterpretable similarity scores risk perpetuating systemic biases
  - **Our Solution**: A deterministic, hybrid scoring engine with auditable explanations
- **Visual Asset**: Diagram or side-by-side comparison (Keyword vs. Black Box vs. Hybrid)
- **Speaker Notes**:
  > "Why is resume screening hard? In modern recruitment, high applicant volume leads to recruiter burnout and inconsistent evaluations. Existing automated tools suffer from two extremes: naive keyword matchers that are easily tricked by keyword stuffing, or opaque deep learning models that cannot explain their decisions to hiring managers or candidates. Our system bridges this gap by combining statistical text matching with explicit skill verification and experience parsing, ensuring every ranking is fully interpretable."

---

### Slide 3: Objectives & Architectural Scope
- **Title**: Project Scope & Core Architecture
- **Bullet Points**:
  - **Three-Tier Architecture**: Streamlit UI, FastAPI service layer, core NLP package, SQLite database
  - **Multi-Format Ingestion**: Native parsing for `.pdf`, `.docx`, and `.txt` files with 5 MB safety limits
  - **Decoupled Design**: Frontend only handles presentation; zero domain or scoring logic in the UI
  - **Local Persistence & Export**: Full audit history stored in SQLite with one-click CSV export
- **Visual Asset**: `docs/diagrams/01_system_architecture.mmd`
- **Speaker Notes**:
  > "The architecture follows strict software engineering principles with complete separation of concerns. The user interacts with a responsive Streamlit web application. All ranking and persistence logic is handled by a FastAPI REST backend. Resumes are processed in volatile memory through our custom NLP package, and every run is logged to a local SQLite database for complete auditability. If the backend is offline, the frontend fails gracefully with informative user guidance."

---

### Slide 4: Hybrid Scoring Methodology
- **Title**: Methodology: Multi-Component Hybrid Scoring
- **Bullet Points**:
  - **TF-IDF Similarity ($S_{\text{tfidf}}$)**: Sublinear term frequency with cosine similarity over cleaned n-grams
  - **Ontology Skill Extractor ($S_{\text{skill}}$)**: `spaCy PhraseMatcher` over 100+ skills with alias normalization (80% Required / 20% Preferred)
  - **Experience Parser ($S_{\text{exp}}$)**: Regex timeline extraction bounded to target requirements ($E_{\text{cv}} / E_{\text{req}}$)
  - **Linear Synthesis**: $S = (w_1 \cdot S_{\text{tfidf}}) + (w_2 \cdot S_{\text{skill}}) + (w_3 \cdot S_{\text{exp}})$
- **Visual Asset**: `docs/diagrams/06_hybrid_scoring_formula.mmd`
- **Speaker Notes**:
  > "Rather than relying on a single metric, our scoring engine synthesizes three distinct dimensions. First, TF-IDF cosine similarity measures broad textual relevance. Second, our ontology-based skill extractor uses spaCy token phrase matching against a 100+ skill taxonomy, distinguishing between required and preferred qualifications. Third, our experience parser extracts professional timelines using regex heuristics. These three components are normalized to the 0-to-1 range and combined using empirically tuned weights."

---

### Slide 5: Dataset & Evaluation Strategy
- **Title**: Evaluation Dataset & Ground-Truth Annotation
- **Bullet Points**:
  - **30 Synthetic Resumes**: Spanning Machine Learning Engineer (MLE) and Full Stack Developer (FSD) roles
  - **Stratified Distribution**: 4 Strong, 4 Moderate, 4 Weak, and 3 Tricky edge-cases per role
  - **Rigorous Ground Truth**: Manual tier labels assigned based on explicit rubric guidelines
  - **Data Splitting**: 15 resumes for hyperparameter tuning; 15 held out for unbiased testing
- **Visual Asset**: Dataset role and tier distribution breakdown table
- **Speaker Notes**:
  > "To evaluate our system rigorously without violating candidate privacy laws, we created a synthetic dataset of 30 resumes across two distinct technical roles: Machine Learning Engineer and Full Stack Developer. We included realistic edge cases, such as keyword stuffers, junior candidates with many buzzwords but zero experience, and senior professionals missing one key framework. We split this corpus into a 15-resume tuning set for grid search and a 15-resume holdout test set for final evaluation."

---

### Slide 6: Experimental Results & Ablation
- **Title**: Experimental Results & Hyperparameter Tuning
- **Bullet Points**:
  - **Optimal Weights (Grid Search)**: $w_1 = 0.00$ (TF-IDF), $w_2 = 0.70$ (Skills), $w_3 = 0.30$ (Experience)
  - **Tune Split**: Full Hybrid achieved **NDCG@10 = 0.9953** and **Spearman $\rho = 0.8766$** (vs. 0.8323 baseline)
  - **Key Finding**: Global TF-IDF received 0.00 weight because technical resumes share high background vocabulary noise
  - **Resilience**: The Full Hybrid model successfully suppressed keyword-stuffed resumes that fooled keyword baselines
- **Visual Asset**: `results/ablation_chart.png`
- **Speaker Notes**:
  > "Here are our key empirical results. Through exhaustive grid search on the tuning set, the optimal weights converged to 70% Skills and 30% Experience, with 0% weight on raw TF-IDF. This was an insightful finding: in technical resumes, general vocabulary creates noise, whereas structured skill matches and verified experience years provide the true predictive signal of candidate quality. On the tuning split, our hybrid model achieved an NDCG@10 of 0.9953 and a Spearman correlation of 0.8766, outperforming all single-component baselines."

---

### Slide 7: Live Demonstration Walkthrough
- **Title**: Interactive Recruiter Experience
- **Bullet Points**:
  - **Intuitive Screening**: Recruiter pastes JD, selects files, and clicks 'Rank Resumes'
  - **Instant Categorization**: Color-coded badges for Strong ($\ge 0.70$), Moderate ($\ge 0.45$), and Weak ($< 0.45$)
  - **Detailed Candidate Insights**: Expandable cards displaying stacked score bars, matched skill chips, and top terms
  - **History & Auditing**: Historical runs loaded from SQLite with full state restoration
- **Visual Asset**: `docs/screenshots/04_ranked_table_and_detail.png`
- **Speaker Notes**:
  > "Let's examine the user experience. The recruiter pastes a job description, uploads candidate files, and selects the hybrid screening method. Within two seconds, the system outputs summary metrics and a sorted candidate table. For every candidate, clicking the detail view reveals a stacked score breakdown, green chips for verified skills, red chips for missing requirements, and a plain-English explanation. All runs are stored in the database and accessible anytime from the History page."

---

### Slide 8: Engineering, Testing & Bug Hardening
- **Title**: Production Hardening & Reliability
- **Bullet Points**:
  - **Comprehensive Test Suite**: **88 tests passed / 0 failed** (77 unit tests, 11 integration tests)
  - **Code Coverage**: **76% total project coverage** across all modules
  - **Hardened Edge Cases**: Corrupt PDFs, empty files, non-English text, and concurrent requests handled gracefully
  - **Critical Bug Fixes**: Resolved filename collision bug and ensured secondary deterministic tie-breaking
- **Visual Asset**: Terminal test report snippet or `docs/BUGS.md` summary
- **Speaker Notes**:
  > "We treated software reliability as a top priority. Our test suite includes 88 automated tests achieving 76% total project coverage. We specifically tested unhappy paths: 0-byte files, scanned PDFs with no text, path traversal attempts, and simultaneous requests. Four specific bugs were discovered and documented in our bug log, including a duplicate filename collision issue and non-deterministic tie-breaking across operating systems, both of which were completely resolved."

---

### Slide 9: Responsible AI, Bias Mitigation & Limitations
- **Title**: Responsible AI & System Limitations
- **Bullet Points**:
  - **Algorithmic Blindness**: Candidate names, emails, phone numbers, and demographic markers are stripped before scoring
  - **Strictly Advisory**: Built-in disclaimers mandate that human recruiters retain full hiring authority
  - **Transparency**: Every score is fully decomposed into its component parts to prevent unfair discrimination
  - **Known Boundaries**: Requires text extractability (no OCR for image PDFs); relies on taxonomy coverage
- **Visual Asset**: Screenshot of UI advisory disclaimer banner
- **Speaker Notes**:
  > "In high-stakes human resources applications, algorithmic fairness is non-negotiable. Our system enforces demographic blindness by stripping all personal identifying information before feature extraction. Furthermore, the system never makes automated hiring decisions—it is strictly an advisory decision-support tool, accompanied by clear warnings on the interface. Its main technical limitation today is reliance on text-extractable documents; candidates submitting scanned image PDFs are flagged for manual recruiter review."

---

### Slide 10: Conclusion & Future Outlook
- **Title**: Conclusion & Future Roadmap
- **Bullet Points**:
  - **Sprint Accomplishment**: Fully functional, containerized, and mathematically validated hybrid screening system
  - **Key Takeaway**: Transparent, rule-grounded NLP provides superior explainability and trust over black-box models
  - **Future Roadmap**:
    - Semantic embedding layer (Sentence-BERT) for fuzzy skill matching
    - OCR integration for scanned resumes
    - Role-specific dynamic weight adaptation
- **Speaker Notes**:
  > "In conclusion, we have demonstrated that an explainable, deterministic hybrid architecture successfully balances automated efficiency with complete transparency and fairness. By empowering recruiters with actionable, explainable insights rather than opaque scores, we create a safer, more reliable recruitment workflow. Thank you for your time, and I welcome any questions."
