
"""Smoke test: every page renders without an exception."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest


ROOT = Path(__file__).resolve().parent.parent
APP_DIR = ROOT / "app"

PAGES = sorted((APP_DIR / "pages").glob("*.py")) + [
    APP_DIR / "Home.py"
]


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
