import json

import streamlit as st

from common import (
    setup_page, render_sidebar, database_connection, page_header, stat_grid,
    chip, esc, empty_state, format_timestamp,
    approval_stepper, lock_card, success_card, role_avatar, user_badge,
)
from pharmapilot_agent import store

setup_page("Approvals", "✅")
user = render_sidebar()

page_header(
    "Human oversight",
    "Action <em>Approvals</em>",
    "Review actions proposed by the agent. Every decision is checked by the backend against your role "
    "and written to the audit log.",
)


def val(action, *keys, default="—"):
    for key in keys:
        if action.get(key) is not None:
            return action[key]
    return default


def decide(conn, action_id, decision, note):
    """Backend decision (role-checked in store.decide_action); approve also executes."""
    flash = None
    try:
        store.decide_action(conn, action_id, decision, user["username"], user["role"], note=note or None)
        if decision == "approve":
            done = store.execute_action(conn, action_id)
            state = done.get("status")
            result = done.get("execution_result") or {}
            if state == "executed":
                flash = ("success", f"Action #{action_id} approved and executed once by the backend.", result)
            elif state == "failed":
                flash = ("error", f"Action #{action_id} was approved, but execution failed.", result)
            else:
                flash = ("warning", f"Action #{action_id} was already handled; nothing was executed twice.", result)
        else:
            flash = ("success", f"Action #{action_id} rejected and recorded in the audit log.", {})
    except PermissionError as exc:
        flash = ("blocked", f"{exc}. Signed in as {user['name']} ({user['role']}).", {})
    except Exception as exc:
        flash = ("error", f"Could not {decision} action #{action_id}: {exc}", {})
    st.session_state["flash"] = flash
    st.session_state.pop(f"confirm_{action_id}", None)
    st.rerun()


def show_flash(flash):
    kind, message, result = flash
    if kind == "blocked":
        # Wrong role: the card shakes and a glowing red lock appears.
        st.html(lock_card("Blocked by the backend role check", message))
        return
    result = result if isinstance(result, dict) else {}
    emailed = result.get("email") == "queued" or result.get("task") == "queued"
    if kind == "success" and "executed" in message:
        st.html(approval_stepper(4))
        st.html(success_card("Executed successfully", result.get("po_number"), message))
    elif kind == "error" and "execution failed" in message:
        st.html(approval_stepper(2, failed_at=2))
        st.error(message)
    elif kind == "success":  # rejected
        st.html(approval_stepper(1, failed_at=1))
        st.success(message)
    else:
        getattr(st, kind)(message)
    bits = []
    if result.get("po_number") and not (kind == "success" and "executed" in message):
        bits.append(f'Purchase order {chip(result["po_number"], "ok")} issued')
    if emailed:
        bits.append(f'{chip("Email queued", "info")} in the Outbox')
    if result.get("error"):
        bits.append(f'{chip("Error", "bad")} {esc(result["error"])}')
    if bits:
        st.html('<div class="pp-glass pp-card">' + " &nbsp;·&nbsp; ".join(bits) + "</div>")
    if result.get("email") or result.get("task"):
        st.page_link("pages/5_Outbox.py", label="Open Outbox", icon="📧")


flash = st.session_state.pop("flash", None)
if flash:
    show_flash(flash)

