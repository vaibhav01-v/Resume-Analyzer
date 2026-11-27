"""Integration edge-case tests: duplicate filenames, limit exceeded, and concurrent requests."""

import concurrent.futures
import io
import sqlite3

import pytest
from fastapi.testclient import TestClient

from api.db import get_db, init_db
from api.main import create_app

pytestmark = pytest.mark.integration


@pytest.fixture
def test_edge_db(tmp_path):
    """Provide isolated SQLite database for API edge case tests."""
    db_file = tmp_path / "edge_screening.db"

    def override_get_db():
        conn = sqlite3.connect(str(db_file), timeout=15.0, check_same_thread=False)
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
def edge_client(test_edge_db):
    """Provide TestClient wrapping isolated app."""
    override_get_db, db_file_path = test_edge_db
    app = create_app(db_path=db_file_path)
    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as client:
        yield client


def test_duplicate_filenames_in_one_request(edge_client):
    """Uploading two files with identical names should safely process both without overwriting collision."""
    jd_text = "Python engineer with Docker and SQL skills. 2 years experience."
    res1 = b"Candidate Alpha. 3 years experience. Skills: Python, Docker, SQL."
    res2 = b"Candidate Beta. 5 years experience. Skills: Python, Kubernetes, AWS, SQL."

    files = [
        ("resumes", ("resume.txt", io.BytesIO(res1), "text/plain")),
        ("resumes", ("resume.txt", io.BytesIO(res2), "text/plain")),
    ]
    data = {"jd_text": jd_text, "method": "hybrid"}

    response = edge_client.post("/rank", data=data, files=files)
    assert response.status_code == 200
    res = response.json()
    assert res["total_resumes"] == 2
    assert len(res["results"]) == 2


def test_exceeding_max_resumes_limit(edge_client):
    """Submitting more resumes than configured limit (50) should return 422."""
    jd_text = "Python engineer. 2 years experience."
    files = [
        ("resumes", (f"cand_{i}.txt", io.BytesIO(b"Python developer with SQL."), "text/plain"))
        for i in range(51)
    ]
    data = {"jd_text": jd_text, "method": "hybrid"}

    response = edge_client.post("/rank", data=data, files=files)
    assert response.status_code == 422
    assert "exceeds maximum limit" in response.json()["detail"]


def test_concurrent_screening_requests(edge_client):
    """Concurrent parallel /rank calls should execute safely without SQLite locking errors."""
    jd_text = (
        "Senior Python Backend Engineer. Required: Python, FastAPI, Docker. 3 years experience."
    )
    resume_bytes = b"Jane Doe\n4 years experience in Python, FastAPI, Docker, PostgreSQL."

    def make_call(call_id: int):
        files = [("resumes", (f"worker_{call_id}.txt", io.BytesIO(resume_bytes), "text/plain"))]
        resp = edge_client.post("/rank", data={"jd_text": jd_text, "method": "hybrid"}, files=files)
        return resp.status_code, resp.json()

    # Dispatch 4 concurrent requests
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = [executor.submit(make_call, i) for i in range(4)]
        results = [f.result() for f in concurrent.futures.as_completed(futures)]

    # All 4 parallel requests must succeed
    for status_code, body in results:
        assert status_code == 200
        assert "run_id" in body
        assert body["total_resumes"] == 1
