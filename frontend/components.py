"""Reusable UI presentation components for Streamlit frontend.

Includes metric cards, tier badges, skill chips, stacked contribution bars,
and candidate drill-down components. Shared across Screen and History pages.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st


def render_disclaimer() -> None:
    """Render mandatory ethics and advisory notice."""
    st.info(
        "⚖️ **Advisory System Notice**: This AI screening system is an advisory decision-support tool. "
        "A qualified human hiring manager must review candidates and make all final employment decisions. "
        "All candidate names, contact information, and personal demographic attributes are scrubbed and ignored during scoring."
    )


def get_tier_label_and_color(score: float) -> tuple[str, str, str]:
    """Classify score into Strong/Moderate/Weak with associated hex color and background."""
    if score >= 0.70:
        return "Strong Match", "#1b5e20", "#e8f5e9"
    elif score >= 0.45:
        return "Moderate Match", "#e65100", "#fff3e0"
    else:
        return "Weak Match", "#b71c1c", "#ffebee"


def render_tier_badge_html(score: float) -> str:
    """Generate HTML badge string for rendering in Markdown tables."""
    label, fg, bg = get_tier_label_and_color(score)
    return (
        f'<span style="background-color: {bg}; color: {fg}; font-weight: 600; '
        f'padding: 3px 10px; border-radius: 12px; border: 1px solid {fg}; font-size: 0.85em;">'
        f"{label}</span>"
    )


def render_summary_metrics(
    run_id: str,
    method: str,
    total_processed: int,
    failed_count: int,
) -> None:
    """Render key run summary metrics in clean dashboard cards."""
    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.metric(label="Run ID", value=run_id[:16])
    with col2:
        st.metric(label="Method", value=method.upper())
    with col3:
        st.metric(label="Ranked Resumes", value=str(total_processed))
    with col4:
        st.metric(
            label="Failed / Skipped",
            value=str(failed_count),
            delta="- files" if failed_count > 0 else "None",
            delta_color="inverse",
        )


def render_skills_chips(matched_skills: List[str], missing_skills: List[str]) -> None:
    """Render green pills for matched skills and red pills for missing skills."""
    st.markdown("##### 🎯 Technical Skills Breakdown")

    col_m, col_u = st.columns(2)

    with col_m:
        st.markdown(f"**Matched Skills ({len(matched_skills)})**")
        if matched_skills:
            chips_html = " ".join(
                [
                    f'<span style="background-color: #e8f5e9; color: #2e7d32; font-weight: 500; '
                    f'padding: 3px 8px; border-radius: 6px; border: 1px solid #a5d6a7; display: inline-block; margin: 2px;">'
                    f"✓ {skill}</span>"
                    for skill in matched_skills
                ]
            )
            st.markdown(chips_html, unsafe_allow_html=True)
        else:
            st.caption("No required skills matched.")

    with col_u:
        st.markdown(f"**Missing Skills ({len(missing_skills)})**")
        if missing_skills:
            chips_html = " ".join(
                [
                    f'<span style="background-color: #ffebee; color: #c62828; font-weight: 500; '
                    f'padding: 3px 8px; border-radius: 6px; border: 1px solid #ef9a9a; display: inline-block; margin: 2px;">'
                    f"✗ {skill}</span>"
                    for skill in missing_skills
                ]
            )
            st.markdown(chips_html, unsafe_allow_html=True)
        else:
            st.caption("All required skills satisfied!")


def render_stacked_bar(breakdown: Optional[Dict[str, float]], final_score: float) -> None:
    """Render horizontal stacked bar chart showing component score contributions."""
    if not breakdown:
        st.progress(min(1.0, max(0.0, final_score)))
        return

    tfidf_contrib = breakdown.get("tfidf_contribution", 0.0)
    skill_contrib = breakdown.get("skill_contribution", 0.0)
    exp_contrib = breakdown.get("experience_contribution", 0.0)

    # Matplotlib stacked horizontal bar
    fig, ax = plt.subplots(figsize=(7, 1.2))

    # Values
    ax.barh(
        0,
        tfidf_contrib,
        color="#42a5f5",
        label=f"TF-IDF ({tfidf_contrib:.2f})",
        edgecolor="white",
        height=0.6,
    )
    ax.barh(
        0,
        skill_contrib,
        left=tfidf_contrib,
        color="#66bb6a",
        label=f"Skills ({skill_contrib:.2f})",
        edgecolor="white",
        height=0.6,
    )
    ax.barh(
        0,
        exp_contrib,
        left=tfidf_contrib + skill_contrib,
        color="#ffa726",
        label=f"Experience ({exp_contrib:.2f})",
        edgecolor="white",
        height=0.6,
    )

    ax.set_xlim(0, 1.0)
    ax.set_yticks([])
    ax.set_xticks([0.0, 0.25, 0.5, 0.75, 1.0])
    ax.tick_params(axis="x", labelsize=8)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.spines["left"].set_visible(False)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.4), ncol=3, fontsize=8, frameon=False)

    st.pyplot(fig, use_container_width=True)
    plt.close(fig)


def render_failed_files(failed_files: List[Dict[str, Any]]) -> None:
    """Render expandable warning section for skipped/corrupt files."""
    if not failed_files:
        return
    with st.expander(f"⚠️ Skipped / Corrupted Files ({len(failed_files)})", expanded=True):
        st.warning("The following files could not be processed and were skipped:")
        for idx, f in enumerate(failed_files, start=1):
            st.markdown(f"**{idx}. `{f.get('filename')}`**: {f.get('reason')}")


def render_ranked_table(results: List[Dict[str, Any]]) -> pd.DataFrame:
    """Build and render interactive candidates summary dataframe."""
    records = []
    for r in results:
        label, _, _ = get_tier_label_and_color(r["final_score"])
        records.append(
            {
                "Rank": r["rank"],
                "Resume File": r["resume_id"],
                "Final Score": f"{r['final_score']:.3f}",
                "Tier": label,
                "TF-IDF": f"{r.get('tfidf_score', 0.0):.3f}",
                "Skill Score": f"{r.get('skill_score', 0.0):.3f}",
                "Exp Score": f"{r.get('experience_score', 0.0):.3f}",
                "Tenure": f"{r.get('resume_years', 0.0):.1f} yrs",
            }
        )

    df = pd.DataFrame(records)
    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True,
        column_config={
            "Rank": st.column_config.NumberColumn(width="small"),
            "Final Score": st.column_config.TextColumn(help="Composite match score [0.0 - 1.0]"),
            "Tier": st.column_config.TextColumn(help="Strong / Moderate / Weak Match"),
        },
    )
    return df


def render_candidate_detail(candidate: Dict[str, Any]) -> None:
    """Render comprehensive drilldown inspector for a selected candidate."""
    st.markdown(f"### 📋 Candidate Inspection: `{candidate['resume_id']}`")

    score = candidate["final_score"]
    label, fg, bg = get_tier_label_and_color(score)

    c1, c2, c3 = st.columns([1, 1, 2])
    with c1:
        st.metric(label="Overall Match Score", value=f"{score:.3f}")
    with c2:
        st.markdown("**Assessment Tier**")
        st.markdown(render_tier_badge_html(score), unsafe_allow_html=True)
    with c3:
        st.markdown(f"**Tenure Extracted**: {candidate.get('resume_years', 0.0):.1f} years")

    # Plain English Explanation Alert Box
    st.markdown("##### 💡 Explainability Report")
    st.info(candidate.get("explanation", "No explanation available."))

    # Stacked score breakdown
    st.markdown("##### 📊 Weighted Score Composition")
    render_stacked_bar(candidate.get("score_breakdown"), score)

    # Skills Chips
    matched = candidate.get("matched_skills", [])
    missing = candidate.get("missing_skills", [])
    render_skills_chips(matched, missing)

    # Top Terms
    top_terms = candidate.get("top_terms", [])
    if top_terms:
        st.markdown("##### 🔑 Key Contributing Vocabulary Terms")
        st.write(", ".join([f"`{term}`" for term in top_terms]))
