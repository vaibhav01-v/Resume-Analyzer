"""History page: review past screening sessions, inspect stored results, and export CSVs."""

import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import pandas as pd
import streamlit as st

from frontend.api_client import APIClient, APIClientError
from frontend.components import (
    render_candidate_detail,
    render_disclaimer,
    render_ranked_table,
    render_summary_metrics,
)

st.set_page_config(page_title="Screening History | AI Screener", layout="wide", page_icon="📜")

client = APIClient()

st.title("📜 Past Screening Runs")
render_disclaimer()

# Setup session state for cached run details
if "selected_run_detail" not in st.session_state:
    st.session_state["selected_run_detail"] = None

# Fetch historical runs
try:
    runs = client.get_runs()
except APIClientError as exc:
    st.error(f"Failed to load historical runs: {exc.message}")
    runs = []

if not runs:
    st.info(
        "No past screening runs found in the database. Run a new screening session on the Screen page!"
    )
else:
    st.subheader(f"Historical Runs ({len(runs)})")

    # Format table of runs
    runs_records = []
    for r in runs:
        runs_records.append(
            {
                "Run ID": r["id"],
                "Timestamp (UTC)": r["created_at"],
                "Method": r["method"].upper(),
                "Candidate Count": r["n_resumes"],
            }
        )

    runs_df = pd.DataFrame(runs_records)
    st.dataframe(runs_df, use_container_width=True, hide_index=True)

    st.markdown("---")
    st.subheader("🔎 Inspect Stored Screening Run")

    run_options = [r["id"] for r in runs]
    selected_run_id = st.selectbox(
        "Select Run ID to review:",
        options=run_options,
        index=0,
    )

    col_load, _ = st.columns([1, 4])
    with col_load:
        btn_load = st.button("📂 Load Run Details", type="primary", use_container_width=True)

    if btn_load or (
        st.session_state["selected_run_detail"]
        and st.session_state["selected_run_detail"].get("id") == selected_run_id
    ):
        with st.spinner(f"Loading details for run '{selected_run_id}'..."):
            try:
                run_detail = client.get_run_detail(selected_run_id)
                st.session_state["selected_run_detail"] = run_detail
            except APIClientError as exc:
                st.error(f"Error fetching run detail: {exc.message}")
                run_detail = None

        if run_detail:
            st.markdown("---")
            st.header(f"📊 Screening Run: `{selected_run_id}`")

            # Display JD text used
            with st.expander("📄 View Job Description Text", expanded=False):
                st.text(run_detail.get("jd_text", "No JD text available."))

            results_list = run_detail.get("results", [])

            # Summary metrics
            render_summary_metrics(
                run_id=selected_run_id,
                method=run_detail.get("method", "hybrid"),
                total_processed=len(results_list),
                failed_count=0,
            )

            st.markdown("### 🏆 Candidate Rankings")
            df_table = render_ranked_table(results_list)

            # CSV Download via direct API export
            try:
                csv_data = client.export_run_csv(selected_run_id)
                st.download_button(
                    label="📥 Download Historical Rankings as CSV",
                    data=csv_data,
                    file_name=f"historical_ranking_{selected_run_id}.csv",
                    mime="text/csv",
                )
            except Exception:
                # Fallback to dataframe CSV
                st.download_button(
                    label="📥 Download Rankings as CSV",
                    data=df_table.to_csv(index=False).encode("utf-8"),
                    file_name=f"historical_ranking_{selected_run_id}.csv",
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
