import json

import streamlit as st

from common import (
    setup_page, render_sidebar, database_connection, page_header, stat_grid,
    chip, esc, empty_state, format_timestamp,
    agent_orb, tool_timeline, approval_stepper, role_avatar, user_badge,
)
from pharmapilot_agent import store

setup_page("Agent Trace", "🔍")
user = render_sidebar()

page_header(
    "Transparency",
    "Agent <em>Trace</em>",
    "See exactly what the agent did: every run, each step, and the actions it proposed. Read-only.",
)

try:
    with database_connection() as conn:
        runs = store.list_runs(conn, limit=50) or []

        stat_grid([
            ("Runs shown", len(runs), "Latest 50"),
            ("Completed", sum(r.get("status") == "done" for r in runs), "Status: done"),
            ("Failed / stopped", sum(r.get("status") in ("failed", "stopped") for r in runs), "Need attention"),
            ("Total cost (USD)", f"{sum(r.get('cost_usd') or 0 for r in runs):.4f}", "API-equivalent estimate"),
        ])

        st.html('<div class="pp-card-title">🤖 &nbsp;Runs</div>')
        if not runs:
            empty_state("🔍", "No agent runs yet", "Runs appear here after you ask the agent or analyze a lab file.")

        for run in runs:
            run_id = run.get("id", run.get("run_id"))
            status = run.get("status", "unknown")
            goal = (run.get("goal") or "")[:80]

            with st.expander(f"Run #{run_id} · {status} · {goal}", expanded=False):
                st.html(
                    f'{chip(status)} &nbsp;{chip(run.get("source", "—"), "muted")} '
                    f'&nbsp;<span style="color:#8FB9D0;font-size:12px;">{esc(format_timestamp(run.get("created_at")))}</span>'
                )
                st.markdown(f"**Goal:** {run.get('goal', '—')}")
                if run.get("final_text"):
                    st.markdown("**Final response**")
                    st.write(run["final_text"])

                try:
                    details = store.get_run(conn, run_id)
                except Exception:
                    st.warning("Run details are unavailable.")
                    continue

                steps = details.get("steps", [])
                _tl = [{"name": x.get("name") or x.get("kind", "step"), "state": "error" if x.get("kind") == "error" else "done",
                        "ms": x.get("ms")} for x in steps if x.get("kind") != "text"]
                st.html(agent_orb({"done": "done", "failed": "error", "stopped": "error", "running": "tool"}.get(status, "thinking"),
                                  f"Run #{run_id} · {len(_tl)} tool steps"))
                if _tl:
                    st.html(tool_timeline(_tl))
                st.markdown(f"**Execution steps ({len(steps)})**")
                if not steps:
                    st.caption("No execution steps recorded.")
                else:
                    for i, step in enumerate(steps, 1):
                        kind = "bad" if step.get("kind") == "error" else "info"
                        with st.expander(f"Step {i} · {step.get('kind', '')} · {step.get('name', '')} · {step.get('ms', 0)} ms"):
                            st.html(chip(step.get("kind", "step"), kind))
                            st.caption("Input")
                            st.json(step.get("input") or {})
                            st.caption("Output")
                            st.json(step.get("output") or {})

                actions = details.get("actions", [])
                st.markdown(f"**Proposed actions ({len(actions)})**")
                if not actions:
                    st.caption("No actions associated with this run.")
                for a in actions:
                    _st = a.get("status", "unknown")
                    _stage = {"pending": 1, "approved": 2, "executed": 4, "failed": 2, "rejected": 1}.get(_st, 1)
                    _bad = {"failed": 2, "rejected": 1}.get(_st)
                    st.html(approval_stepper(_stage, failed_at=_bad))
                    st.html(f'{role_avatar(a.get("required_role"), 24)} &nbsp;#{a.get("id")} · {esc(a.get("action_type"))} · {esc(a.get("title"))} &nbsp;{chip(a.get("status", "unknown"))}')

except Exception as exc:
    st.error(f"Could not load agent traces: {exc}")

# ------------------------------------------------------------------ Audit log
st.divider()
st.html('<div class="pp-card-title">📜 &nbsp;Audit log</div>')
st.caption("Complete history of approvals, rejections and executions.")

try:
    with database_connection() as conn:
        rows = conn.execute(
            "SELECT id, actor, event, detail, created_at FROM audit_log ORDER BY id DESC LIMIT 200"
        ).fetchall()

    if not rows:
        empty_state("📜", "No audit events yet", "Decisions made on the Approvals page are recorded here.")
    else:
        def short(detail):
            try:
                return json.dumps(json.loads(detail), ensure_ascii=False) if detail else ""
            except (ValueError, TypeError):
                return str(detail)

        st.dataframe(
            [{"ID": r["id"], "Event": r["event"], "Actor": r["actor"],
              "Date": format_timestamp(r["created_at"]), "Details": short(r["detail"])} for r in rows],
            use_container_width=True, hide_index=True,
        )
except Exception as exc:
    st.error(f"Could not load audit log: {exc}")

user_badge(user, "Trace viewer accessed by")
st.caption("Execution history is read-only.")
