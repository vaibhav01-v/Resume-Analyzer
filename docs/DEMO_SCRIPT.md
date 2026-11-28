# Live Demonstration Script: AI Resume Screening System
**Target Duration**: Exactly 3 Minutes (180 Seconds)  
**Target Audience**: Academic Evaluators & Technical Reviewers  
**Environment**: Localhost (FastAPI on Port 8000, Streamlit on Port 8501)

---

## 1. Pre-Demo Setup Checklist (Complete 5 Minutes Prior)
- [ ] Confirm FastAPI backend is running: `http://127.0.0.1:8000/health` returns `{"status":"healthy","database":"connected"}`.
- [ ] Confirm Streamlit frontend is running: `http://localhost:8501` is open in the browser.
- [ ] Browser window positioned at 100% zoom, wide mode active.
- [ ] Have sample files ready in an easily accessible folder:
  - Job Description: `data/synthetic_resumes/mle/job_description.txt`
  - Resumes: Select 5 pre-tested resumes from `data/synthetic_resumes/mle/`:
    1. `mle_strong_01.txt` (Ground Truth: Strong)
    2. `mle_moderate_01.txt` (Ground Truth: Moderate)
    3. `mle_weak_01.txt` (Ground Truth: Weak)
    4. `mle_stuffer_01.txt` (Tricky Keyword Stuffer)
    5. `unreadable_scanned.pdf` or empty file (Unhappy Path Demo)

---

## 2. Minute-by-Minute Script

### Minute 0:00 - 0:45 | Overview, Safety & Problem Framing
- **What to Do**:
  - Display the Streamlit Home Page (`http://localhost:8501`).
  - Highlight the clean layout and the prominent advisory notice at the top.
- **What to Say**:
  > "Welcome. Today I am demonstrating our Explainable AI Resume Screening and Ranking System. In high-volume recruitment, recruiters are overwhelmed by hundreds of applicants. Existing ATS tools either use brittle keyword filtering or opaque black boxes. 
  > 
  > Notice right at the top of our interface our core Responsible AI principle: this system is strictly advisory. All personal identifying information—names, contact details, and gender—is excised before scoring, ensuring decisions are based solely on merit."
- **Action**: Click on the **'1_Screen'** page in the left sidebar navigation.

---

### Minute 0:45 - 1:45 | The Screening Workflow & Real-Time Ranking
- **What to Do**:
  - Paste the contents of `data/synthetic_resumes/mle/job_description.txt` into the Job Description text area.
  - Show that the "Rank Resumes" button remains disabled until resumes are provided (client-side validation).
  - Drag and drop the 5 prepared resumes into the multi-file uploader.
  - Point to the Method selector (select 'hybrid') and the Top-K slider.
  - Click the **'Rank Resumes'** button.
- **What to Say**:
  > "Now, let's screen a batch of candidates for a Machine Learning Engineer position requiring PyTorch, Scikit-learn, MLOps, and 3+ years of experience.
  > 
  > As you see, client validation prevents submission until both inputs are provided. I'll upload 5 resumes—including strong candidates, weak candidates, an edge-case keyword stuffer, and an unreadable file.
  > 
  > I select our tuned Hybrid method and click 'Rank Resumes'."
- **Visual Output**: Spinner briefly displays, then summary metric cards appear:
  - Resumes Ranked: 4
  - Skipped Files: 1
  - Method: Hybrid
  - Run ID: UUID badge

---

### Minute 1:45 - 2:30 | Explainable Results & Detail Inspection
- **What to Do**:
  - Point to the **Failed Files** section: show that the unreadable file failed gracefully with a clear explanation without crashing the system.
  - Review the **Ranked Candidates Table**: show how candidates are categorized into Strong (Green), Moderate (Yellow), and Weak (Red) with progress bars.
  - Expand the detail view for the #1 candidate (`mle_strong_01.txt`).
  - Show the stacked score breakdown bar, green matched skill chips, and estimated experience.
  - Expand the detail view for the tricky candidate (`mle_stuffer_01.txt`).
- **What to Say**:
  > "The API responded in under 2 seconds. First, notice fault tolerance: the corrupted file was safely skipped and reported, while all valid resumes were processed.
  > 
  > In our ranked table, candidates are clearly stratified into Strong, Moderate, and Weak tiers.
  > 
  > The true power of our system is explainability. Expanding our top candidate, the recruiter immediately sees the exact breakdown: 70% skill overlap score, 30% experience score, and a list of verified skills like PyTorch and Scikit-learn.
  > 
  > Most importantly, look at the keyword stuffer candidate: while a naive keyword ATS ranked them at the top, our hybrid model recognized their lack of verifiable experience and accurately relegated them to a lower rank."

---

### Minute 2:30 - 3:00 | Export, Run History & Wrap-Up
- **What to Do**:
  - Click the **'Download Results (CSV)'** button to show instant data export.
  - Navigate to the **'2_History'** page in the sidebar.
  - Show the table of past runs, click on the run just completed, and demonstrate that the entire ranked table and detail view load instantly from SQLite.
- **What to Say**:
  > "Recruiters can immediately export these audit trails to CSV with a single click.
  > 
  > Finally, navigating to our History page, every screening run is persisted in our local SQLite database. Hiring managers can revisit past batches, audit decisions, and inspect candidate breakdowns weeks later without re-running the pipeline.
  > 
  > To summarize: fast, deterministic, robust against manipulation, and 100% explainable. Thank you."

---

## 3. Fallback Plan (Contingency Procedures)

| Potential Failure Point | Root Cause | Immediate Contingency Action |
|---|---|---|
| **Streamlit shows "Backend not running"** | FastAPI server stopped or port conflict | Open a PowerShell terminal and run: `.\.venv\Scripts\python.exe -m uvicorn api.main:app --host 127.0.0.1 --port 8000`. Refresh Streamlit page. |
| **File upload fails or hangs** | File size > 5MB or invalid extension | Remove the offending file; use only the pre-verified text files from `data/synthetic_resumes/mle/`. |
| **History page shows empty** | Database file locked or clean DB | Run one quick screening run on the Screen page; it immediately populates `data/screening.db`. |
| **Browser tab crashes or freezes** | Browser memory issue | Open an incognito browser window and navigate to `http://localhost:8501`. State is automatically restored via SQLite. |
| **Total local environment failure** | System reboot or port blockage | Switch to the Slide Deck (`docs/PRESENTATION.md`) and walk through high-resolution screenshots in `docs/screenshots/01_home_page.png` through `04_ranked_table_and_detail.png`. |
