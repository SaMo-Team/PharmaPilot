import time
from contextlib import closing
from functools import partial
from pathlib import Path

import streamlit as st

from common import (
    setup_page, render_sidebar, page_header, stat_grid, chip, empty_state, format_timestamp,
    agent_orb, tool_timeline, approval_stepper, success_card, lock_card, user_badge,
)
from pharmapilot_agent import config, store
from pharmapilot_agent.loop import run_goal
from jobs.run_daily import run_daily

setup_page("Lab Files", "🧪")
user = render_sidebar()

page_header(
    "Laboratory",
    "Lab <em>Files</em>",
    "Upload stability or HPLC exports, register them, and send them to the agent for analysis.",
)

INBOX_DIR = config.INBOX
INBOX_DIR.mkdir(parents=True, exist_ok=True)


def get_registered_files():
    with closing(store.connect(config.APP_DB)) as conn:
        return store.list_files(conn)


try:
    files = get_registered_files()
except Exception as error:
    files = []
    st.error(f"Could not load registered files: {error}")

done = [f for f in files if f.get("processed_at")]
stat_grid([
    ("Registered files", len(files), "In the application database"),
    ("Analyzed", len(done), "Processed by the agent"),
    ("Waiting", len(files) - len(done), "Not analyzed yet"),
    ("Supported types", "CSV · XLSX", "Max size follows Streamlit's upload limit"),
])

# ------------------------------------------------------------------ Upload
st.html('<div class="pp-card-title">⬆️ &nbsp;Upload laboratory files</div>')
uploaded_files = st.file_uploader(
    "Drop CSV or Excel (.xlsx) files here",
    type=["csv", "xlsx"],
    accept_multiple_files=True,
)

for uploaded_file in uploaded_files or []:
    safe_name = Path(uploaded_file.name).name
    destination = INBOX_DIR / safe_name
    with st.expander(f"📄 {safe_name} · {uploaded_file.size:,} bytes", expanded=True):
        if destination.exists():
            st.warning("A file with this name already exists. Rename the uploaded file before saving.")
        elif st.button("Save and register file", key=f"save_{safe_name}", type="primary"):
            try:
                destination.write_bytes(uploaded_file.getvalue())
                with closing(store.connect(config.APP_DB)) as conn:
                    info = store.register_file(conn, destination)
                st.session_state["lab_flash"] = (
                    "success", f"File saved and registered. File ID: {info['file_id']}"
                ) if info["is_new"] else (
                    "info", f"This file content is already registered. Existing File ID: {info['file_id']}"
                )
                st.rerun()
            except Exception as error:
                st.error(f"Could not save/register file: {error}")

flash = st.session_state.pop("lab_flash", None)
if flash:
    getattr(st, flash[0])(flash[1])

# ------------------------------------------------------------------ Table + analyze
st.divider()
st.html('<div class="pp-card-title">🗂️ &nbsp;Registered files</div>')
if not files:
    empty_state("🧪", "No files yet", "Upload a CSV or Excel file above to get started.")
