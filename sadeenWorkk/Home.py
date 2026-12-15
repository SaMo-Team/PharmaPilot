from pathlib import Path

import streamlit as st

from common import (
    setup_page, render_sidebar, database_connection, page_header, stat_grid,
    chip, esc, empty_state, format_timestamp, ROLE_LABELS,
    agent_orb, approval_stepper, role_avatar, user_badge, DEMO_USERS,
)
from pharmapilot_agent import config, store

setup_page("Command Center", "💊")
user = render_sidebar()

# Read-only: the Command Center never runs the agent or changes data.
inbox_dir = Path(config.INBOX)
inbox_files = [p for p in inbox_dir.iterdir() if p.is_file()] if inbox_dir.exists() else []

data = {"db_ok": True, "pending": [], "runs": [], "files": [], "queued": 0, "audit": []}
try:
    with database_connection() as conn:
        data["pending"] = store.list_actions(conn, status="pending") or []
        data["runs"] = store.list_runs(conn, limit=8) or []
        data["files"] = store.list_files(conn) or []
        data["queued"] = conn.execute("SELECT COUNT(*) FROM outbox WHERE status='queued'").fetchone()[0]
        data["audit"] = conn.execute(
            "SELECT id, actor, event, created_at FROM audit_log ORDER BY id DESC LIMIT 8"
        ).fetchall()
except Exception as exc:  # the dashboard must stay usable even if the DB is unreachable
    data["db_ok"] = False
    st.error(f"Could not read the application database: {exc}")

pending_total = len(data["pending"])
mine = [a for a in data["pending"] if user["role"] in (a.get("required_role"), "admin")]
unprocessed = [f for f in data["files"] if not f.get("processed_at")]
failed_runs = [r for r in data["runs"] if r.get("status") in ("failed", "stopped")]

page_header(
    "Command Center",
    "Precision in <em>Every Batch.</em>",
    "Smarter Science. Safer Manufacturing. Live view of your files, approvals and agent runs.",
)

# The agent status follows the LATEST run only: old failures stay listed in Agent Trace,
# but they must not keep the status red once the agent is working again.
_latest = data["runs"][0] if data["runs"] else None  # list_runs returns newest first
_latest_status = (_latest or {}).get("status")
if _latest_status == "running":
    _state, _sub = "tool", f"Run #{_latest['id']} in progress"
elif _latest_status in ("failed", "stopped"):
    _state, _sub = "error", f"Last run #{_latest['id']} failed · see Agent Trace"
elif _latest:
    _state, _sub = "done", f"Last run #{_latest['id']} finished · ready for your next request"
else:
    _state, _sub = "done", "Ready · waiting for your first request"
st.html(agent_orb(_state, _sub))

stat_grid([
    ("Lab files", len(data["files"]), f"{len(unprocessed)} waiting for analysis · {len(inbox_files)} in inbox"),
    ("Pending approvals", pending_total, f"{len(mine)} need your role ({ROLE_LABELS.get(user['role'], user['role'])})"),
    ("Agent runs", len(data["runs"]), "Showing the latest 8" if len(data["runs"]) >= 8 else "Recorded so far"),
    ("Queued emails", data["queued"], "Waiting in the outbox"),
])

# Approval pipeline overview: the busiest stage glows.
_executed = sum(1 for a in data["audit"] if a["event"] == "executed")
_stage = 1 if pending_total else (3 if data["queued"] else 4)
st.html('<div class="pp-glass pp-card"><div class="pp-card-title">⛓ &nbsp;Approval pipeline</div>'
        + approval_stepper(_stage, counts=[pending_total + _executed, pending_total, _executed, data["queued"]]) + "</div>")

# Real navigation (st.page_link keeps the signed-in session).
nav = st.columns(5)
for col, (path, label, icon) in zip(nav, [
    ("pages/1_Ask_the_agent.py", "Ask the Agent", "🤖"),
    ("pages/2_Lab_files.py", "Lab Files", "🧪"),
    ("pages/3_Approvals.py", "Approvals", "✅"),
    ("pages/4_Agent_trace.py", "Agent Trace", "🔍"),
    ("pages/5_Outbox.py", "Outbox", "📧"),
]):
    with col:
        st.page_link(path, label=label, icon=icon, use_container_width=True)

st.html('<div style="height:10px"></div>')
left, right = st.columns([1.5, 1], gap="large")

with left:
    rows = []
    for run in data["runs"][:5]:
        rows.append((run.get("created_at"), "🤖", f"Run #{run.get('id')}: {(run.get('goal') or '')[:90]}", run.get("status", "unknown")))
    for ev in data["audit"][:5]:
        _role = next((u["role"] for u in DEMO_USERS.values() if u["username"] == ev["actor"]), None)
        rows.append((ev["created_at"], role_avatar(_role, 28) if _role else "✅", f"{ev['actor']} · {ev['event']}", ev["event"]))
    rows.sort(key=lambda r: str(r[0] or ""), reverse=True)

    st.html('<div class="pp-card-title">⌁ &nbsp;Recent activity</div>')
    if not rows:
        empty_state("🕘", "No activity yet", "Run the agent or upload a lab file and it will show up here.")
    else:
        body = "".join(
            f'<div class="pp-line"><span class="pp-mini-icon" style="background:none;">{icon}</span><span>{esc(text)}'
            f'<br><span style="color:#8FB9D0;font-size:11px;">{esc(format_timestamp(ts))}</span></span>'
            f'<strong>{chip(status)}</strong></div>'
            for ts, icon, text, status in rows[:8]
        )
        st.html(f'<div class="pp-glass pp-card" style="padding-top:6px;">{body}</div>')

with right:
    smtp = "Real delivery (SMTP)" if __import__("os").getenv("SMTP_HOST", "").strip() else "Demo mode"
    items = [
        ("◷", "Application database", chip("Connected", "ok") if data["db_ok"] else chip("Unavailable", "bad")),
        ("⌘", "Agent brain", chip(config.BRAIN, "info")),
        ("✉", "Email delivery", chip(smtp, "info")),
        ("⚠", "Failed runs (latest 8)", chip(len(failed_runs), "bad" if failed_runs else "ok")),
        ("✓", "Human approval", chip("Enabled", "ok")),
    ]
    body = "".join(
        f'<div class="pp-line"><span class="pp-mini-icon">{i}</span>{esc(t)}<strong>{v}</strong></div>'
        for i, t, v in items
    )
    st.html(f'<div class="pp-glass pp-card"><div class="pp-card-title"><span class="pp-dot"></span> System status</div>{body}</div>')

    if mine:
        st.warning(f"{len(mine)} action(s) are waiting for your decision.")
        st.page_link("pages/3_Approvals.py", label="Review approvals", icon="✅", use_container_width=True)

user_badge(user)
st.caption("PharmaPilot · RoboCraft 2.0 · SA MO Team · Pharmaceutical Intelligence")
