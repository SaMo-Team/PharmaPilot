"""Shared helpers for the local PharmaPilot screen (Streamlit).

Runs only on this laptop (localhost). All writes go through store.py functions,
so role checks and run-once execution stay enforced by the agent's code.
"""

from __future__ import annotations

import os
import shutil
import sys
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st  # noqa: E402

from pharmapilot_agent import config, store  # noqa: E402

# Demo users. No passwords: this screen runs only on the demo laptop.
USERS: dict[str, tuple[str, str]] = {
    "Sara - QA manager": ("sara", "qa_manager"),
    "Omar - QC supervisor": ("omar", "qc_supervisor"),
    "Lina - Procurement": ("lina", "procurement"),
    "Yousef - R&D lead": ("yousef", "rnd_lead"),
    "Planner - no approvals": ("planner", "planner"),
}

BRAINS = {
    "api": "Claude API (your key, paid per use)",
    "claude_code": "Claude Code (your Claude plan)",
    "offline": "Offline rules (lab files only, no internet)",
}

# Plain-English labels for the agent's tools (shown live while it works).
TOOL_LABELS = {
    "search_catalog": "Looking up products, materials or suppliers",
    "check_production_readiness": "Checking materials and stock for the batch (FEFO)",
    "list_lab_files": "Listing lab files",
    "evaluate_lab_file": "Checking every row of the lab file",
    "analyze_stability_trend": "Fitting the stability trend",
    "predict_assay_ml": "ML prediction of the next assay",
    "check_hplc_run": "Checking HPLC system suitability",
    "check_formulation_change": "Comparing the formulation change with the evidence",
    "get_api_dossier": "Reading the API dossier",
    "query_factory_db": "Reading the factory database (read-only)",
    "propose_purchase_order": "Proposing a purchase order (needs approval)",
    "propose_qa_alert": "Proposing a QA alert (needs approval)",
    "propose_hplc_retest": "Proposing an HPLC retest (needs approval)",
    "propose_data_correction": "Proposing a data correction (needs approval)",
    "propose_formulation_review": "Proposing an R&D review (needs approval)",
}

STATUS_ICON = {
    "pending": "🟡", "approved": "🔵", "rejected": "⚪", "executing": "⏳", "executed": "🟢", "failed": "🔴",
    "running": "⏳", "done": "🟢", "stopped": "🟠", "queued": "📨", "sent": "✅",
}

CSS = """
<style>
/* Arabic and English both read naturally: each paragraph picks its own direction. */
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li,
textarea, input { unicode-bidi: plaintext; text-align: start; }
.pp-card { border: 1px solid rgba(128,128,128,.25); border-radius: 10px; padding: .8rem 1rem; margin-bottom: .6rem; }
.pp-muted { color: rgba(128,128,128,.95); font-size: .9rem; }
</style>
"""


def setup_page() -> None:
    """Common look + sidebar (brain and user) for every page."""
    st.markdown(CSS, unsafe_allow_html=True)
    with st.sidebar:
        st.markdown("### 💊 PharmaPilot")
        st.caption("AI operations agent · local demo")
        if "brain" not in st.session_state:  # first visit: the brain chosen in .env
            st.session_state["brain"] = config.BRAIN if config.BRAIN in BRAINS else "offline"
        st.selectbox("Agent brain", list(BRAINS), format_func=BRAINS.get, key="brain")
        if st.session_state.get("brain") == "claude_code" and not claude_available():
            st.warning("Claude Code was not found. Install it and sign in, or use offline rules.")
        if st.session_state.get("brain") == "api" and not api_key_set():
            st.warning("No ANTHROPIC_API_KEY in .env. Add your key, then restart the screen.")
        st.selectbox("Signed in as", list(USERS), key="user_label")
        st.caption(f"Data as of {config.TODAY}")


def current_user() -> tuple[str, str]:
    """(user, role) chosen in the sidebar."""
    return USERS[st.session_state.get("user_label", next(iter(USERS)))]


def brain() -> str:
    return st.session_state.get("brain", config.BRAIN)


def api_key_set() -> bool:
    return bool(os.environ.get("ANTHROPIC_API_KEY", "").strip())


def api_spend_usd() -> float:
    """Real money spent through the API brain, from the run records (Claude Code and offline runs excluded)."""
    with db() as c:
        rows = c.execute("SELECT usage, cost_usd FROM runs WHERE cost_usd > 0").fetchall()
    import json

    return round(sum(r["cost_usd"] for r in rows
                     if (json.loads(r["usage"] or "{}") or {}).get("brain") != "claude_code"), 4)


def claude_available() -> bool:
    return bool(os.environ.get("PHARMAPILOT_CLAUDE_BIN") or shutil.which("claude"))


def db():
    """Open app.db for one page render: `with db() as c: ...`."""
    return closing(store.connect(config.APP_DB))


def tool_label(name: str) -> str:
    return TOOL_LABELS.get(name, name)


def status_badge(status: str) -> str:
    return f"{STATUS_ICON.get(status, '•')} {status}"


def link(page: str, label: str, icon: str) -> None:
    """Link to another page; skipped when the page is opened on its own (tests)."""
    from streamlit.errors import StreamlitPageNotFoundError

    try:
        st.page_link(page, label=label, icon=icon)
    except StreamlitPageNotFoundError:
        pass


@st.cache_resource
def _agent_lock():
    """One lock for the whole server: only one agent run (or reset) at a time."""
    import threading

    return threading.Lock()


def agent_busy() -> bool:
    return _agent_lock().locked()


def try_lock() -> bool:
    """Take the agent lock without waiting; False if a run is already going."""
    return _agent_lock().acquire(blocking=False)


def unlock() -> None:
    _agent_lock().release()


def flash(kind: str, text: str) -> None:
    """Keep a message for the next render (st.rerun would hide it)."""
    st.session_state["flash"] = (kind, text)


def show_flash() -> None:
    msg = st.session_state.pop("flash", None)
    if msg:
        {"error": st.error, "warning": st.warning}.get(msg[0], st.success)(msg[1])


BUSY_TEXT = "The agent is already working on another request. Wait for it to finish, then try again."
