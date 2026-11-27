"""HTTP client for communicating with the FastAPI screening backend.

Encapsulates all network communication, timeout handling, and user-friendly error translation.
No scoring or business logic resides in this module.
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, BinaryIO, Dict, List, Optional, Tuple, Union
import httpx

from resume_screener.utils.config_loader import load_yaml_config


def get_api_base_url() -> str:
    """Resolve API base URL from environment or configuration file."""
    env_url = os.environ.get("API_BASE_URL")
    if env_url and env_url.strip():
        return env_url.strip().rstrip("/")
    try:
        cfg = load_yaml_config("configs/config.yaml")
        return str(cfg.get("frontend", {}).get("api_base_url", "http://127.0.0.1:8000")).rstrip("/")
    except Exception:
        return "http://127.0.0.1:8000"


def get_timeout_seconds() -> float:
    """Retrieve default request timeout from configuration."""
    try:
        cfg = load_yaml_config("configs/config.yaml")
        return float(cfg.get("frontend", {}).get("timeout_seconds", 30.0))
    except Exception:
        return 30.0


class APIClientError(Exception):
    """Custom exception for structured API failures with human-readable messaging."""
    def __init__(self, message: str, status_code: Optional[int] = None, details: Optional[Any] = None) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.details = details


class APIClient:
    """Client class coordinating all REST API communication with FastAPI backend."""

    def __init__(self, base_url: Optional[str] = None, timeout: Optional[float] = None) -> None:
        self.base_url = (base_url or get_api_base_url()).rstrip("/")
        self.timeout = timeout or get_timeout_seconds()

    def check_health(self) -> Dict[str, Any]:
        """Verify that the FastAPI backend is running and healthy.
        
        Returns:
            JSON response dict from GET /health.
        
        Raises:
            APIClientError: If server is offline or unreachable.
        """
        url = f"{self.base_url}/health"
        try:
            with httpx.Client(timeout=3.0) as client:
                resp = client.get(url)
                resp.raise_for_status()
                return resp.json()
        except httpx.ConnectError:
            raise APIClientError(
                "Backend service is not running or unreachable at "
                f"{self.base_url}. Please start it with: uvicorn api.main:app --reload"
            )
        except httpx.TimeoutException:
            raise APIClientError(f"Health check timed out contacting backend at {self.base_url}.")
        except Exception as exc:
            raise APIClientError(f"Health check failed: {exc}")

    def rank_resumes(
        self,
        jd_text: Optional[str] = None,
        jd_file: Optional[Tuple[str, BinaryIO, str]] = None,
        resumes: Optional[List[Tuple[str, BinaryIO, str]]] = None,
        method: str = "hybrid",
        top_k: Optional[int] = None,
    ) -> Dict[str, Any]:
        """Submit job description and resumes for screening and ranking.

        Args:
            jd_text: Text content of the job description.
            jd_file: Optional tuple of (filename, file_bytes, mime_type) for JD.
            resumes: List of tuples (filename, file_bytes, mime_type).
            method: Matching methodology ("hybrid", "tfidf", "keyword").
            top_k: Optional integer limit on ranked candidates returned.

        Returns:
            Parsed JSON dict with run_id, results list, and failed_files.

        Raises:
            APIClientError: On network, timeout, or validation errors.
        """
        url = f"{self.base_url}/rank"
        data: Dict[str, Any] = {"method": method}
        if jd_text and jd_text.strip():
            data["jd_text"] = jd_text.strip()
        if top_k is not None and top_k > 0:
            data["top_k"] = top_k

        files: List[Tuple[str, Tuple[str, Any, str]]] = []
        if jd_file is not None:
            files.append(("jd_file", jd_file))

        if resumes:
            for r_file in resumes:
                files.append(("resumes", r_file))

        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.post(url, data=data, files=files)
                if resp.status_code == 422:
                    error_detail = resp.json().get("detail", "Validation error occurred.")
                    if isinstance(error_detail, list):
                        msg = "; ".join(e.get("msg", str(e)) for e in error_detail)
                    else:
                        msg = str(error_detail)
                    raise APIClientError(f"Validation Error: {msg}", status_code=422, details=error_detail)
                
                resp.raise_for_status()
                return resp.json()
        except httpx.ConnectError:
            raise APIClientError(
                f"Cannot connect to screening server at {self.base_url}. Ensure uvicorn is running."
            )
        except httpx.TimeoutException:
            raise APIClientError(
                f"The screening request timed out after {self.timeout}s. Try uploading fewer files at once."
            )
        except APIClientError:
            raise
        except Exception as exc:
            raise APIClientError(f"Unexpected error communicating with API: {exc}")

    def get_runs(self) -> List[Dict[str, Any]]:
        """Fetch list of historical screening runs."""
        url = f"{self.base_url}/runs"
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(url)
                resp.raise_for_status()
                return resp.json()
        except httpx.ConnectError:
            raise APIClientError(f"Backend not reachable at {self.base_url}.")
        except Exception as exc:
            raise APIClientError(f"Failed to retrieve runs: {exc}")

    def get_run_detail(self, run_id: str) -> Dict[str, Any]:
        """Fetch full details and candidate rankings for a specific run."""
        url = f"{self.base_url}/runs/{run_id}"
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(url)
                if resp.status_code == 404:
                    raise APIClientError(f"Screening run '{run_id}' not found.", status_code=404)
                resp.raise_for_status()
                return resp.json()
        except httpx.ConnectError:
            raise APIClientError(f"Backend not reachable at {self.base_url}.")
        except APIClientError:
            raise
        except Exception as exc:
            raise APIClientError(f"Failed to retrieve run details for '{run_id}': {exc}")

    def export_run_csv(self, run_id: str) -> str:
        """Download CSV export string for a specific screening run."""
        url = f"{self.base_url}/runs/{run_id}/export"
        try:
            with httpx.Client(timeout=10.0) as client:
                resp = client.get(url)
                if resp.status_code == 404:
                    raise APIClientError(f"Run '{run_id}' not found for export.", status_code=404)
                resp.raise_for_status()
                return resp.text
        except httpx.ConnectError:
            raise APIClientError(f"Backend not reachable at {self.base_url}.")
        except APIClientError:
            raise
        except Exception as exc:
            raise APIClientError(f"Failed to export CSV for '{run_id}': {exc}")
