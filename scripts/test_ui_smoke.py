"""Smoke test for Streamlit UI using AppTest."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent


def test_screen_page_loads():
    at = AppTest.from_file(str(ROOT / "frontend/pages/1_Screen.py"), default_timeout=15.0)
    at.run()
    assert not at.exception, f"AppTest raised exception on Screen page: {at.exception}"


def test_history_page_loads():
    at = AppTest.from_file(str(ROOT / "frontend/pages/2_History.py"), default_timeout=15.0)
    at.run()
    assert not at.exception, f"AppTest raised exception on History page: {at.exception}"


def test_app_main_loads():
    at = AppTest.from_file(str(ROOT / "frontend/app.py"), default_timeout=15.0)
    at.run()
    assert not at.exception, f"AppTest raised exception on main App page: {at.exception}"


if __name__ == "__main__":
    print("Testing AppTest on frontend/app.py...")
    test_app_main_loads()
    print("Testing AppTest on 1_Screen.py...")
    test_screen_page_loads()
    print("Testing AppTest on 2_History.py...")
    test_history_page_loads()
    print("All Streamlit pages rendered without exceptions!")
