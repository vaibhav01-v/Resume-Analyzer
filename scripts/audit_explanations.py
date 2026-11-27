"""Audit 5 distinct explanation strings across different score ranges:
- High match (Rank 1 & 2)
- Mid match (Rank 6 & 7)
- Low match / Fresher (Rank 8)
- Irrelevant / Cross-domain (Rank 9 & 10)
"""

import sqlite3

conn = sqlite3.connect("data/screening.db")
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# Find the run with 10 resumes (run_9fd75aae25aa or similar)
cur.execute("SELECT id FROM runs WHERE n_resumes = 10 ORDER BY created_at DESC LIMIT 1;")
run_row = cur.fetchone()
assert run_row, "No run with 10 resumes found!"
run_id = run_row["id"]

cur.execute(
    """
SELECT rank, resume_id, final_score, tfidf_score, skill_score, experience_score,
       resume_years, matched_skills_json, missing_skills_json,
       top_terms_json, explanation
FROM results
WHERE run_id = ?
ORDER BY rank ASC;
""",
    (run_id,),
)

rows = cur.fetchall()
print(f"Auditing explanations for Run: {run_id}\n" + "=" * 80)

audit_ranks = [1, 2, 7, 8, 10]
for r in rows:
    if r["rank"] in audit_ranks:
        print(f"\n[Rank {r['rank']}] Candidate: {r['resume_id']}")
        print(
            f"Final Score: {r['final_score']} (TF-IDF: {r['tfidf_score']}, Skill: {r['skill_score']}, Exp: {r['experience_score']})"
        )
        print(f"Tenure: {r['resume_years']} yrs")
        print(f'Explanation String:\n  "{r["explanation"]}"')

conn.close()