else:
    st.dataframe(
        [{
            "ID": f["file_id"], "File": f["name"],
            "Status": "Processed" if f.get("processed_at") else "Pending",
            "Registered": format_timestamp(f.get("created_at")),
            "Processed": format_timestamp(f.get("processed_at")),
            "Run": str(f.get("run_id") or "—"),
        } for f in files],
        use_container_width=True, hide_index=True,
    )

    st.html('<div class="pp-card-title" style="margin-top:18px;">🔬 &nbsp;Analyze a file</div>')
    options = {f"{f['name']} (ID: {f['file_id']})": f for f in files}
    selected = options[st.selectbox("Select a registered file", list(options.keys()))]

    with st.container(border=True):
        st.html(approval_stepper(4 if selected.get("processed_at") else 2, stages=["Upload", "Register", "Analyze", "Report"]))
        st.html(
            f'<b>{selected["name"]}</b> &nbsp;'
            f'{chip("Processed" if selected.get("processed_at") else "Pending")}'
        )
        st.caption(
            f"Registered {format_timestamp(selected.get('created_at'))}"
            + (f" · analyzed in run #{selected.get('run_id')}" if selected.get("processed_at") else "")
        )

    busy = bool(st.session_state.get("lab_job"))
    if st.button("Analyzing…" if busy else "Analyze selected file", type="primary", disabled=busy,
                 on_click=lambda: st.session_state.update(lab_job=selected)):
        pass

    job = st.session_state.get("lab_job")
    if job:
        timeline = []
        with st.status("Analyzing laboratory file…", expanded=True) as status_box:
            orb_ph, tl_ph = st.empty(), st.empty()
            orb_ph.html(agent_orb("thinking", f"Reading {job['name']}…"))

            def live(event):
                kind = event.get("type")
                if kind == "tool_call":
                    timeline.append({"name": event.get("name", "tool"), "state": "running", "t0": time.time()})
                    orb_ph.html(agent_orb("tool", f"Running {event.get('name', 'tool')}"))
                elif kind == "tool_result":
                    for it in reversed(timeline):
                        if it["state"] == "running":
                            it["state"] = "error" if event.get("is_error") else "done"
                            it["ms"] = int((time.time() - it["t0"]) * 1000)
                            break
                    orb_ph.html(agent_orb("thinking", "Reviewing the result…"))
                tl_ph.html(tool_timeline(timeline))

            try:
                result = run_goal(
                    f"Check lab file {job['name']}: find problems and propose the needed actions.",
                    source="ui", file_id=job["file_id"], on_event=live,
                    app_db=config.APP_DB, factory_db=config.FACTORY_DB,
                )
                ok = result.get("status") == "done"
                for it in timeline:
                    if it["state"] == "running":
                        it["state"] = "done"
                orb_ph.html(agent_orb("done" if ok else "error", f"{len(timeline)} tool calls"))
                tl_ph.html(tool_timeline(timeline))
                status_box.update(
                    label="File analysis completed" if ok else f"Analysis {result.get('status', 'failed')}",
                    state="complete" if ok else "error",
                )
            except Exception as error:
                result = {"status": "failed", "final_text": str(error)}
                orb_ph.html(agent_orb("error", str(error)[:120]))
                status_box.update(label="File analysis failed", state="error")
        st.session_state["lab_last"] = {"file": job["name"], "result": result,
                                        "timeline": [{k: v for k, v in i.items() if k != "t0"} for i in timeline]}
        st.session_state["lab_job"] = None
        st.rerun()

last = st.session_state.get("lab_last")
if last:
    result = last["result"]
    st.html(f'<div class="pp-card-title" style="margin-top:14px;">Analysis result · {last["file"]} &nbsp;{chip(result.get("status", "unknown"))}</div>')
    _ok = result.get("status") == "done"
    st.html(agent_orb("done" if _ok else "error", last["file"]))
    if last.get("timeline"):
        st.html(tool_timeline(last["timeline"]))
    if _ok:
        st.html(success_card("Analysis completed", None, "The agent finished checking this file."))
        st.success(result.get("final_text", "Analysis completed."))
    else:
        st.html(lock_card("Analysis failed", "The agent could not complete this file."))
        st.error(result.get("final_text", "Analysis failed."))
        st.caption("The file could not be analyzed. Check the message above and the Agent Trace page.")
    if result.get("action_ids"):
        st.info("Proposed actions: " + ", ".join(f"#{a}" for a in result["action_ids"]))
        st.page_link("pages/3_Approvals.py", label="Review on Approvals", icon="✅")
    if result.get("run_id") is not None:
        st.caption(f"Run ID: {result['run_id']}")

# ------------------------------------------------------------------ Daily check
st.divider()
st.html('<div class="pp-card-title">🗓️ &nbsp;Daily inbox check</div>')
st.write("Scan all CSV and Excel files in the inbox. Already processed files are skipped.")

if st.button("Run daily check", type="primary"):
    with st.spinner("Checking inbox files. This may take some time…"):
        try:
            reports = run_daily(
                config.INBOX, config.APP_DB, config.FACTORY_DB,
                partial(run_goal, app_db=config.APP_DB, factory_db=config.FACTORY_DB),
            )
            for report in reports:
                name = report.get("file", "Unknown file")
                if "error" in report:
                    st.error(f"{name}: {report['error']}")
                elif "skipped" in report:
                    st.info(f"{name}: {report['skipped']}")
                else:
                    st.success(f"{name}: {report.get('status', 'processed')}")
        except Exception as error:
            st.error(f"Daily check failed: {error}")

user_badge(user)
