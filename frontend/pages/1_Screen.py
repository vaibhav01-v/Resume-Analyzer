"""Screening run page: upload JD & resumes, rank, and inspect explanations."""

import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from typing import Any, List, Tuple

import streamlit as st

from frontend.api_client import APIClient, APIClientError
from frontend.components import (
    render_candidate_detail,
    render_disclaimer,
    render_failed_files,
    render_ranked_table,
    render_summary_metrics,
)

st.set_page_config(page_title="Screen Candidates | AI Screener", layout="wide", page_icon="🔍")

client = APIClient()

st.title("🔍 New Candidate Screening Run")
render_disclaimer()

# Setup session state
if "screening_result" not in st.session_state:
    st.session_state["screening_result"] = None

with st.sidebar:
    st.subheader("⚙️ Match Configuration")
    method = st.selectbox(
        "Ranking Methodology",
        options=["hybrid", "tfidf", "keyword"],
        index=0,
        help="Hybrid combines TF-IDF (semantic), Skill Taxonomy, and Experience Tenure.",
    )
    use_top_k = st.checkbox("Limit top results", value=False)
    top_k = (
        st.slider("Max candidates to return", min_value=1, max_value=50, value=10)
        if use_top_k
        else None
    )

# Two input columns: JD on left, Resumes on right
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("1. Job Description")
    jd_input_type = st.radio("Provide JD via:", ["Paste Text", "Upload File"], horizontal=True)
    jd_text = ""
    jd_file_tuple = None

    if jd_input_type == "Paste Text":
        jd_text = st.text_area(
            "Paste Job Description text here:",
            height=260,
            placeholder="Senior Python Engineer. Required: Python, FastAPI, Docker, SQL. Minimum 3 years experience...",
        )
    else:
        uploaded_jd = st.file_uploader(
            "Upload Job Description (.txt, .pdf, .docx)",
            type=["txt", "pdf", "docx"],
            key="jd_uploader",
        )
        if uploaded_jd:
            jd_file_tuple = (uploaded_jd.name, uploaded_jd.getvalue(), uploaded_jd.type)
            st.success(f"Uploaded JD: `{uploaded_jd.name}`")

with col2:
    st.subheader("2. Candidate Resumes")
    uploaded_resumes = st.file_uploader(
        "Upload Resume Batch (.pdf, .docx, .txt)",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
        key="resumes_uploader",
        help="Select one or more resumes to screen. Non-text files will be safely skipped.",
    )
    if uploaded_resumes:
        st.caption(f"📁 {len(uploaded_resumes)} resume file(s) selected.")

st.markdown("---")

# Determine if button should be enabled
has_jd = bool((jd_text and jd_text.strip()) or jd_file_tuple)
has_resumes = bool(uploaded_resumes and len(uploaded_resumes) > 0)
can_rank = has_jd and has_resumes

col_btn, _ = st.columns([1, 3])
with col_btn:
    btn_rank = st.button(
        "🚀 Rank Resumes",
        type="primary",
        disabled=not can_rank,
        help="Provide both a Job Description and at least one resume file to screen.",
        use_container_width=True,
    )

if not can_rank:
    st.caption(
        "ℹ️ *Please provide both a Job Description and at least one resume file to enable ranking.*"
    )

# Ranking execution
if btn_rank:
    resume_payload: List[Tuple[str, Any, str]] = [
        (rf.name, rf.getvalue(), rf.type or "application/octet-stream") for rf in uploaded_resumes
    ]

    with st.spinner("Screening candidates, matching skills, and computing explainability..."):
        try:
            res = client.rank_resumes(
                jd_text=jd_text if jd_input_type == "Paste Text" else None,
                jd_file=jd_file_tuple if jd_input_type == "Upload File" else None,
                resumes=resume_payload,
                method=method,
                top_k=top_k,
            )
            st.session_state["screening_result"] = res
            st.toast("✅ Screening complete!", icon="🎉")
        except APIClientError as exc:
            st.error(f"❌ {exc.message}")
            if exc.details:
                st.caption(f"Details: {exc.details}")

# Output display
result = st.session_state.get("screening_result")
if result:
    st.markdown("---")
    st.header("📊 Screening Results")

    run_id = result.get("run_id", "N/A")
    results_list = result.get("results", [])
    failed_files = result.get("failed_files", [])

    # Summary metrics row
    render_summary_metrics(
        run_id=run_id,
        method=result.get("method", method),
        total_processed=len(results_list),
        failed_count=len(failed_files),
    )

    # Failed files alert
    render_failed_files(failed_files)

    st.markdown("### 🏆 Candidate Rankings")
    df_table = render_ranked_table(results_list)

    # Export CSV action
    csv_bytes = df_table.to_csv(index=False).encode("utf-8")
    st.download_button(
        label="📥 Download Rankings as CSV",
        data=csv_bytes,
        file_name=f"rankings_{run_id}.csv",
        mime="text/csv",
    )

    st.markdown("---")
    st.subheader("🔍 Deep Dive Candidate Inspector")
    if results_list:
        candidate_names = [
            f"Rank {r['rank']}: {r['resume_id']} (Score: {r['final_score']:.3f})"
            for r in results_list
        ]
        selected_idx = st.selectbox(
            "Select Candidate to Inspect:",
            range(len(candidate_names)),
            format_func=lambda i: candidate_names[i],
        )
        selected_candidate = results_list[selected_idx]
        render_candidate_detail(selected_candidate)
