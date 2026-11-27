"""Error analysis generator identifying false positives and false negatives on the held-out Test set.

For each JD on the TEST set:
- 3 worst false negatives (human label 2 or 3, but ranked lowest by model)
- 3 worst false positives (human label 0 or 1, but ranked highest by model)

Exports structured breakdown to results/error_analysis.md preserving diagnostic interpretation for the user.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List

# Add src to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from resume_screener.evaluation.loader import load_ground_truth_labels, load_human_notes
from resume_screener.evaluation.splitter import load_saved_split
from resume_screener.ingestion.parser import extract_text, load_all
from resume_screener.matching.scorer import rank_hybrid
from resume_screener.utils.config_loader import load_yaml_config


def main() -> int:
    config = load_yaml_config("configs/config.yaml")
    labels = load_ground_truth_labels("data/labeled/labels.csv", verbose=False)
    human_notes = load_human_notes("data/labeled/labels.csv")
    _, test_ids = load_saved_split("data/labeled/split.json")

    # Load corpus
    proc_resumes_dir = Path("data/processed/resumes")
    clean_resumes = {p.stem: p.read_text(encoding="utf-8") for p in proc_resumes_dir.glob("*.txt")}
    raw_resumes, _ = load_all(Path("data/raw"))

    proc_jds_dir = Path("data/processed/jds")
    clean_jds = {p.stem: p.read_text(encoding="utf-8") for p in proc_jds_dir.glob("*.txt")}
    raw_jds = {}
    for jd_id in clean_jds:
        p = Path("data/sample_jds") / f"{jd_id}.txt"
        raw_jds[jd_id] = extract_text(p) if p.exists() else clean_jds[jd_id]

    sub_clean = {cid: clean_resumes[cid] for cid in test_ids if cid in clean_resumes}
    sub_raw = {cid: raw_resumes.get(cid, sub_clean[cid]) for cid in test_ids}

    results_dir = Path("results")
    results_dir.mkdir(parents=True, exist_ok=True)
    md_out = results_dir / "error_analysis.md"

    md_lines: List[str] = [
        "# Error Analysis Report (Held-Out Test Set, N = 15 Resumes per JD)",
        "",
        "This report identifies the top ranking anomalies on the test set for human diagnostic review.",
        "- **False Negatives**: Candidates with high human relevance (label 2 or 3) that the model ranked lowest.",
        "- **False Positives**: Candidates with low human relevance (label 0 or 1) that the model ranked highest.",
        "",
    ]

    for jd_id in sorted(list(labels.keys())):
        clean_jd = clean_jds[jd_id]
        raw_jd = raw_jds.get(jd_id, clean_jd)
        sub_rel = {cid: labels[jd_id][cid] for cid in test_ids if cid in labels[jd_id]}

        # Evaluate best method (Full Hybrid) on test set
        ranked_results = rank_hybrid(
            jd_text=clean_jd,
            resumes=sub_clean,
            config=config,
            raw_resumes=sub_raw,
            raw_jd_text=raw_jd,
        )

        # Build candidate entry list with model rank and annotations
        annotated: List[Dict[str, Any]] = []
        for rank_idx, r in enumerate(ranked_results, 1):
            cid = r.resume_id
            human_label = sub_rel.get(cid, 0)
            note = human_notes.get((jd_id, cid), "")
            annotated.append(
                {
                    "rank": rank_idx,
                    "resume_id": cid,
                    "label": human_label,
                    "final_score": r.final_score,
                    "tfidf_score": r.tfidf_score,
                    "skill_score": r.skill_score,
                    "experience_score": r.experience_score,
                    "candidate_years": r.resume_years,
                    "required_years": r.required_years,
                    "matched_skills": r.matched_skills,
                    "missing_skills": r.missing_skills,
                    "human_note": note,
                }
            )

        # False Positives: human label in {0, 1}, sorted ascending by model rank (ranked highest)
        false_positives = [c for c in annotated if c["label"] in {0, 1}]
        false_positives.sort(key=lambda x: x["rank"])
        top_fp = false_positives[:3]

        # False Negatives: human label in {2, 3}, sorted descending by model rank (ranked lowest)
        false_negatives = [c for c in annotated if c["label"] in {2, 3}]
        false_negatives.sort(key=lambda x: x["rank"], reverse=True)
        top_fn = false_negatives[:3]

        md_lines.append(f"## Job Description: `{jd_id}`")
        md_lines.append("")

        # False Positives Section
        md_lines.append("### Worst False Positives (Human Label 0 or 1, Ranked High by Model)")
        md_lines.append("")
        for fp in top_fp:
            md_lines.append(
                f"#### Model Rank #{fp['rank']} — `{fp['resume_id']}` (Human Label: {fp['label']}/3)"
            )
            md_lines.append(
                f"- **Final Score**: `{fp['final_score']:.4f}` (TF-IDF: `{fp['tfidf_score']:.4f}`, Skills: `{fp['skill_score']:.4f}`, Experience: `{fp['experience_score']:.4f}` [{fp['candidate_years']} yrs vs {fp['required_years']} req])"
            )
            md_lines.append(
                f"- **Matched Skills**: {', '.join(fp['matched_skills']) if fp['matched_skills'] else 'None'}"
            )
            md_lines.append(
                f"- **Missing Skills**: {', '.join(fp['missing_skills']) if fp['missing_skills'] else 'None'}"
            )
            md_lines.append(f'- **Annotator Note**: *"{fp["human_note"]}"*')
            md_lines.append("")

        # False Negatives Section
        md_lines.append("### Worst False Negatives (Human Label 2 or 3, Ranked Low by Model)")
        md_lines.append("")
        for fn in top_fn:
            md_lines.append(
                f"#### Model Rank #{fn['rank']} — `{fn['resume_id']}` (Human Label: {fn['label']}/3)"
            )
            md_lines.append(
                f"- **Final Score**: `{fn['final_score']:.4f}` (TF-IDF: `{fn['tfidf_score']:.4f}`, Skills: `{fn['skill_score']:.4f}`, Experience: `{fn['experience_score']:.4f}` [{fn['candidate_years']} yrs vs {fn['required_years']} req])"
            )
            md_lines.append(
                f"- **Matched Skills**: {', '.join(fn['matched_skills']) if fn['matched_skills'] else 'None'}"
            )
            md_lines.append(
                f"- **Missing Skills**: {', '.join(fn['missing_skills']) if fn['missing_skills'] else 'None'}"
            )
            md_lines.append(f'- **Annotator Note**: *"{fn["human_note"]}"*')
            md_lines.append("")

        md_lines.append("---")
        md_lines.append("")

    with open(md_out, "w", encoding="utf-8") as f:
        f.write("\n".join(md_lines))

    print(f"Exported error analysis diagnostic table to: {md_out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
