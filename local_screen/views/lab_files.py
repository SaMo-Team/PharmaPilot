"""Lab files: the daily check of data/inbox, or one file at a time."""

import hashlib
from functools import partial
from pathlib import Path

import streamlit as st

from agent_view import run_and_show
from common import BUSY_TEXT, brain, config, db, flash, link, show_flash, status_badge, store, try_lock, unlock
from jobs.run_daily import run_daily
from pharmapilot_agent.loop import run_goal

st.title("🧪 Lab files")
st.caption("Files in the lab inbox (`data/inbox`). A file is recognised by its content: the same content "
           "is checked only once, whatever its name.")
show_flash()


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


inbox = config.INBOX
files = sorted(p for p in inbox.iterdir() if p.is_file() and p.suffix.lower() in (".csv", ".xlsx")
               and not p.name.startswith("~$"))

with db() as c:
    checked = {row["sha256"]: row for row in c.execute(
        "SELECT sha256, name, run_id FROM files WHERE processed_at IS NOT NULL")}

for path in files:
    info = checked.get(digest(path))
    left, mid, right = st.columns([4, 3, 2])
    left.markdown(f"**{path.name}**  \n<span class='pp-muted'>{path.stat().st_size:,} bytes</span>",
                  unsafe_allow_html=True)
    if info:
        same = "" if info["name"] == path.name else f" (same content as {info['name']})"
        mid.markdown(f"{status_badge('done')} checked, run #{info['run_id']}{same}")
    else:
        mid.markdown("🟡 not checked yet")
    if right.button("Check now", key=f"check_{path.name}", disabled=bool(info)):
        st.session_state["check_file"] = str(path)

if st.session_state.get("check_file"):
    path = Path(st.session_state.pop("check_file"))
    with db() as c:
        file_id = store.register_file(c, path)["file_id"]
        already = store.is_file_processed(c, file_id)
    if already:
        st.info(f"{path.name} has the same content as a file that was already checked.")
    else:
        st.subheader(f"Agent check: {path.name}")
        result = run_and_show(f"Check lab file {path.name}: find problems and propose the needed actions.",
                              source="ui", file_id=file_id)
        if result and result["status"] == "done":
            with db() as c:
                store.mark_file_processed(c, file_id, result["run_id"])

st.divider()
left, right = st.columns(2)
with left:
    st.markdown("**Daily check (07:00 job)**  \nChecks every file that was not checked yet.")
    if st.button("Run the daily check now", type="primary"):
        if not try_lock():
            st.warning(BUSY_TEXT)
        else:
            try:
                with st.spinner("Checking new lab files… (about 20–60 s per file with Claude Code)"):
                    reports = run_daily(config.INBOX, config.APP_DB, config.FACTORY_DB,
                                        partial(run_goal, brain=brain()))
            finally:
                unlock()
            for r in reports:
                if "skipped" in r:
                    st.write(f"⏭️ {r['file']}: {r['skipped']}")
                elif "error" in r:
                    st.error(f"{r['file']}: {r['error']}")
                else:
                    st.success(f"{r['file']}: {len(r['action_ids'])} proposal(s), {r['tool_calls']} tool call(s)")
            link("views/approvals.py", "Review the proposals", "✅")
with right:
    up = st.file_uploader("Add a lab file", type=["csv", "xlsx"])
    if up is not None and st.button("Save to the inbox"):
        dest = inbox / Path(up.name).name  # keep only the file name: no folders from the upload
        try:
            with open(dest, "xb") as out:  # "x" = create only: never replaces an existing file
                out.write(up.getvalue())
        except FileExistsError:
            st.error(f"A file named {dest.name} is already in the inbox. Rename your file and try again.")
        except OSError as exc:
            st.error(f"Could not save the file: {exc}")
        else:
            flash("ok", f"Saved {dest.name}. Press 'Check now' next to it.")
            st.rerun()
