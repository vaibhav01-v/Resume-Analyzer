"""3-way parity check:
1. main.py --method hybrid on jd_01 with 15 resumes
2. Swagger / FastAPI POST /rank directly
3. Streamlit client rank_resumes() call
Check if all three produce the exact same candidate order and score breakdown.
"""

import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

import httpx

from frontend.api_client import APIClient
from resume_screener.ingestion.parser import extract_text
from resume_screener.matching.scorer import rank_hybrid
from resume_screener.preprocessing.cleaner import preprocess_document
from resume_screener.utils.config_loader import load_yaml_config


def run_parity_check():
    # 1. Load JD 01
    jd_path = Path("data/sample_jds/jd_01_data_scientist.txt")
    with open(jd_path, "r", encoding="utf-8") as f:
        jd_text = f.read()

    # 2. Pick 15 resumes
    raw_dir = Path("data/raw")
    resume_files = sorted(
        list(raw_dir.glob("resume_*.pdf"))
        + list(raw_dir.glob("resume_*.docx"))
        + list(raw_dir.glob("resume_*.txt"))
    )[:15]

    print(f"Testing 3-way parity across {len(resume_files)} resumes:")
    for i, rf in enumerate(resume_files, 1):
        print(f"  {i}. {rf.name}")

    # Method A: Direct Pipeline (main.py core logic)
    print("\n--- Method A: Direct Python Pipeline (main.py) ---")
    cfg = load_yaml_config("configs/config.yaml")
    clean_jd, _ = preprocess_document(jd_text, config=cfg)
    clean_resumes = {}
    raw_resumes = {}
    for rf in resume_files:
        raw_txt = extract_text(rf)
        raw_resumes[rf.name] = raw_txt
        cln, _ = preprocess_document(raw_txt, config=cfg)
        clean_resumes[rf.name] = cln

    direct_results = rank_hybrid(
        clean_jd, clean_resumes, raw_resumes=raw_resumes, raw_jd_text=jd_text, config=cfg
    )
    direct_order = [r.resume_id for r in direct_results]

    # Method B: Direct FastAPI HTTP POST /rank (Swagger API endpoint)
    print("\n--- Method B: FastAPI Server /rank Endpoint (Swagger) ---")
    files_payload = []
    open_handles = []
    for rf in resume_files:
        h = open(rf, "rb")
        open_handles.append(h)
        mime = (
            "application/pdf"
            if rf.suffix == ".pdf"
            else "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
            if rf.suffix == ".docx"
            else "text/plain"
        )
        files_payload.append(("resumes", (rf.name, h, mime)))

    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(
                "http://127.0.0.1:8000/rank",
                data={"jd_text": jd_text, "method": "hybrid"},
                files=files_payload,
            )
            assert resp.status_code == 200, f"FastAPI returned {resp.status_code}: {resp.text}"
            fastapi_data = resp.json()
            fastapi_order = [r["resume_id"] for r in fastapi_data["results"]]
    finally:
        for h in open_handles:
            h.close()

    # Method C: Frontend APIClient (Streamlit client call)
    print("\n--- Method C: Frontend APIClient (Streamlit client) ---")
    api_client = APIClient()
    client_resumes_payload = []
    for rf in resume_files:
        with open(rf, "rb") as h:
            client_resumes_payload.append((rf.name, h.read(), "application/octet-stream"))

    client_res = api_client.rank_resumes(
        jd_text=jd_text,
        resumes=client_resumes_payload,
        method="hybrid",
    )
    client_order = [r["resume_id"] for r in client_res["results"]]

    # 3-Way Order Comparison
    print("\n" + "=" * 80)
    print("3-WAY ORDER COMPARISON")
    print("=" * 80)
    match_ab = direct_order == fastapi_order
    match_bc = fastapi_order == client_order
    match_all = match_ab and match_bc

    print(f"Direct (main.py):      {direct_order}")
    print(f"FastAPI (Swagger):     {fastapi_order}")
    print(f"Frontend (Streamlit):  {client_order}")
    print(f"\nDirect vs FastAPI match:     {match_ab}")
    print(f"FastAPI vs Frontend match:   {match_bc}")
    print(f"ALL THREE AGREE 100%:        {match_all}")

    assert match_all, "Ranking orders do not agree!"

    print("\nTop 5 Candidates with Component Scores:")
    for r in client_res["results"][:5]:
        print(
            f"Rank {r['rank']}: {r['resume_id']} | Final: {r['final_score']:.4f} | TF-IDF: {r['tfidf_score']:.4f} | Skills: {r['skill_score']:.4f} | Exp: {r['experience_score']:.4f}"
        )


if __name__ == "__main__":
    run_parity_check()
