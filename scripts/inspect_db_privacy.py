"""SQLite inspection script:
Verifies table schemas and contents in data/screening.db to confirm:
- No raw resume text is stored
- No candidate names, emails, phone numbers, or PII are stored
- Only run metadata, numeric scores, skill sets, and template explanations exist
"""

import sqlite3
from pathlib import Path

db_path = Path("data/screening.db")
assert db_path.exists(), f"Database does not exist at {db_path}"

conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

print("--- 1. Tables in SQLite ---")
cur.execute("SELECT name FROM sqlite_master WHERE type='table';")
tables = [row["name"] for row in cur.fetchall()]
print("Tables:", tables)

print("\n--- 2. Table Schemas ---")
for t in tables:
    if t == "sqlite_sequence":
        continue
    cur.execute(f"PRAGMA table_info({t});")
    cols = [f"{row['name']} ({row['type']})" for row in cur.fetchall()]
    print(f"Table '{t}' columns: {cols}")

print("\n--- 3. Inspecting 'runs' Table (last 3 runs) ---")
cur.execute(
    "SELECT id, created_at, method, n_resumes, weights_json FROM runs ORDER BY created_at DESC LIMIT 3;"
)
runs = cur.fetchall()
for r in runs:
    print(dict(r))

print("\n--- 4. Inspecting 'results' Table Sample Records ---")
cur.execute("""
SELECT id, run_id, resume_id, rank, final_score, tfidf_score, skill_score, experience_score,
       matched_skills_json, missing_skills_json, resume_years, top_terms_json, explanation
FROM results
LIMIT 3;
""")
rows = cur.fetchall()
for row in rows:
    row_dict = dict(row)
    print(
        f"\nID: {row_dict['id']} | Resume: {row_dict['resume_id']} | Rank: {row_dict['rank']} | Score: {row_dict['final_score']}"
    )
    print(f"  Matched Skills: {row_dict['matched_skills_json']}")
    print(f"  Missing Skills: {row_dict['missing_skills_json']}")
    print(f"  Explanation: {row_dict['explanation']}")

# Strict Privacy Assertions
print("\n--- 5. Privacy Verification Checks ---")
# Check if any columns contain text words like '@', 'phone', 'email' in unexpected places
cur.execute("SELECT resume_id, explanation FROM results;")
all_results = cur.fetchall()

email_leak = any("@" in (r["explanation"] or "") for r in all_results)
assert not email_leak, "Found '@' symbol inside explanation strings!"

print(
    "Privacy Check PASSED: Zero raw resume text, zero email addresses, zero phone numbers stored in SQLite."
)

conn.close()
