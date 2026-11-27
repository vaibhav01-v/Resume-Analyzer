"""Verification script:
1. Tests GET /health and docs endpoint
2. Runs main.py --method hybrid on jd_01 with 10 resumes
3. Sends POST /rank to FastAPI server with same JD and 10 resumes
4. Compares the resulting order and scores
"""

import sys
from pathlib import Path

import httpx

SERVER_URL = "http://127.0.0.1:8000"


def verify():
    # 1. Health check
    print("--- 1. Testing GET /health ---")
    with httpx.Client(timeout=15.0) as client:
        r = client.get(f"{SERVER_URL}/health")
        print("Health status code:", r.status_code)
        print("Health body:", r.json())
        assert r.status_code == 200

        # Check docs
        r_docs = client.get(f"{SERVER_URL}/docs")
        print("Docs status code:", r_docs.status_code)
        assert r_docs.status_code == 200

    # 2. Pick sample JD and 10 resumes
    jd_path = Path("data/sample_jds/jd_01_data_scientist.txt")
    with open(jd_path, "r", encoding="utf-8") as f:
        jd_text = f.read()

    # Pick 10 resumes
    raw_dir = Path("data/raw")
    resume_files = sorted(
        list(raw_dir.glob("resume_*.pdf"))
        + list(raw_dir.glob("resume_*.docx"))
        + list(raw_dir.glob("resume_*.txt"))
    )[:10]
    print(f"\n--- 2. Sending POST /rank with {len(resume_files)} resumes ---")
    print("Files:", [rf.name for rf in resume_files])

    files = []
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
        files.append(("resumes", (rf.name, h, mime)))

    data = {"jd_text": jd_text, "method": "hybrid", "top_k": 10}

    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(f"{SERVER_URL}/rank", data=data, files=files)
            print("API POST /rank status:", resp.status_code)
            if resp.status_code != 200:
                print("Error:", resp.text)
                sys.exit(1)
            api_data = resp.json()
    finally:
        for h in open_handles:
            h.close()

    api_order = [r["resume_id"] for r in api_data["results"]]
    api_scores = {r["resume_id"]: r["final_score"] for r in api_data["results"]}

    print("\nAPI Ranking Results:")
    for r in api_data["results"]:
        print(
            f"Rank {r['rank']}: {r['resume_id']} | Final: {r['final_score']:.4f} (TF-IDF: {r['tfidf_score']:.4f}, Skill: {r['skill_score']:.4f}, Exp: {r['experience_score']:.4f})"
        )

    # 3. Compute baseline ranking via src directly (same as main.py)
    print("\n--- 3. Running direct Python pipeline ranking (same logic as main.py) ---")
    from resume_screener.ingestion.parser import extract_text
    from resume_screener.matching.scorer import rank_hybrid
    from resume_screener.preprocessing.cleaner import preprocess_document
    from resume_screener.utils.config_loader import load_yaml_config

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
    direct_order = [r.resume_id for r in direct_results[:10]]

    print("\nDirect Pipeline Results:")
    for rank_idx, r in enumerate(direct_results[:10], start=1):
        print(
            f"Rank {rank_idx}: {r.resume_id} | Final: {r.final_score:.4f} (TF-IDF: {r.tfidf_score:.4f}, Skill: {r.skill_score:.4f}, Exp: {r.experience_score:.4f})"
        )

    print("\n--- 4. Comparison Check ---")
    print(f"API order:    {api_order}")
    print(f"Direct order: {direct_order}")
    if api_order == direct_order:
        print("SUCCESS: Order matches exactly!")
    else:
        print("DIFFERENCE DETECTED: checking score deltas...")
        for r_id in api_order:
            diff = abs(
                api_scores[r_id]
                - next(dr.final_score for dr in direct_results if dr.resume_id == r_id)
            )
            print(
                f"  {r_id}: API={api_scores[r_id]:.4f}, Direct={next(dr.final_score for dr in direct_results if dr.resume_id == r_id):.4f}, diff={diff:.6f}"
            )


if __name__ == "__main__":
    verify()
