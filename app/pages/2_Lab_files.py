
from contextlib import closing
from functools import partial
from pathlib import Path

import streamlit as st

from common import setup_page, render_sidebar
from pharmapilot_agent import config, store
from pharmapilot_agent.loop import run_goal
from jobs.run_daily import run_daily


setup_page("Lab Files", "🧪")
user = render_sidebar()

st.title("🧪 Laboratory Files")
st.write(
    "Upload laboratory CSV or Excel files for stability "
    "and HPLC analysis."
)

INBOX_DIR = config.INBOX
INBOX_DIR.mkdir(parents=True, exist_ok=True)


def get_registered_files():
    with closing(store.connect(config.APP_DB)) as conn:
        return store.list_files(conn)


st.subheader("Upload Laboratory Files")

uploaded_files = st.file_uploader(
    "Choose CSV or Excel files",
    type=["csv", "xlsx"],
    accept_multiple_files=True,
)

if uploaded_files:
    for uploaded_file in uploaded_files:
        safe_name = Path(uploaded_file.name).name
        destination = INBOX_DIR / safe_name

        with st.expander(f"📄 {safe_name}"):
            st.write(f"Size: {uploaded_file.size:,} bytes")

            if destination.exists():
                st.warning(
                    "A file with this name already exists. "
                    "Rename the uploaded file before saving."
                )
            elif st.button(
                "Save and register file",
                key=f"save_{safe_name}",
                type="primary",
            ):
                try:
                    destination.write_bytes(uploaded_file.getvalue())

                    with closing(store.connect(config.APP_DB)) as conn:
                        info = store.register_file(conn, destination)

                    if info["is_new"]:
                        st.success(
                            f"File saved and registered. "
                            f"File ID: {info['file_id']}"
                        )
                    else:
                        st.info(
                            "This file content is already registered. "
                            f"Existing File ID: {info['file_id']}"
                        )

                    st.rerun()

                except Exception as error:
                    st.error(f"Could not save/register file: {error}")


st.divider()
st.subheader("Analyze a Lab File")

try:
    registered_files = get_registered_files()
except Exception as error:
    registered_files = []
    st.error(f"Could not load registered files: {error}")

if registered_files:
    file_options = {
        f"{item['name']} (ID: {item['file_id']})": item
        for item in registered_files
    }

    selected_label = st.selectbox(
        "Select a registered file",
        list(file_options.keys()),
    )

    selected_file = file_options[selected_label]

    if selected_file.get("processed_at"):
        st.info(
            "This file has already been processed. "
            f"Run ID: {selected_file.get('run_id')}"
        )

    if st.button("Analyze selected file", type="primary"):
        with st.status("Analyzing laboratory file...", expanded=True) as status_box:
            try:
                result = run_goal(
                    f"Check lab file {selected_file['name']}: "
                    "find problems and propose the needed actions.",
                    source="ui",
                    file_id=selected_file["file_id"],
                    app_db=config.APP_DB,
                    factory_db=config.FACTORY_DB,
                )

                if result.get("status") == "done":
                    status_box.update(
                        label="File analysis completed",
                        state="complete",
                    )
                else:
                    status_box.update(
                        label=f"Analysis {result.get('status', 'failed')}",
                        state="error",
                    )

            except Exception as error:
                result = {
                    "status": "failed",
                    "final_text": str(error),
                }
                status_box.update(
                    label="File analysis failed",
                    state="error",
                )

        st.subheader("Analysis Result")
        if result.get("status") == "done":
            st.success(result.get("final_text", "Analysis completed."))
        else:
            st.error(result.get("final_text", "Analysis failed."))

        if result.get("action_ids"):
            st.write("Proposed action IDs:")
            for action_id in result["action_ids"]:
                st.write(f"- `{action_id}`")
            st.info("Review proposed actions on the Approvals page.")

        if result.get("run_id") is not None:
            st.caption(f"Run ID: {result['run_id']}")

else:
    st.info("No registered laboratory files yet. Upload a file first.")


st.divider()
st.subheader("Daily Inbox Check")

st.write(
    "Scan all CSV and Excel files in the inbox. "
    "Already processed files will be skipped."
)

if st.button("Run daily check", type="primary"):
    with st.spinner("Checking inbox files. This may take some time..."):
        try:
            configured_goal = partial(
                run_goal,
                app_db=config.APP_DB,
                factory_db=config.FACTORY_DB,
            )

            reports = run_daily(
                config.INBOX,
                config.APP_DB,
                config.FACTORY_DB,
                configured_goal,
            )

            st.subheader("Daily Check Report")

            for report in reports:
                file_name = report.get("file", "Unknown file")

                if "error" in report:
                    st.error(f"{file_name}: {report['error']}")
                elif "skipped" in report:
                    st.info(f"{file_name}: {report['skipped']}")
                else:
                    st.success(
                        f"{file_name}: "
                        f"{report.get('status', 'processed')}"
                    )

        except Exception as error:
            st.error(f"Daily check failed: {error}")

st.divider()
st.subheader("Registered Files")

try:
    registered_files = get_registered_files()

    if registered_files:
        for item in registered_files:
            status = (
                "Processed"
                if item.get("processed_at")
                else "Pending"
            )

            st.write(
                f"📄 **{item['name']}** — "
                f"ID: `{item['file_id']}` — "
                f"Status: **{status}**"
            )
    else:
        st.info("No files have been registered yet.")

except Exception as error:
    st.error(f"Could not display registered files: {error}")

st.caption(f"Uploaded and reviewed by: {user['username']}")
