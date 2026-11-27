"""Adversarial stress test script:
1. Upload .exe file
2. Upload empty file
3. Upload renamed .txt pretending to be .pdf (corrupted PDF)
4. Upload filename like ../../evil.pdf (path traversal attempt)
5. Inspect response codes, error details, and security handling
"""

import io
from pathlib import Path

import httpx

SERVER_URL = "http://127.0.0.1:8000"


def test_breaking_cases():
    jd_path = Path("data/sample_jds/jd_01_data_scientist.txt")
    with open(jd_path, "r", encoding="utf-8") as f:
        jd_text = f.read()

    with httpx.Client(timeout=15.0) as client:
        # Case 1: .exe file
        print("\n--- Test Case 1: Upload a .exe file ---")
        files = [
            (
                "resumes",
                (
                    "trojan.exe",
                    io.BytesIO(b"MZ\x90\x00\x03\x00\x00\x00Fake binary payload"),
                    "application/x-msdownload",
                ),
            )
        ]
        r1 = client.post(f"{SERVER_URL}/rank", data={"jd_text": jd_text}, files=files)
        print(f"Status Code: {r1.status_code}")
        print(f"Detail: {r1.json().get('detail')}")
        assert r1.status_code == 422, f"Expected 422, got {r1.status_code}"

        # Case 2: Empty file
        print("\n--- Test Case 2: Upload an empty .txt file ---")
        files = [("resumes", ("empty_resume.txt", io.BytesIO(b""), "text/plain"))]
        r2 = client.post(f"{SERVER_URL}/rank", data={"jd_text": jd_text}, files=files)
        print(f"Status Code: {r2.status_code}")
        print(f"Response: {r2.json()}")
        # Empty file alone should fail 422 because 0 valid resumes were extractable
        assert r2.status_code == 422, f"Expected 422, got {r2.status_code}"

        # Case 2b: Empty file alongside a valid file (graceful skip)
        print("\n--- Test Case 2b: Empty file alongside a valid resume ---")
        valid_bytes = (
            b"John Doe\nData Scientist with 3 years experience. Skills: Python, Machine Learning."
        )
        files = [
            ("resumes", ("empty_resume.txt", io.BytesIO(b""), "text/plain")),
            ("resumes", ("valid.txt", io.BytesIO(valid_bytes), "text/plain")),
        ]
        r2b = client.post(f"{SERVER_URL}/rank", data={"jd_text": jd_text}, files=files)
        print(f"Status Code: {r2b.status_code}")
        res2b = r2b.json()
        print(
            f"Total processed: {res2b.get('total_resumes')}, Failed files: {res2b.get('failed_files')}"
        )
        assert r2b.status_code == 200
        assert len(res2b["failed_files"]) == 1
        assert res2b["failed_files"][0]["filename"] == "empty_resume.txt"

        # Case 3: Renamed .txt pretending to be a PDF (corrupt PDF)
        print("\n--- Test Case 3: Renamed .txt pretending to be a .pdf ---")
        fake_pdf = b"This is just raw plaintext with no PDF headers or xref tables whatsoever."
        files = [
            ("resumes", ("fake_resume.pdf", io.BytesIO(fake_pdf), "application/pdf")),
            ("resumes", ("valid.txt", io.BytesIO(valid_bytes), "text/plain")),
        ]
        r3 = client.post(f"{SERVER_URL}/rank", data={"jd_text": jd_text}, files=files)
        print(f"Status Code: {r3.status_code}")
        res3 = r3.json()
        print(
            f"Total processed: {res3.get('total_resumes')}, Failed files: {res3.get('failed_files')}"
        )
        assert r3.status_code == 200
        assert len(res3["failed_files"]) == 1
        assert res3["failed_files"][0]["filename"] == "fake_resume.pdf"

        # Case 4: Path traversal attempt (../../evil.pdf)
        print("\n--- Test Case 4: Path traversal attempt (../../evil.pdf) ---")
        traversal_bytes = b"Attacker resume\nSkills: Python, SQL. 2 years experience."
        files = [
            ("resumes", ("../../evil.pdf", io.BytesIO(traversal_bytes), "application/pdf")),
            ("resumes", ("valid.txt", io.BytesIO(valid_bytes), "text/plain")),
        ]
        r4 = client.post(f"{SERVER_URL}/rank", data={"jd_text": jd_text}, files=files)
        print(f"Status Code: {r4.status_code}")
        res4 = r4.json()
        print(f"Total processed: {res4.get('total_resumes')}")
        print(f"Results resume_ids: {[r['resume_id'] for r in res4.get('results', [])]}")
        print(f"Failed files: {res4.get('failed_files')}")
        # Ensure sanitized filename is basename 'evil.pdf' without any path components
        all_ids = [r["resume_id"] for r in res4.get("results", [])] + [
            f["filename"] for f in res4.get("failed_files", [])
        ]
        assert not any(".." in name or "/" in name or "\\" in name for name in all_ids), (
            f"Path traversal leaked into resume names: {all_ids}"
        )
        print("Path traversal successfully sanitized to basename!")


if __name__ == "__main__":
    test_breaking_cases()
