"""Unhappy path tests for frontend API client and UI behavior:
1. Stop/kill backend and click rank -> raises friendly APIClientError with advice to start uvicorn
2. Empty file -> reported in failed_files or 422
3. Wrong file type (.exe) -> 422 rejected
4. Empty JD -> 422 rejected
"""

import sys
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

from frontend.api_client import APIClient, APIClientError


def test_unhappy_paths():
    client = APIClient()

    # 1. Test offline backend
    print("\n--- Test 1: Testing offline backend behavior ---")
    offline_client = APIClient(base_url="http://127.0.0.1:9999")  # Port where nothing runs
    try:
        offline_client.rank_resumes(jd_text="Python", resumes=[("a.txt", b"txt", "text/plain")])
        print("FAILED: Did not raise on offline backend!")
    except APIClientError as e:
        print(f'PASSED: Friendly error raised -> "{e.message}"')
        assert (
            "Cannot connect to screening server" in e.message
            or "Ensure uvicorn is running" in e.message
        )

    # 2. Test empty file submission alone
    print("\n--- Test 2: Uploading empty file alone ---")
    try:
        client.rank_resumes(jd_text="Python Engineer", resumes=[("empty.txt", b"", "text/plain")])
        print("FAILED: Did not raise on empty resumes!")
    except APIClientError as e:
        print(f'PASSED: Handled with plain text 422 -> "{e.message}"')
        assert e.status_code == 422

    # 3. Test wrong file extension (.exe)
    print("\n--- Test 3: Uploading wrong extension (.exe) ---")
    try:
        client.rank_resumes(
            jd_text="Python Engineer",
            resumes=[("malicious.exe", b"binary", "application/octet-stream")],
        )
        print("FAILED: Did not raise on .exe!")
    except APIClientError as e:
        print(f'PASSED: Handled with plain text 422 -> "{e.message}"')
        assert "Unsupported file extension" in e.message
        assert e.status_code == 422

    # 4. Test missing/empty JD
    print("\n--- Test 4: Submitting with empty JD ---")
    try:
        client.rank_resumes(
            jd_text="   ",
            resumes=[("valid.txt", b"Python dev with 3 years experience", "text/plain")],
        )
        print("FAILED: Did not raise on empty JD!")
    except APIClientError as e:
        print(f'PASSED: Handled with plain text 422 -> "{e.message}"')
        assert "Either jd_text string or jd_file upload must be provided" in e.message
        assert e.status_code == 422


if __name__ == "__main__":
    test_unhappy_paths()
