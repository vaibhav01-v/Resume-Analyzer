"""Unit tests for the frontend API client with mocked HTTP interactions."""

import io
from unittest.mock import MagicMock, patch

import httpx
import pytest

from frontend.api_client import APIClient, APIClientError


@pytest.fixture
def client():
    return APIClient(base_url="http://testserver:8000", timeout=5.0)


def test_check_health_success(client):
    """check_health should return parsed JSON when server responds 200."""
    with patch("httpx.Client.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {"status": "ok", "version": "0.1.0"}
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        result = client.check_health()
        assert result["status"] == "ok"
        assert result["version"] == "0.1.0"


def test_check_health_connection_error(client):
    """check_health should raise a descriptive APIClientError when server is offline."""
    with patch("httpx.Client.get", side_effect=httpx.ConnectError("Connection refused")):
        with pytest.raises(APIClientError) as exc_info:
            client.check_health()
        assert "Backend service is not running or unreachable" in str(exc_info.value)


def test_rank_resumes_success(client):
    """rank_resumes should format multipart payload and return ranking data."""
    with patch("httpx.Client.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "run_id": "run_test123",
            "method": "hybrid",
            "total_resumes": 1,
            "results": [{"rank": 1, "resume_id": "alice.pdf", "final_score": 0.85}],
            "failed_files": [],
        }
        mock_resp.raise_for_status = MagicMock()
        mock_post.return_value = mock_resp

        resumes = [("alice.pdf", io.BytesIO(b"resume content"), "application/pdf")]
        result = client.rank_resumes(
            jd_text="Data Scientist",
            resumes=resumes,
            method="hybrid",
            top_k=5,
        )

        assert result["run_id"] == "run_test123"
        assert len(result["results"]) == 1
        assert result["results"][0]["resume_id"] == "alice.pdf"


def test_rank_resumes_422_friendly_error(client):
    """rank_resumes should unpack 422 validation detail into plain text."""
    with patch("httpx.Client.post") as mock_post:
        mock_resp = MagicMock()
        mock_resp.status_code = 422
        mock_resp.json.return_value = {
            "detail": "Unsupported file extension '.exe' for file 'trojan.exe'"
        }
        mock_post.return_value = mock_resp

        with pytest.raises(APIClientError) as exc_info:
            client.rank_resumes(
                jd_text="Dev",
                resumes=[("trojan.exe", io.BytesIO(b"MZ"), "application/octet-stream")],
            )

        assert "Validation Error" in str(exc_info.value)
        assert "Unsupported file extension '.exe'" in str(exc_info.value)


def test_rank_resumes_timeout_handling(client):
    """rank_resumes should raise a helpful error on timeout."""
    with patch("httpx.Client.post", side_effect=httpx.TimeoutException("Read timeout")):
        with pytest.raises(APIClientError) as exc_info:
            client.rank_resumes(
                jd_text="Job", resumes=[("cand.txt", io.BytesIO(b"text"), "text/plain")]
            )
        assert "timed out after" in str(exc_info.value)


def test_get_runs_and_detail(client):
    """get_runs and get_run_detail should return formatted runs and candidate details."""
    with patch("httpx.Client.get") as mock_get:
        # Mock get_runs
        mock_resp1 = MagicMock()
        mock_resp1.status_code = 200
        mock_resp1.json.return_value = [{"id": "run_1", "n_resumes": 3, "method": "hybrid"}]
        mock_resp1.raise_for_status = MagicMock()

        mock_get.return_value = mock_resp1
        runs = client.get_runs()
        assert len(runs) == 1
        assert runs[0]["id"] == "run_1"

        # Mock get_run_detail
        mock_resp2 = MagicMock()
        mock_resp2.status_code = 200
        mock_resp2.json.return_value = {
            "id": "run_1",
            "results": [{"rank": 1, "resume_id": "bob.pdf"}],
        }
        mock_resp2.raise_for_status = MagicMock()

        mock_get.return_value = mock_resp2
        detail = client.get_run_detail("run_1")
        assert detail["id"] == "run_1"
        assert len(detail["results"]) == 1


def test_export_run_csv(client):
    """export_run_csv should return downloadable CSV raw text."""
    with patch("httpx.Client.get") as mock_get:
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.text = "rank,resume_id,final_score\n1,cand.pdf,0.88\n"
        mock_resp.raise_for_status = MagicMock()
        mock_get.return_value = mock_resp

        csv_text = client.export_run_csv("run_test")
        assert "rank,resume_id,final_score" in csv_text
        assert "cand.pdf" in csv_text
