"""Agent trace: every model turn and tool call of a run, in order."""

import streamlit as st

from common import db, status_badge, store, tool_label

st.title("🔎 Agent trace")
st.caption("Everything the agent did, step by step. This is what makes it auditable.")

with db() as c:
    runs = store.list_runs(c, limit=200)

if not runs:
    st.info("No runs yet. Ask the agent something first.")
    st.stop()

st.dataframe(
    [{"run": r["id"], "status": status_badge(r["status"]), "source": r["source"],
      "goal": r["goal"][:90], "cost $ (API-equivalent)": r["cost_usd"], "started": r["created_at"]}
     for r in runs],
    hide_index=True, use_container_width=True)

last = st.session_state.get("last_result", {}).get("run_id")
ids = [r["id"] for r in runs]
run_id = st.selectbox("Open run", ids, index=ids.index(last) if last in ids else 0,
                      format_func=lambda i: f"#{i}")

with db() as c:
    run = store.get_run(c, run_id)

st.markdown(f"**Goal:** {run['goal']}")
st.markdown(f"**Status:** {status_badge(run['status'])}  ·  **brain:** {(run.get('usage') or {}).get('brain', 'api/offline')}")
for i, step in enumerate(run["steps"], 1):
    icon = {"tool": "🔧", "model": "🧠", "error": "🔴"}.get(step["kind"], "•")
    with st.expander(f"{icon} {i}. {tool_label(step['name'])} · {step['ms']} ms"):
        st.markdown("**Input**")
        st.json(step["input"] if step["input"] is not None else {})
        st.markdown("**Output**")
        st.json(step["output"] if step["output"] is not None else {})
if run["actions"]:
    st.markdown("**Proposals from this run:** " + ", ".join(
        f"#{a['id']} {status_badge(a['status'])}" for a in run["actions"]))
st.markdown("**Final report**")
st.markdown(run["final_text"] or "_none_")
