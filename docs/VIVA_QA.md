# Viva Voce & Technical Defense Q&A
**Comprehensive Oral Examination Preparation Guide**  
*30 Key Questions & Model Answers Across 6 Technical Categories*

---

## Category 1: Motivation & Problem Framing

### Q1: Why build a hybrid system instead of using an end-to-end Deep Learning model or LLM?
**Answer:** High-stakes recruitment requires strict auditability, deterministic reproducibility, low operational cost, and zero hallucinations. Deep learning bi-encoders or commercial LLMs act as opaque black boxes that cannot reliably explain score attribution, struggle to verify exact required qualifications versus preferred ones, and risk learning spurious demographic correlations from training corpora. A hybrid system provides mathematical transparency, millisecond latency, and complete explainability.

### Q2: What is the primary limitation of existing commercial ATS keyword filters?
**Answer:** Naive keyword filters use simple boolean pattern matching. They suffer from two major flaws: (1) false negatives—they reject highly qualified candidates who describe their experience using valid synonyms rather than exact keywords; and (2) vulnerability to "keyword stuffing"—candidates can paste lists of buzzwords or hidden white-font text to game the system without possessing genuine skills.

### Q3: Why is candidate ranking formulated as a decision-support problem rather than an automated decision maker?
**Answer:** Recruitment is an inherently human domain governed by strict legal, ethical, and fairness frameworks (e.g., EEOC guidelines, EU AI Act). Fully automated hiring algorithms risk unlawful disparate impact. Our system is explicitly architected as an *advisory screening aid* to help recruiters prioritize high volumes while leaving all shortlisting and interview decisions to human recruiters.

### Q4: How does your system address recruiter cognitive fatigue?
**Answer:** By ingesting heterogeneous resumes, normalizing text, parsing verified skills and years of experience, and presenting a pre-sorted candidate table with intuitive color-coded tiers (Strong, Moderate, Weak) and stacked visual breakdowns. This reduces initial screening time from minutes to seconds per resume.

### Q5: What makes this project more than a basic text matching script?
**Answer:** It is a production-grade software system: a decoupled three-tier architecture (Streamlit UI, FastAPI service layer, modular NLP core), persistent SQLite audit trails, mathematical hyperparameter grid-search optimization, robust edge-case error handling, and 76% automated test coverage.

---

## Category 2: NLP & Machine Learning Methodology

### Q6: How does TF-IDF calculate candidate relevance, and why use sublinear scaling?
**Answer:** TF-IDF represents documents as vectors where each word's weight is its term frequency multiplied by its inverse document frequency across the corpus. Cosine similarity computes vector alignment in $[0.0, 1.0]$. Sublinear term frequency ($\text{tf} = 1 + \log(\text{count})$) prevents candidates who repeat a keyword ten times from receiving ten times higher relevance than a candidate mentioning it once.

### Q7: Why did the grid search assign a weight of 0.00 to TF-IDF in the optimal hybrid model?
**Answer:** In technical recruitment, resumes naturally share a high degree of general vocabulary (e.g., "software", "development", "managed", "code"), creating background lexical noise that dilutes the high-precision signal. Dedicated phrase matching over a curated ontology and verified experience years provided a much cleaner predictor of human ground truth.

### Q8: How does your skill extraction pipeline handle synonyms and compound terms?
**Answer:** We use `spaCy`'s tokenized `PhraseMatcher` linked to a structured taxonomy (`data/skill_taxonomy.json`). Each canonical skill (e.g., `scikit-learn`) defines aliases and common spellings (`sklearn`, `scikit learn`). The matcher runs over linguistic tokens rather than raw character substrings, avoiding false positives (e.g., matching "go" inside "good").

