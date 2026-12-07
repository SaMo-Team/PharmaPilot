
import streamlit as st

from common import setup_page, render_sidebar, database_connection
from pharmapilot_agent import store


setup_page("Approvals", "✅")
user = render_sidebar()

st.title("✅ Action Approvals")
st.write(
    "Review proposed actions and approve or reject them "
    "according to your assigned role."
)


def action_value(action, *keys, default="—"):
    """Return the first available action field."""
    for key in keys:
        value = action.get(key)
        if value is not None:
            return value
    return default


def render_action_details(action):
    st.write(f"**Title:** {action_value(action, 'title')}")
    st.write(f"**Type:** {action_value(action, 'action_type')}")
    st.write(f"**Status:** {action_value(action, 'status')}")
    st.write(f"**Required role:** {action_value(action, 'required_role')}")
    st.write(f"**Rationale:** {action_value(action, 'rationale')}")

    evidence = action_value(action, "evidence", default=[])
    if evidence:
        st.write("**Evidence:**")
        if isinstance(evidence, list):
            for item in evidence:
                st.write(f"- {item}")
        else:
            st.write(evidence)

    payload = action_value(action, "payload", default={})
    if payload:
        st.write("**Payload:**")
        if isinstance(payload, dict):
            st.json(payload)
        else:
            st.write(payload)


try:
    with database_connection() as conn:
        st.subheader("Pending Actions")

        actions = store.list_actions(conn, status="pending") or []

        if not actions:
            st.success("There are no pending actions to review.")

        for action in actions:
            action_id = action_value(action, "id", "action_id")
            required_role = action_value(action, "required_role")

            with st.expander(
                f"Action #{action_id} — "
                f"{action_value(action, 'action_type')}",
                expanded=True,
            ):
                render_action_details(action)

                st.divider()

                st.write(f"**Your user:** {user['username']}")
                st.write(f"**Your role:** {user['role']}")

                if user["role"] not in (required_role, "admin"):
                    st.warning(
                        f"This action requires the {required_role} role. "
                        "You cannot approve or reject it."
                    )
                    continue

                note = st.text_area(
                    "Decision note",
                    key=f"note_{action_id}",
                    placeholder="Optional explanation...",
                )

                approve_col, reject_col = st.columns(2)

                with approve_col:
                    if st.button(
                        "Approve and Execute",
                        key=f"approve_{action_id}",
                        type="primary",
                    ):
                        try:
                            store.decide_action(
                                conn,
                                action_id,
                                "approve",
                                user["username"],
                                user["role"],
                                note=note.strip() or None,
                            )

                            execution = store.execute_action(conn, action_id)

                            if execution.get("status") == "executed":
                                st.success(
                                    "Action approved and executed successfully."
                                )
                                result = execution.get("execution_result")
                                if result:
                                    st.json(result)
                            elif execution.get("status") == "failed":
                                st.error(
                                    "Action was approved, but execution failed."
                                )
                                st.json(execution.get("execution_result", {}))
                            else:
                                st.warning(
                                    "The action was approved but was already "
                                    "handled or could not be executed."
                                )

                            st.rerun()

                        except PermissionError as exc:
                            st.error(f"Permission denied: {exc}")
                        except Exception as exc:
                            st.error(f"Could not approve/execute action: {exc}")

                with reject_col:
                    if st.button(
                        "Reject",
                        key=f"reject_{action_id}",
                    ):
                        try:
                            rejected = store.decide_action(
                                conn,
                                action_id,
                                "reject",
                                user["username"],
                                user["role"],
                                note=note.strip() or None,
                            )

                            st.success(
                                f"Action #{action_id} rejected."
                            )
                            st.rerun()

                        except PermissionError as exc:
                            st.error(f"Permission denied: {exc}")
                        except Exception as exc:
                            st.error(f"Could not reject action: {exc}")

        st.divider()
        st.subheader("Recent Decisions and Executions")

        for status in ("approved", "rejected", "executed", "failed"):
            with st.expander(f"{status.title()} actions"):
                try:
                    history = store.list_actions(conn, status=status) or []
                    if history:
                        for item in history:
                            st.write(
                                f"**Action #{action_value(item, 'id', 'action_id')}** — "
                                f"{action_value(item, 'action_type')} — "
                                f"{action_value(item, 'status')}"
                            )
                    else:
                        st.caption(f"No {status} actions.")
                except Exception as exc:
                    st.error(f"Could not load {status} actions: {exc}")

except Exception as exc:
    st.error(f"Database connection failed: {exc}")


st.caption(
    "All decisions and executions are recorded by the backend "
    "in the application audit log."
)
