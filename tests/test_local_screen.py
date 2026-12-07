"""Tests for the local Streamlit screen (no browser, offline brain, temp app.db)."""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from pharmapilot_agent import config, store

ROOT = Path(__file__).resolve().parent.parent
APP = ROOT / "local_screen"
sys.path.insert(0, str(APP))
VIEWS = sorted((APP / "views").glob("*.py"))


@pytest.fixture()
def demo(tmp_path, monkeypatch):
    """Fresh app.db and a copy of the lab inbox, so tests never touch the real ones."""
    inbox = tmp_path / "inbox"
    shutil.copytree(ROOT / "data" / "inbox", inbox)
    monkeypatch.setattr(config, "APP_DB", tmp_path / "app.db")
    monkeypatch.setattr(config, "INBOX", inbox)
    monkeypatch.setattr(config, "FACTORY_DB", ROOT / "data" / "pharmapilot.db")
    return tmp_path


def page(path: Path, user: str = "Sara - QA manager") -> AppTest:
    at = AppTest.from_file(str(path), default_timeout=60)
    at.session_state["brain"] = "offline"
    at.session_state["user_label"] = user
    return at


def test_main_app_opens(demo):
    at = AppTest.from_file(str(APP / "main.py"), default_timeout=60).run()
    assert not at.exception
    assert any("PharmaPilot" in t.value for t in at.title)


@pytest.mark.parametrize("view", VIEWS, ids=lambda p: p.name)
def test_every_page_opens_on_an_empty_demo(demo, view):
    at = page(view).run()
    assert not at.exception, at.exception


def test_daily_check_then_wrong_role_refused_then_right_role_executes_once(demo):
    lab = page(APP / "views" / "lab_files.py").run()
    next(b for b in lab.button if b.label == "Run the daily check now").click().run()
    assert not lab.exception
    conn = store.connect(config.APP_DB)
    pending = store.list_actions(conn, status="pending")
    assert len(pending) == 6
    qa = next(a for a in pending if a["action_type"] == "qa_alert")
    conn.close()

    # Lina (procurement) tries to approve a QA alert: refused, nothing changes.
    wrong = page(APP / "views" / "approvals.py", "Lina - Procurement").run()
    wrong.button(key=f"ok_{qa['id']}").click().run()
    assert any("Refused" in e.value for e in wrong.error)
    assert store.get_action(store.connect(config.APP_DB), qa["id"])["status"] == "pending"

    # Sara (QA manager) approves with a note: executed once, e-mail queued.
    right = page(APP / "views" / "approvals.py", "Sara - QA manager").run()
    right.text_input(key=f"note_{qa['id']}").input("checked with lab").run()
    right.button(key=f"ok_{qa['id']}").click().run()
    conn = store.connect(config.APP_DB)
    action = store.get_action(conn, qa["id"])
    assert action["status"] == "executed" and action["note"] == "checked with lab"
    assert conn.execute("SELECT count(*) FROM outbox").fetchone()[0] == 1

    outbox = page(APP / "views" / "outbox.py").run()
    outbox.button[0].click().run()
    assert conn.execute("SELECT status FROM outbox").fetchone()[0] == "sent"


def test_offline_brain_explains_it_cannot_answer_free_goals(demo):
    at = page(APP / "views" / "ask.py").run()
    at.text_area(key="goal").input("Can we make 200000 Paracetamol tablets?").run()
    next(b for b in at.button if b.label == "Run the agent").click().run()
    assert not at.exception
    assert any("lab files" in m.value for m in at.markdown)


def test_second_run_is_refused_while_the_agent_is_busy(demo):
    import common

    assert common.try_lock()
    try:
        at = page(APP / "views" / "lab_files.py").run()
        next(b for b in at.button if b.label == "Run the daily check now").click().run()
        assert any("already working" in w.value for w in at.warning)
        assert store.list_actions(store.connect(config.APP_DB)) == []
    finally:
        common.unlock()


def test_old_approve_button_does_nothing_after_a_reset(demo):
    conn = store.connect(config.APP_DB)
    run = store.start_run(conn, "x", "cli")
    old = store.propose_action(conn, run, "purchase_order", "Old PO", {
        "material_id": 33, "material_name": "Povidone", "quantity": 10.0, "unit": "kg",
        "supplier_id": 5, "supplier_name": "S5", "reason": "r"}, "why", ["e"])
    conn.close()
    at = page(APP / "views" / "approvals.py", "Lina - Procurement").run()   # page shows the old proposal

    # Reset in another tab, and a different proposal gets the same id.
    config.APP_DB.unlink()
    conn = store.connect(config.APP_DB)
    store.propose_action(conn, store.start_run(conn, "y", "cli"), "purchase_order", "New PO", {
        "material_id": 1, "material_name": "Other", "quantity": 99.0, "unit": "kg",
        "supplier_id": 1, "supplier_name": "S1", "reason": "r"}, "why", ["e"])
    conn.close()

    at.button(key=f"ok_{old}").click().run()
    assert any("changed" in e.value for e in at.error)
    assert store.get_action(store.connect(config.APP_DB), old)["status"] == "pending"


def test_reset_clears_the_demo(demo):
    conn = store.connect(config.APP_DB)
    store.start_run(conn, "x", "cli")
    conn.close()
    at = page(APP / "views" / "overview.py").run()
    at.checkbox(key="reset_sure").check().run()
    next(b for b in at.button if b.label == "Reset").click().run()
    assert not at.exception
    assert any("from zero" in s.value for s in at.success)
    assert store.list_runs(store.connect(config.APP_DB)) == []
