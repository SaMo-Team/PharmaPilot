import time

import streamlit as st

from common import (
    setup_page, render_sidebar, database_connection, page_header, stat_grid, chip, esc, empty_state,
    agent_orb, tool_timeline, approval_stepper, user_badge,
)
from pharmapilot_agent import config, store
from pharmapilot_agent.loop import run_goal
from pharmapilot_agent.pdf_report import build_pdf_report

setup_page("Ask the Agent", "🤖")
user = render_sidebar()

page_header(
    "AI Agent",
    "Ask the <em>Agent</em>",
    "Describe a pharmaceutical manufacturing task and PharmaPilot will analyze it, "
    "show every step, and propose actions for human approval.",
)

EXAMPLES = {
    "M1 · Batch & Inventory": "هل نقدر نصنع 200000 حبة Paracetamol 500 mg بتاريخ 2026-12-01؟",
    "M2 · Stability Monitor": "Analyze stability study 104 and identify any OOT or OOS results.",
    "M3 · API Intelligence": "Give me the verified dossier for montelukast sodium and any regulatory concerns.",
}


def _use_example(text):
    st.session_state["ask_goal"] = text


def _start_job():
    # Runs before the script reruns: the job is fixed here, then the button is disabled while it executes.
    goal = st.session_state.get("ask_goal", "").strip()
    if goal and not st.session_state.get("ask_job"):
        st.session_state["ask_job"] = goal


busy = bool(st.session_state.get("ask_job"))

st.html('<div class="pp-card-title">✧ &nbsp;Quick examples</div>')
cols = st.columns(len(EXAMPLES))
for col, (label, text) in zip(cols, EXAMPLES.items()):
    with col:
        st.button(label, key=f"ex_{label}", on_click=_use_example, args=(text,), disabled=busy, use_container_width=True)

st.text_area(
    "What would you like PharmaPilot to do?",
    key="ask_goal",
    height=150,
    placeholder="Enter your request here…",
    disabled=busy,
)
st.button(
    "Working…" if busy else "Run Agent",
    type="primary",
    on_click=_start_job,
    disabled=busy or not st.session_state.get("ask_goal", "").strip(),
)

job = st.session_state.get("ask_job")
if job:
    events = []
    started = time.time()
    timeline = []  # one dot per tool on the connected line

    with st.status("PharmaPilot is working…", expanded=True) as status_box:
        orb_ph = st.empty()
        tl_ph = st.empty()
        text_ph = st.empty()
        orb_ph.html(agent_orb("thinking", "Reading your request…"))

        def live(event):
            """Called by the agent for every step: update the orb + timeline immediately."""
            events.append(event)
            kind = event.get("type")
            elapsed = f"+{time.time() - started:.1f}s"
            if kind == "run_started":
                orb_ph.html(agent_orb("thinking", f"Agent started thinking · {elapsed}"))
            elif kind == "tool_call":
                timeline.append({"name": event.get("name", "unknown"), "state": "running", "t0": time.time()})
                orb_ph.html(agent_orb("tool", f"Running {event.get('name', 'tool')} · {elapsed}"))
                tl_ph.html(tool_timeline(timeline))
            elif kind == "tool_result":
                for item in reversed(timeline):
                    if item["state"] == "running":
                        item["state"] = "error" if event.get("is_error") else "done"
                        item["ms"] = int((time.time() - item["t0"]) * 1000)
                        break
                orb_ph.html(agent_orb("thinking", f"Reviewing the result · {elapsed}"))
                tl_ph.html(tool_timeline(timeline))
            elif kind == "text" and event.get("text"):
                text_ph.html(f'<div class="pp-step"><span class="n">…</span><span>💬 {esc(event["text"][:200])}</span></div>')

        try:
            result = run_goal(
                job, source="ui", on_event=live,
                app_db=config.APP_DB, factory_db=config.FACTORY_DB,
            )
            ok = result.get("status") == "done"
            for item in timeline:
                if item["state"] == "running":
                    item["state"] = "done"
            orb_ph.html(agent_orb("done" if ok else "error", f"{len(timeline)} tool calls · {time.time() - started:.1f}s"))
            tl_ph.html(tool_timeline(timeline))
            status_box.update(
                label="Agent execution completed" if ok else f"Agent execution: {result.get('status', 'unknown')}",
                state="complete" if ok else "error",
                expanded=False,
            )
        except Exception as exc:
            result = {"status": "failed", "final_text": str(exc)}
            orb_ph.html(agent_orb("error", str(exc)[:120]))
            status_box.update(label="Agent execution failed", state="error", expanded=True)

    report = None
    try:
        report = build_pdf_report(
            goal=job,
            final_text=result.get("final_text", "No final response returned."),
            status=result.get("status", "unknown"),
            seconds=result.get("seconds", 0),
            tool_calls=result.get("tool_calls", 0),
            cost_usd=result.get("cost_usd"),
            action_ids=result.get("action_ids", []),
            run_id=result.get("run_id"),
            requested_by=user["username"],
        )
    except Exception as exc:
        report = f"error:{exc}"

    # Tool inputs/outputs are not in the live events; read them back from the stored run.
    steps = []
    if result.get("run_id") is not None:
        try:
            with database_connection() as conn:
                steps = store.get_run(conn, result["run_id"]).get("steps", [])
        except Exception:
            steps = []

    # Keep the outcome across reruns (e.g. clicking Download must not wipe the result).
    st.session_state["ask_last"] = {"goal": job, "result": result, "events": events, "steps": steps, "pdf": report,
                                    "timeline": [{k: v for k, v in i.items() if k != "t0"} for i in timeline]}
    st.session_state["ask_job"] = None
    st.rerun()