try:
    with database_connection() as conn:
        pending = store.list_actions(conn, status="pending") or []
        history = [a for s in ("approved", "rejected", "executed", "failed") for a in (store.list_actions(conn, status=s) or [])]
        history.sort(key=lambda a: val(a, "id", default=0), reverse=True)

        mine = [a for a in pending if user["role"] in (val(a, "required_role"), "admin")]
        stat_grid([
            ("Pending", len(pending), "Waiting for a decision"),
            ("For your role", len(mine), "You can decide these"),
            ("Executed", sum(a["status"] == "executed" for a in history), "Completed by the backend"),
            ("Rejected / failed", sum(a["status"] in ("rejected", "failed") for a in history), "Closed without execution"),
        ])

        st.html('<div class="pp-card-title">⏳ &nbsp;Pending actions</div>')
        if not pending:
            empty_state("✅", "Nothing to review", "New proposals from the agent will appear here.")

        for action in pending:
            aid = val(action, "id", "action_id")
            role_needed = val(action, "required_role")
            allowed = user["role"] in (role_needed, "admin")

            with st.expander(f"Action #{aid} · {val(action, 'action_type')} · {val(action, 'title', default='')}", expanded=True):
                st.html(approval_stepper(1))
                st.html(
                    f'{chip("pending")} &nbsp;{role_avatar(role_needed, 28, label=True)} '
                    f'&nbsp;<span style="color:#8FB9D0;font-size:12px;">{esc(format_timestamp(val(action, "created_at")))}</span>'
                )
                st.markdown(f"**Rationale:** {val(action, 'rationale')}")

                evidence = val(action, "evidence", default=[])
                if evidence:
                    st.markdown("**Evidence**")
                    for item in (evidence if isinstance(evidence, list) else [evidence]):
                        st.markdown(f"- {item}")
                payload = val(action, "payload", default={})
                if payload:
                    with st.expander("Payload", expanded=False):
                        st.json(payload)

                st.divider()
                if not allowed:
                    st.warning(
                        f"This action needs the **{role_needed}** role and you are signed in as **{user['role']}**. "
                        "You can still try: the backend enforces the role and will refuse."
                    )

                note = st.text_area("Decision note (optional)", key=f"note_{aid}", placeholder="Explain your decision…")
                pending_choice = st.session_state.get(f"confirm_{aid}")

                if pending_choice is None:
                    a_col, r_col = st.columns(2)
                    if a_col.button("Approve and execute", key=f"approve_{aid}", type="primary", use_container_width=True):
                        st.session_state[f"confirm_{aid}"] = "approve"
                        st.rerun()
                    if r_col.button("Reject", key=f"reject_{aid}", use_container_width=True):
                        st.session_state[f"confirm_{aid}"] = "reject"
                        st.rerun()
                else:
                    verb = "approve and execute" if pending_choice == "approve" else "reject"
                    st.warning(f"Please confirm: {verb} action #{aid}? This is recorded in the audit log and cannot be undone.")
                    c_col, x_col = st.columns(2)
                    if c_col.button(f"Confirm {pending_choice}", key=f"confirm_btn_{aid}", type="primary", use_container_width=True):
                        decide(conn, aid, pending_choice, note.strip())
                    if x_col.button("Cancel", key=f"cancel_{aid}", use_container_width=True):
                        st.session_state.pop(f"confirm_{aid}", None)
                        st.rerun()

        st.divider()
        st.html('<div class="pp-card-title">🕘 &nbsp;Decision history</div>')
        if not history:
            empty_state("🗂️", "No decisions yet", "Approved, rejected and executed actions are listed here.")
        else:
            st.dataframe(
                [{
                    "ID": val(a, "id"), "Type": val(a, "action_type"), "Title": val(a, "title"),
                    "Status": val(a, "status"), "Decided by": val(a, "decided_by"),
                    "Role": val(a, "decided_role"), "Decided at": format_timestamp(val(a, "decided_at", default=None)),
                    "Note": val(a, "note", default=""),
                    "Result": json.dumps(val(a, "execution_result", default={}), ensure_ascii=False) if a.get("execution_result") else "",
                } for a in history],
                use_container_width=True, hide_index=True,
            )

        st.divider()
        st.html('<div class="pp-card-title">🧾 &nbsp;Purchase orders issued</div>')
        orders = [dict(r) for r in conn.execute(
            "SELECT po_number, material_name, quantity, unit, supplier_name, status, action_id, created_at "
            "FROM purchase_orders ORDER BY id DESC LIMIT 50"
        ).fetchall()]
        if not orders:
            empty_state("🧾", "No purchase orders yet", "Approving a purchase_order action writes it here.")
        else:
            st.dataframe(
                [{"PO": o["po_number"], "Material": o["material_name"], "Quantity": f"{o['quantity']:g} {o['unit']}",
                  "Supplier": o["supplier_name"] or "—", "Status": o["status"], "Action": o["action_id"],
                  "Created": format_timestamp(o["created_at"])} for o in orders],
                use_container_width=True, hide_index=True,
            )

except Exception as exc:
    st.error(f"Database connection failed: {exc}")

user_badge(user, "Decisions recorded for")
st.caption("All decisions and executions are recorded by the backend in the application audit log.")