### Q9: How are Required Skills differentiated from Preferred Skills in scoring?
**Answer:** When a job description categorizes competencies, the system applies differential weighting: 80% weight to required skill coverage and 20% to preferred skills ($S_{\text{skill}} = 0.8 \cdot \frac{|R_{\text{matched}}|}{|R_{\text{total}}|} + 0.2 \cdot \frac{|P_{\text{matched}}|}{|P_{\text{total}}|}$). If only required skills exist, they receive 100% of the skill weight.

### Q10: How does the experience parser calculate total years of experience?
**Answer:** The parser uses regular expressions to extract explicit timeline declarations (e.g., "5+ years of experience in Python"), year-range job dates (e.g., "2018 - 2023"), and university graduation years (e.g., "Graduated 2019" subtracted from reference year 2026). Overlapping dates are merged to prevent double-counting.

---

## Category 3: Architecture & Software Engineering

### Q11: Explain the separation of concerns between `frontend/` and `api/`.
**Answer:** The frontend (`frontend/`) contains zero scoring, parsing, or business logic; it strictly handles presentation and user interactions. All data fetching occurs exclusively through `api_client.py` via HTTP calls to FastAPI (`api/`). This allows either the frontend or backend to be replaced, scaled, or refactored independently.

### Q12: Why did you choose FastAPI over traditional frameworks like Flask or Django?
**Answer:** FastAPI provides native asynchronous request processing, automatic data validation and serialization via Pydantic schemas, high throughput, and automatic interactive OpenAPI/Swagger documentation generation (`/docs`).

### Q13: How is state preserved across user interactions in the Streamlit frontend?
**Answer:** Streamlit reruns the script on user interactions. We utilize `st.session_state` to store screening results, selected run metadata, and uploaded inputs, ensuring that clicking on candidate detail expanders or switching views does not trigger redundant API calls or erase results.

### Q14: How does the database design support auditing?
**Answer:** The SQLite schema utilizes three relational tables with foreign keys and cascading deletes: `runs` logs every batch execution with timestamps and parameters; `candidates` records the exact score decomposition and extracted JSON features for each applicant; and `failed_files` preserves an unedited log of unreadable files and failure causes.

### Q15: How does the system guarantee deterministic outputs?
**Answer:** The pipeline eliminates sources of randomness by fixing all random seeds, iterating through dictionaries and sets in canonical sorted order, and enforcing a secondary tie-breaking sort key: `(-final_score, resume_id)` so identical scores always yield deterministic ordering.

---

## Category 4: Evaluation & Experiments

### Q16: What evaluation metrics did you use to benchmark ranking quality?
**Answer:** We evaluated using:
1. **Precision@5 and Precision@10**: Proportion of relevant candidates in the top-5 and top-10.
2. **NDCG@10 (Normalized Discounted Cumulative Gain)**: Position-discounted measure evaluating whether Strong candidates rank above Moderate and Weak candidates.
3. **Spearman Rank Correlation ($\rho$)**: Monotonic correlation between predicted candidate ranks and human ground-truth rankings.

### Q17: What were the quantitative results of the ablation study on the tuning set?
**Answer:** On the 15-candidate tuning set, the Full Hybrid model achieved a Spearman correlation of **0.8766** and NDCG@10 of **0.9953** (with Precision@5 = 0.8000), outperforming the Keyword Baseline ($\rho = 0.8323$, NDCG@10 = 0.9849) and TF-IDF alone ($\rho = 0.8415$, NDCG@10 = 0.9786).

### Q18: Why did you split the synthetic dataset into Tune and Test splits?
**Answer:** In machine learning, optimizing hyperparameters on the same data used for evaluation introduces optimistic data leakage. By tuning our weights ($w_1=0.00, w_2=0.70, w_3=0.30$) exclusively on the 15-resume Tune split, we preserved the 15-resume Test split as an unbiased test of generalization.

### Q19: How did the hybrid model handle the "keyword stuffer" tricky candidate?
**Answer:** The keyword stuffer included all required skills in a dense list but lacked verifiable experience and job-context achievements. Under pure keyword matching, they ranked near the top. Under our hybrid scorer, their experience score ($S_{\text{exp}}$) collapsed, successfully dropping their composite score into the Moderate/Weak tier.

