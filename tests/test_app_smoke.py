
"""Smoke test: every page renders without an exception."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parent.parent
APP_DIR = ROOT / "sadeenWorkk"  # the team's Streamlit screen (Home.py + pages/)

PAGES = sorted((APP_DIR / "pages").glob("*.py")) + [
    APP_DIR / "Home.py"
]


def test_screen_folder_has_home_and_five_pages():
    """Fails loudly if the screen folder is moved or renamed (instead of silently testing nothing)."""
    assert (APP_DIR / "Home.py").exists(), f"Home.py not found in {APP_DIR}"
    assert len(PAGES) == 6, f"expected Home.py + 5 pages, found {[p.name for p in PAGES]}"


@pytest.mark.parametrize("page", PAGES, ids=lambda page: page.name)
def test_page_renders(page, tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(APP_DIR))

    monkeypatch.setenv(
        "PHARMAPILOT_APP_DB",
        str(tmp_path / "app.db"),
    )
    monkeypatch.setenv("PHARMAPILOT_BRAIN", "offline")

    app = AppTest.from_file(str(page)).run(timeout=30)

    assert not app.exception
