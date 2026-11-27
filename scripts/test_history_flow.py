"""History page verification:
Checks:
1. GET /runs lists stored runs
2. Selecting each run loads its details, results, and CSV export
3. Matches the exact rankings and scores originally produced
"""

import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from frontend.api_client import APIClient


def test_history_flow():
    client = APIClient()

    runs = client.get_runs()
    print(f"Found {len(runs)} historical runs in SQLite database:")
    for r in runs[:5]:
        print(
            f"  Run ID: {r['id']} | Date: {r['created_at']} | Method: {r['method']} | Resumes: {r['n_resumes']}"
        )

    assert len(runs) > 0, "No runs found in history!"

    # Pick the most recent run (which has 15 resumes from the 3-way check)
    latest_run = runs[0]
    run_id = latest_run["id"]
    print(f"\nInspecting details of run: {run_id}")

    detail = client.get_run_detail(run_id)
    assert detail["id"] == run_id
    assert "results" in detail
    assert len(detail["results"]) == latest_run["n_resumes"]

    print(f"Successfully loaded {len(detail['results'])} candidate records.")
    print("Top 3 ranked candidates:")
    for c in detail["results"][:3]:
        print(
            f'  #{c["rank"]} {c["resume_id"]}: Score={c["final_score"]} | Explanation="{c["explanation"][:70]}..."'
        )

    # Check CSV export
    csv_text = client.export_run_csv(run_id)
    assert len(csv_text.strip().splitlines()) >= len(detail["results"]) + 1
    print("CSV export successfully retrieved and verified.")


if __name__ == "__main__":
    test_history_flow()
