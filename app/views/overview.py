"""Overview: what the agent is, and the state of the factory desk right now."""

import streamlit as st

from common import BUSY_TEXT, agent_busy, api_spend_usd, brain, claude_available, config, db, flash, link, show_flash, store, try_lock, unlock

st.title("💊 PharmaPilot")
show_flash()


def reset_demo() -> None:
    """Delete the agent's records (app.db), never while a run is using them."""
    if not try_lock():
        flash("warning", BUSY_TEXT)
        return
    try:
        config.APP_DB.unlink(missing_ok=True)
    except OSError as exc:  # Windows: the file is still open somewhere
        flash("error", f"Could not reset yet ({exc}). Close other PharmaPilot windows and try again.")
    else:
        st.session_state.pop("last_result", None)
        st.session_state.pop("reset_sure", None)
        flash("ok", "Done. The demo starts from zero.")
    finally:
        unlock()

st.markdown("An AI operations agent for a pharmaceutical factory. You give it a **goal**, it decides which "
            "tools to use, and it **proposes** actions. **Nothing happens until a person with the right role "
            "approves.**")

with db() as c:
    pending = len(store.list_actions(c, status="pending"))
    runs = store.list_runs(c, limit=1000)
    files = store.list_files(c)
    queued = c.execute("SELECT count(*) FROM outbox WHERE status='queued'").fetchone()[0]

cols = st.columns(5)
cols[0].metric("Waiting for approval", pending)
cols[1].metric("Agent runs", len(runs))
cols[2].metric("Lab files checked", sum(1 for f in files if f["processed_at"]))
cols[3].metric("Emails in outbox", queued)
cols[4].metric("API spent", f"${api_spend_usd():.2f}",
               help="Real money spent through the Claude API brain since the last reset (Claude Code runs cost nothing extra).")

st.subheader("Try it")
a, b, d = st.columns(3)
with a:
    st.markdown("**1. Ask a goal**  \nProduction readiness, an HPLC run, a formulation question.")
    link("views/ask.py", "Ask the agent", "💬")
with b:
    st.markdown("**2. Check lab files**  \nThe daily 07:00 check: OOS, OOT, failed SST, missing or duplicate data.")
    link("views/lab_files.py", "Lab files", "🧪")
with d:
    st.markdown("**3. Approve as a person**  \nPick a user in the sidebar. A wrong role is refused.")
    link("views/approvals.py", "Approvals", "✅")

st.subheader("How it is kept safe")
st.markdown(
    "- The factory database is opened **read-only**; every number comes from tested calculation tools.\n"
    "- The agent can only **propose**. Approve and execute are separate, role-checked steps, and an action "
    "runs **once** even if the button is pressed twice.\n"
    "- Every model step and tool call is saved, so you can see exactly what it did (Agent trace).\n"
    "- With Claude Code as the brain it has **no shell, no files, no web**: only PharmaPilot's tools.")

if brain() == "claude_code" and not claude_available():
    st.error("Claude Code is not installed or not on PATH. Switch the brain to offline rules in the sidebar.")

with st.expander("Reset the demo"):
    st.caption(f"Deletes the agent's records ({config.APP_DB.name}): runs, proposals, approvals, outbox. "
               "The factory data and lab files are not touched.")
    sure = st.checkbox("Yes, start the demo again from zero", key="reset_sure")
    st.button("Reset", disabled=not sure or agent_busy(), type="primary", on_click=reset_demo,
              help="Not possible while the agent is working." if agent_busy() else None)