### Q20: What explains any performance difference between the Tune and Test splits?
**Answer:** The test set included more subtle edge cases (such as career pivoters and junior candidates with overlapping coursework terms). While raw keyword matching scored high on synthetic keyword presence, the hybrid model demonstrated superior qualitative ranking stability by penalizing experience deficits.

---

## Category 5: Responsible AI, Ethics & Bias

### Q21: What specific technical measures prevent demographic bias in your system?
**Answer:** During text preprocessing, we execute algorithmic PII stripping. Regular expressions scrub candidate names, email addresses, phone numbers, and web links. Because personal attributes are stripped prior to vectorization and matching, demographic indicators have mathematical zero weight in the scoring function.

### Q22: What are the risks of using historical hiring datasets for machine learning in recruitment?
**Answer:** Historical recruitment datasets reflect past human societal biases (e.g., gender disparities in tech). Supervised machine learning models trained on past hiring decisions inevitably learn to correlate demographic markers with hiring success, as famously demonstrated by Amazon's scrapped recruitment model. Our system avoids this by using rule-grounded, transparent ontological matching rather than unconstrained supervised prediction.

### Q23: How does the system ensure transparency for rejected candidates?
**Answer:** The system generates granular feature breakdowns: matched skills, missing skills, top keywords, and experience years. In a recruitment audit or candidate inquiry, recruiters can provide objective, factual justifications (e.g., "Missing required framework: Docker; required experience: 3 years, detected: 1 year") rather than arbitrary automated rejections.

### Q24: What ethical safeguards are built directly into the UI?
**Answer:** The UI displays a persistent, non-dismissible advisory banner stating: *"This tool is advisory. A human must make the hiring decision."* Furthermore, candidates cannot be automatically discarded or sent rejection emails through the interface.

### Q25: How does the system handle candidate data privacy?
**Answer:** All processing is conducted locally in volatile application memory. The actual resume files are not copied into permanent cloud storage. The local SQLite database stores only extracted technical features and aggregated scores necessary for auditability.

---

## Category 6: Limitations & Future Work

### Q26: What happens when an applicant uploads a scanned image-only PDF?
**Answer:** `pypdf` extracts zero text from image-based PDFs. Rather than silently scoring the candidate as 0.0 or failing the entire batch, the ingestion layer raises a structured `IngestionError`, safely excludes the file from the batch, and reports it in the "Failed Files" UI section, prompting the recruiter to review the document manually.

### Q27: How would you extend the system to handle skills not in the taxonomy?
**Answer:** In future work, we plan to incorporate contextual sentence embeddings (such as Sentence-BERT or modern domain-adapted transformers). By projecting candidate job descriptions and resume sentences into a shared dense embedding space, the model could compute cosine similarity over semantic representations, matching unlisted synonyms or emerging technologies automatically.

### Q28: How does the system handle multi-page or complex two-column PDF layouts?
**Answer:** Our ingestion pipeline integrates `pdfplumber` alongside `pypdf`, which analyzes text bounding boxes to reconstruct reading order across columns. However, heavily stylized graphic designer resumes with non-standard visual flows remain challenging, representing an area for OCR and layout-aware model integration.

### Q29: How would you scale the system to handle 10,000 resumes concurrently?
**Answer:** In a high-scale production setting, we would decouple the architecture using an asynchronous message broker (e.g., Celery with Redis or RabbitMQ). The API would receive the upload, store files in object storage (e.g., S3), enqueue background parsing workers, and push progress updates to the recruiter via WebSockets.

### Q30: What was the most difficult engineering challenge solved during this project?
**Answer:** Ensuring absolute determinism across different operating systems while handling edge cases (e.g., identical candidate scores, 0-byte files, and concurrent database access). Resolving this required implementing canonical tie-breaking keys, safe TF-IDF vocabulary fallbacks, and in-memory test database isolation.
