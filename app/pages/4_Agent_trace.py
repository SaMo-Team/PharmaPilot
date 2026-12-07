
import streamlit as st

from common import (
    setup_page,
    render_sidebar,
    database_connection,
)

from pharmapilot_agent import store


setup_page("Agent Trace", "🔍")
user = render_sidebar()

st.title("🔍 Agent Execution Trace")
st.write(
    "Inspect previous agent runs, tool calls, outputs, "
    "and execution details."
)

try:
    with database_connection() as conn:
        runs = store.list_runs(conn, limit=50) or []

        if not runs:
            st.info("No agent runs have been recorded yet.")

        else:
            st.subheader("Recent Runs")

            for run in runs:
                run_id = run.get("id", run.get("run_id"))
                status = run.get("status", "unknown")

                with st.expander(
                    f"Run #{run_id} — {status}",
                    expanded=False,
                ):
                    st.write(f"**Run ID:** {run_id}")
                    st.write(f"**Status:** {status}")

                    if run.get("final_text"):
                        st.markdown("### Final Response")
                        st.write(run["final_text"])

                    details = store.get_run(conn, run_id)

                    if not details:
                        st.warning("Run details are unavailable.")
                        continue

                    st.markdown("### Execution Steps")

                    steps = details.get("steps", [])

                    if not steps:
                        st.info("No execution steps recorded.")

                    for index, step in enumerate(steps, start=1):
                        st.markdown(f"**Step {index}**")
                        st.json(step)

                    actions = details.get("actions", [])

                    st.markdown("### Proposed Actions")

                    if actions:
                        for action in actions:
                            st.json(action)
                    else:
                        st.info("No actions associated with this run.")

                    with st.expander("Complete Run Details"):
                        st.json(details)

except Exception as exc:
    st.error(f"Could not load agent traces: {exc}")

st.caption(
    f"Trace viewer accessed by {user['username']}. "
    "Execution history is read-only."
)