last = st.session_state.get("ask_last")
if not last and not busy:
    st.html('<div style="height:8px"></div>')
    empty_state("🤖", "No request yet", "Pick an example above or type your own request, then press Run Agent.")
elif last:
    result, events = last["result"], last["events"]
    ok = result.get("status") == "done"

    st.html('<div style="height:6px"></div>')
    stat_grid([
        ("Status", result.get("status", "unknown"), "Agent outcome"),
        ("Tool calls", result.get("tool_calls", 0), "Calls made by the agent"),
        ("Execution time", f"{result.get('seconds', 0):.1f}s", "Wall-clock duration"),
        ("Run ID", result.get("run_id", "—"), "See Agent Trace"),
    ])

    st.html(agent_orb("done" if ok else "error", f"{result.get('tool_calls', 0)} tool calls · {result.get('seconds', 0):.1f}s"))
    if last.get("timeline"):
        st.html(tool_timeline(last["timeline"]))

    steps = last.get("steps", [])
    if steps:
        st.html(f'<div class="pp-card-title">🔧 &nbsp;What the agent did ({len(steps)} steps)</div>')
        for i, step in enumerate(steps, 1):
            bad = step.get("kind") == "error"
            with st.expander(f"{i}. {step.get('kind', '')} · {step.get('name', '')} · {step.get('ms', 0)} ms", expanded=False):
                st.html(chip(step.get("kind", "step"), "bad" if bad else "info"))
                st.caption("Input")
                st.json(step.get("input") or {})
                st.caption("Output")
                st.json(step.get("output") or {})
    elif events:
        st.caption(f"{sum(e.get('type') == 'tool_call' for e in events)} tool calls were made. Open Agent Trace for details.")

    st.html(f'<div class="pp-card-title">Final result &nbsp;{chip(result.get("status", "unknown"))}</div>')
    final_text = result.get("final_text", "No final response returned.")
    (st.success if ok else st.error)(final_text)
    if not ok:
        st.caption("The request did not complete. Check the Agent Trace page for the failing step, then try again.")

    if result.get("cost_usd") is not None:
        st.caption(f"Estimated API-equivalent cost: ${result.get('cost_usd', 0):.5f}")

    if result.get("action_ids"):
        st.html(approval_stepper(1))
        st.info("Proposed actions: " + ", ".join(f"#{a}" for a in result["action_ids"]) + ". Review them on the Approvals page.")
        st.page_link("pages/3_Approvals.py", label="Open Approvals", icon="✅")

    pdf = last.get("pdf")
    if isinstance(pdf, (bytes, bytearray)):
        st.download_button(
            "Download PDF report", data=pdf,
            file_name=f"pharmapilot_report_{result.get('run_id') or 'latest'}.pdf",
            mime="application/pdf",
        )
    elif pdf:
        st.warning(f"Could not generate PDF report: {str(pdf)[6:]}")

user_badge(user, "Requested by")
