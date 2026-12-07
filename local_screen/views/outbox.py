"""Outbox: e-mails created by approved actions. In this demo they are shown, not sent."""

import streamlit as st

from common import db, status_badge

st.title("📨 Outbox")
st.caption("Approved alerts and tasks become e-mails to internal @pharmapilot.local mailboxes. "
           "In the local demo they are shown here and marked as sent; no e-mail leaves the laptop.")


def mark_sent(row_id: int, created_at: str) -> None:
    """Only the e-mail that was on screen (ids restart after a demo reset), only once."""
    with db() as c:
        c.execute("UPDATE outbox SET status='sent' WHERE id=? AND created_at=? AND status='queued'",
                  (row_id, created_at))
        c.commit()


with db() as c:
    rows = [dict(r) for r in c.execute("SELECT * FROM outbox ORDER BY id DESC")]

if not rows:
    st.info("No e-mails yet. Approve a QA alert, retest or data correction first.")
for r in rows:
    with st.container(border=True):
        head, state = st.columns([5, 2])
        head.markdown(f"**To:** `{r['to_addr']}`  \n**Subject:** {r['subject']}")
        state.markdown(f"{status_badge(r['status'])}  \n<span class='pp-muted'>action #{r['action_id']}</span>",
                       unsafe_allow_html=True)
        with st.expander("Message"):
            st.text(r["body"])
        if r["status"] == "queued":
            st.button("Mark as sent (demo)", key=f"send_{r['id']}", on_click=mark_sent, args=(r["id"], r["created_at"]))
