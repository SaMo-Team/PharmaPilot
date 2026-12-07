"""Run one agent goal and show what it does, live."""

from __future__ import annotations

import streamlit as st

from common import BUSY_TEXT, brain, link, status_badge, tool_label, try_lock, unlock
from pharmapilot_agent.loop import run_goal


def run_and_show(goal: str, source: str = "ui", file_id: int | None = None) -> dict | None:
    """Run the agent with a live step list, then show its report and proposals.
    Returns None (and starts nothing) if another run is in progress."""
    if not try_lock():
        st.warning(BUSY_TEXT)
        return None
    try:
        return _run_locked(goal, source, file_id)
    finally:
        unlock()


def _run_locked(goal: str, source: str, file_id: int | None) -> dict:
    lines: list[str] = []
    box = st.status("The agent is working… (usually 15–60 s)", expanded=False)
    live = st.empty()  # the step list, redrawn on every tool call so it is visible while the agent works

    def on_event(event: dict) -> None:
        if event.get("type") == "tool_call":
            name = event.get("name", "")
            lines.append(f"{len(lines) + 1}. 🔧 {tool_label(name)} `{name}`")
            live.markdown("\n".join(lines))
            box.update(label=f"The agent is working… {len(lines)} tool call(s)")

    result = run_goal(goal, source=source, file_id=file_id, brain=brain(), on_event=on_event)
    state = {"done": "complete", "stopped": "error", "failed": "error"}.get(result["status"], "complete")
    box.update(label=f"{status_badge(result['status'])} · {result['tool_calls']} tool call(s) · "
                     f"{result['seconds']} s", state=state)
    with box:
        st.markdown("\n".join(lines) or "No tools were called.")
    live.empty()

    st.session_state["last_result"] = result
    show_result(result)
    return result


def show_result(result: dict) -> None:
    """The agent's final report, numbers, and the proposals waiting for a human."""
    if result["status"] != "done":
        st.warning(f"Run ended as **{result['status']}**.")
    st.markdown(result["final_text"] or "_No report._")
    cols = st.columns(4)
    cols[0].metric("Tool calls", result["tool_calls"])
    cols[1].metric("Seconds", result["seconds"])
    cols[2].metric("Proposals", len(result["action_ids"]))
    if result.get("brain") == "claude_code":
        cols[3].metric("API-equivalent cost", f"${result['cost_usd']:.3f}",
                       help="What the same tokens would cost on the API. On your Claude plan nothing is billed per run.")
    else:
        cols[3].metric("Cost", f"${result['cost_usd']:.3f}", help="Real cost of this run on your Claude API key.")
    if result["action_ids"]:
        st.info("Proposals waiting for a human: " + ", ".join(f"#{i}" for i in result["action_ids"])
                + ". Nothing has been done yet.")
        link("views/approvals.py", "Go to approvals", "✅")
    st.caption(f"Run #{result['run_id']} · full trace on the Agent trace page")
