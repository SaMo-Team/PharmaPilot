"""Approvals: the human decision point. Role checks are enforced by store.decide_action."""

import streamlit as st

from common import current_user, db, flash, show_flash, status_badge, store

ROLE_NAMES = {"procurement": "Procurement", "qa_manager": "QA manager",
              "qc_supervisor": "QC supervisor", "rnd_lead": "R&D lead"}

user, role = current_user()
st.title("✅ Approvals")
st.caption(f"Signed in as **{user}** ({role}). Change the user in the sidebar.")

show_flash()


def same_action(c, action_id: int, created_at: str) -> bool:
    """The button must act on the proposal that was on screen (ids restart after a demo reset)."""
    try:
        return store.get_action(c, action_id)["created_at"] == created_at
    except ValueError:
        return False


def decide(action_id: int, created_at: str, decision: str) -> None:
    """Record the decision; on approval, execute once. Wrong roles are refused by the store."""
    user, role = current_user()  # read now: the sidebar may have changed since the page was drawn
    note = st.session_state.get(f"note_{action_id}", "").strip()
    with db() as c:
        if not same_action(c, action_id, created_at):
            flash("error", "This proposal changed since the page was shown. Nothing was done; look again.")
            return
        try:
            store.decide_action(c, action_id, decision, user=user, role=role, note=note or None)
        except PermissionError as exc:
            flash("error", f"Refused: {exc}")
            return
        except ValueError as exc:
            flash("error", f"Not possible: {exc}")
            return
        if decision == "reject":
            flash("ok", f"#{action_id} rejected. Nothing was done.")
            return
        _execute(c, action_id)


def execute(action_id: int, created_at: str) -> None:
    """Run an approved proposal that did not run yet (e.g. the database was busy)."""
    with db() as c:
        if same_action(c, action_id, created_at):
            _execute(c, action_id)
        else:
            flash("error", "This proposal changed since the page was shown. Nothing was done; look again.")


def _execute(c, action_id: int) -> None:
    try:
        done = store.execute_action(c, action_id)  # atomic claim: runs once, however often it is pressed
    except Exception as exc:  # noqa: BLE001 - show it; the proposal stays approved and can be retried
        flash("error", f"#{action_id} is approved but could not run yet ({exc}). Press Execute to retry.")
        return
    if done.get("already_handled"):
        flash("warning", f"#{action_id} was already handled ({done['status']}). Nothing new was done.")
    else:
        flash("ok" if done["status"] == "executed" else "error",
              f"#{action_id} approved and {done['status']}: {readable(done.get('execution_result'))}")


def readable(result) -> str:
    """{'po_number': 'PO-1', 'email': 'queued'} -> 'po number: PO-1 · email: queued'."""
    if isinstance(result, dict):
        return " · ".join(f"{k.replace('_', ' ')}: {v}" for k, v in result.items())
    return str(result)


def show_action(a: dict, can_decide: bool) -> None:
    with st.container(border=True):
        top, badge = st.columns([5, 2])
        top.markdown(f"**#{a['id']} · {a['title']}**")
        badge.markdown(f"{status_badge(a['status'])}  \nneeds **{ROLE_NAMES.get(a['required_role'], a['required_role'])}**")
        st.markdown(f"**Why:** {a['rationale']}")
        if a["evidence"]:
            st.markdown("**Evidence:**\n" + "\n".join(f"- {e}" for e in a["evidence"]))
        with st.expander("Details"):
            st.json(a["payload"])
        if a["status"] != "pending":
            st.caption(f"Decided by {a['decided_by']} ({a['decided_role']}) · {a['decided_at']}"
                       + (f" · note: {a['note']}" if a.get("note") else ""))
            if a.get("execution_result"):
                st.caption(f"Result: {readable(a['execution_result'])}")
            if a["status"] == "approved":
                st.button("Execute", key=f"run_{a['id']}", on_click=execute, args=(a["id"], a["created_at"]),
                          help="Approved but not run yet. Runs once.")
            return
        st.text_input("Note (optional)", key=f"note_{a['id']}")
        ok, no, _ = st.columns([1, 1, 4])
        ok.button("Approve", key=f"ok_{a['id']}", type="primary", on_click=decide,
                  args=(a["id"], a["created_at"], "approve"), help=None if can_decide else "Your role cannot approve this.")
        no.button("Reject", key=f"no_{a['id']}", on_click=decide, args=(a["id"], a["created_at"], "reject"))


with db() as c:
    pending = store.list_actions(c, status="pending")
    decided = [a for a in store.list_actions(c) if a["status"] != "pending"]

mine = [a for a in pending if a["required_role"] == role]
others = [a for a in pending if a["required_role"] != role]

st.subheader(f"For your role ({len(mine)})")
if not mine:
    st.caption("Nothing waiting for your role.")
for a in mine:
    show_action(a, True)

st.subheader(f"Waiting for other roles ({len(others)})")
st.caption("You can try to approve these: the system will refuse, because your role is not allowed.")
for a in others:
    show_action(a, False)

st.subheader(f"Decided ({len(decided)})")
for a in reversed(decided):
    show_action(a, False)
