import streamlit as st

from common import setup_page, render_sidebar
from pharmapilot_agent import config
from pharmapilot_agent.loop import run_goal
from pharmapilot_agent.pdf_report import build_pdf_report


setup_page("Ask the Agent", "🤖")
user = render_sidebar()

st.title("🤖 Ask PharmaPilot Agent")
st.write(
    "Describe a pharmaceutical manufacturing task "
    "and PharmaPilot will analyze it."
)

EXAMPLES = {
    "M1 — Batch & Inventory": (
        "هل نقدر نصنع 200000 حبة Paracetamol 500 mg "
        "بتاريخ 2026-12-01؟"
    ),
    "M2 — Stability Monitor": (
        "Analyze stability study 104 and identify "
        "any OOT or OOS results."
    ),
    "M3 — API Intelligence": (
        "Give me the verified dossier for montelukast sodium "
        "and any regulatory concerns."
    ),
}

selected_example = st.selectbox(
    "Choose an example (optional)",
    ["Custom request"] + list(EXAMPLES.keys()),
)

default_goal = (
    EXAMPLES[selected_example]
    if selected_example in EXAMPLES
    else ""
)

goal = st.text_area(
    "What would you like PharmaPilot to do?",
    value=default_goal,
    height=150,
    placeholder="Enter your request here...",
)

st.caption("Review your request before submitting.")

if st.button("Run Agent", type="primary", disabled=not goal.strip()):
    events = []

    def show_event(event):
        events.append(event)

    with st.status("PharmaPilot is working...", expanded=True) as status_box:
        try:
            result = run_goal(
                goal.strip(),
                source="ui",
                on_event=show_event,
                app_db=config.APP_DB,
                factory_db=config.FACTORY_DB,
            )

            status_value = result.get("status", "unknown")

            if status_value == "done":
                status_box.update(
                    label="Agent execution completed",
                    state="complete",
                    expanded=True,
                )
            elif status_value in ("stopped",):
                status_box.update(
                    label="Agent execution stopped",
                    state="error",
                    expanded=True,
                )
            else:
                status_box.update(
                    label=f"Agent execution: {status_value}",
                    state="error",
                    expanded=True,
                )

        except Exception as exc:
            result = {
                "status": "failed",
                "final_text": str(exc),
            }
            status_box.update(
                label="Agent execution failed",
                state="error",
                expanded=True,
            )

        for event in events:
            event_type = event.get("type", "")

            if event_type == "run_started":
                st.write("Execution started.")

            elif event_type == "tool_call":
                tool_name = event.get("name", "Unknown tool")
                st.write(f"Tool called: `{tool_name}`")

            elif event_type == "text":
                text = event.get("text", "")
                if text:
                    st.write(text)

            elif event_type == "run_finished":
                st.write("Execution finished.")

    st.subheader("Execution Result")

    final_text = result.get("final_text", "No final response returned.")

    if result.get("status") == "done":
        st.success(final_text)
    else:
        st.error(final_text)

    col1, col2, col3 = st.columns(3)

    col1.metric("Status", result.get("status", "unknown"))
    col2.metric("Tool calls", result.get("tool_calls", 0))
    col3.metric(
        "Execution time",
        f"{result.get('seconds', 0):.1f} sec",
    )

    if result.get("cost_usd") is not None:
        st.caption(
            f"Estimated API-equivalent cost: "
            f"${result.get('cost_usd', 0):.5f}"
        )

    action_ids = result.get("action_ids", [])

    if action_ids:
        st.subheader("Proposed Actions")
        for action_id in action_ids:
            st.write(f"Action ID: `{action_id}`")

        st.info(
            "Review and approve proposed actions from the Approvals page."
        )

    run_id = result.get("run_id")
    if run_id is not None:
        st.caption(f"Run ID: {run_id}")

    try:
        pdf_bytes = build_pdf_report(
            goal=goal.strip(),
            final_text=final_text,
            status=result.get("status", "unknown"),
            seconds=result.get("seconds", 0),
            tool_calls=result.get("tool_calls", 0),
            cost_usd=result.get("cost_usd"),
            action_ids=action_ids,
            run_id=run_id,
            requested_by=user["username"],
        )

        st.download_button(
            label="Download PDF Report",
            data=pdf_bytes,
            file_name=f"pharmapilot_report_{run_id or 'latest'}.pdf",
            mime="application/pdf",
        )
    except Exception as exc:
        st.warning(f"Could not generate PDF report: {exc}")

st.divider()
st.caption(f"Requested by: {user['username']} ({user['role']})")
