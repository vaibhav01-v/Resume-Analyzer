"""Main entry point and application shell for Streamlit frontend."""

import sys
from pathlib import Path

# Ensure project root is on sys.path
_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import streamlit as st

from frontend.api_client import APIClient, APIClientError
from frontend.components import render_disclaimer

st.set_page_config(
    page_title="AI Resume Screener",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded",
)

client = APIClient()

# Sidebar: System status and global info
with st.sidebar:
    st.title("📄 AI Resume Screener")
    st.caption("Explainable Decision-Support Screener")

    st.divider()
    st.subheader("System Status")
    try:
        health = client.check_health()
        st.success(f"Backend Online (v{health.get('version', '0.1.0')})")
    except APIClientError as e:
        st.error(f"Backend Offline: {e.message}")
        st.info("Start backend in a terminal:\n```bash\nuvicorn api.main:app --reload\n```")

    st.caption(f"Connected to: `{client.base_url}`")
    st.divider()
    st.markdown(
        "Navigate to **Screen** to evaluate candidates or **History** to inspect past audit logs."
    )

# Main page landing view
st.title("🎯 AI-Based Resume Screening System")
st.markdown(
    "Welcome to the **Explainable Resume Screening System**. "
    "This system provides transparent, multi-criteria candidate evaluation combining semantic matching (TF-IDF), "
    "explicit skill taxonomy extraction, and verified experience tenure."
)

render_disclaimer()

st.markdown("---")
col_a, col_b = st.columns(2)

with col_a:
    st.markdown("### 📤 [1. Screen Candidates](/Screen)")
    st.write(
        "Upload a Job Description and batch candidate resumes (.pdf, .docx, .txt). "
        "Review ranked candidates with full score breakdowns, skill chips, and plain-English explanations."
    )

with col_b:
    st.markdown("### 📜 [2. Audit Past Runs](/History)")
    st.write(
        "Revisit previous screening sessions stored securely in SQLite. "
        "Inspect rankings, candidate justifications, and export complete ranking sheets to CSV."
    )
