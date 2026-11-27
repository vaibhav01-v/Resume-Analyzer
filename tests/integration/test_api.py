"""Integration tests for the Resume Screening FastAPI backend."""

import io
import sqlite3

import pytest
from fastapi.testclient import TestClient

pytestmark = pytest.mark.integration

from api.db import get_db, init_db
from api.main import create_app


@pytest.fixture
def test_db(tmp_path):
    """Provide a temporary SQLite database isolated per test session."""
    db_file = tmp_path / "test_screening.db"

    def override_get_db():
        conn = sqlite3.connect(str(db_file), timeout=10.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        try:
            yield conn
        finally:
            conn.close()

    init_db(str(db_file))
    return override_get_db, str(db_file)


@pytest.fixture
def client(test_db):
    """Provide a TestClient with overridden database dependency."""
    override_get_db, db_file_path = test_db
    app = create_app(db_path=db_file_path)
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client


def test_health_endpoint(client):
    """GET /health should return 200 with status ok."""
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert "version" in data


def test_rank_valid_resumes(client):
    """POST /rank with text JD and multiple resumes should return descending scores."""
    jd_text = (
        "Senior Python Engineer. Required: Python, FastAPI, Docker, SQL. "
        "Minimum 3 years of software engineering experience."
    )

    res1_content = (
        "Alice Smith\nSoftware Developer with 4 years experience.\n"
        "Skills: Python, FastAPI, Docker, PostgreSQL, Git."
    )
    res2_content = (
        "Bob Jones\nJunior Data Analyst with 1 year experience.\n"
        "Skills: Excel, Tableau, Basic Python."
    )
    res3_content = (
        "Carol White\nLead Backend Developer with 6 years experience.\n"
        "Skills: Python, Django, FastAPI, Kubernetes, Docker, SQL."
    )

    files = [
        ("resumes", ("alice.txt", io.BytesIO(res1_content.encode("utf-8")), "text/plain")),
        ("resumes", ("bob.txt", io.BytesIO(res2_content.encode("utf-8")), "text/plain")),
        ("resumes", ("carol.txt", io.BytesIO(res3_content.encode("utf-8")), "text/plain")),
    ]
    data = {
        "jd_text": jd_text,
        "method": "hybrid",
        "top_k": 3,
    }

    response = client.post("/rank", data=data, files=files)
    assert response.status_code == 200
    result = response.json()

    assert "run_id" in result
    assert result["total_resumes"] == 3
    assert len(result["failed_files"]) == 0
    assert len(result["results"]) == 3

    # Check rank ordering
    ranks = [r["rank"] for r in result["results"]]
    assert ranks == [1, 2, 3]

    scores = [r["final_score"] for r in result["results"]]
    assert scores == sorted(scores, reverse=True)

    # Check score breakdown and explanation presence
    top = result["results"][0]
    assert "score_breakdown" in top
    assert "tfidf_contribution" in top["score_breakdown"]
    assert "skill_contribution" in top["score_breakdown"]
    assert "experience_contribution" in top["score_breakdown"]
    assert len(top["explanation"]) > 0


def test_rank_with_corrupt_file(client):
    """POST /rank with 1 valid and 1 corrupt file should process valid and report error."""
    jd_text = "Data Scientist. Skills: Python, Machine Learning. 2 years experience."

    valid_content = "Dave Miller\nData Scientist with 3 years experience. Skills: Python, ML."
    corrupt_pdf_content = b"%PDF-1.4 corrupt junk bytes that cannot be parsed as valid PDF"

    files = [
        ("resumes", ("dave.txt", io.BytesIO(valid_content.encode("utf-8")), "text/plain")),
        ("resumes", ("broken.pdf", io.BytesIO(corrupt_pdf_content), "application/pdf")),
    ]
    data = {
        "jd_text": jd_text,
        "method": "hybrid",
    }

    response = client.post("/rank", data=data, files=files)
    assert response.status_code == 200
    result = response.json()

    assert result["total_resumes"] == 1
    assert len(result["failed_files"]) == 1
    assert result["failed_files"][0]["filename"] == "broken.pdf"
    assert len(result["results"]) == 1
    assert result["results"][0]["resume_id"] == "dave.txt"


def test_rank_invalid_extension(client):
    """POST /rank with unaccepted extension should return 422 Unprocessable Entity."""
    jd_text = "Software Engineer. Skills: Python."
    files = [
        (
            "resumes",
            ("malicious.exe", io.BytesIO(b"MZ header executable"), "application/octet-stream"),
        ),
    ]
    data = {"jd_text": jd_text}

    response = client.post("/rank", data=data, files=files)
    assert response.status_code == 422
    assert "Unsupported file extension" in response.json()["detail"]


def test_rank_empty_jd(client):
    """POST /rank without jd_text or jd_file should return 422."""
    files = [
        ("resumes", ("resume.txt", io.BytesIO(b"Python developer"), "text/plain")),
    ]
    data = {"jd_text": "   "}  # empty whitespace

    response = client.post("/rank", data=data, files=files)
    assert response.status_code == 422
    assert "Either jd_text string or jd_file upload must be provided" in response.json()["detail"]


def test_get_runs_and_run_detail(client):
    """Verify GET /runs and GET /runs/{run_id} retrieve historical screening runs."""
    jd_text = "Backend Engineer with Python and Docker. 2 years experience."
    files = [
        (
            "resumes",
            ("cand1.txt", io.BytesIO(b"Python dev 2 years experience with Docker"), "text/plain"),
        ),
    ]

    # 1. Create a run
    rank_resp = client.post("/rank", data={"jd_text": jd_text}, files=files)
    assert rank_resp.status_code == 200
    run_id = rank_resp.json()["run_id"]

    # 2. Query list of runs
    runs_resp = client.get("/runs")
    assert runs_resp.status_code == 200
    runs = runs_resp.json()
    assert len(runs) >= 1
    run_ids = [r["id"] for r in runs]
    assert run_id in run_ids

    # 3. Query single run detail
    detail_resp = client.get(f"/runs/{run_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert detail["id"] == run_id
    assert detail["n_resumes"] == 1
    assert len(detail["results"]) == 1
    assert detail["results"][0]["resume_id"] == "cand1.txt"


def test_export_run_csv(client):
    """Verify GET /runs/{run_id}/export produces downloadable CSV."""
    jd_text = "Frontend Engineer with React and JavaScript."
    files = [
        (
            "resumes",
            (
                "cand.txt",
                io.BytesIO(b"React and JavaScript developer with 3 years exp"),
                "text/plain",
            ),
        ),
    ]

    rank_resp = client.post("/rank", data={"jd_text": jd_text}, files=files)
    run_id = rank_resp.json()["run_id"]

    export_resp = client.get(f"/runs/{run_id}/export")
    assert export_resp.status_code == 200
    assert "text/csv" in export_resp.headers["content-type"]
    assert f"ranking_{run_id}.csv" in export_resp.headers["content-disposition"]

    content = export_resp.text
    lines = content.strip().split("\r\n" if "\r\n" in content else "\n")
    assert len(lines) >= 2
    header = lines[0]
    assert "rank" in header
    assert "resume_id" in header
    assert "final_score" in header
    assert "cand.txt" in lines[1]


def test_get_nonexistent_run(client):
    """Querying a non-existent run ID should return 404."""
    resp = client.get("/runs/non_existent_run_99999")
    assert resp.status_code == 404
    assert "not found" in resp.json()["detail"]
