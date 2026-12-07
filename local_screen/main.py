"""PharmaPilot local screen. Run from the project folder:

    streamlit run local_screen/main.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st  # noqa: E402

from common import setup_page  # noqa: E402

st.set_page_config(page_title="PharmaPilot", page_icon="💊", layout="wide")
setup_page()

pages = st.navigation([
    st.Page("views/overview.py", title="Overview", icon="🏠", default=True),
    st.Page("views/ask.py", title="Ask the agent", icon="💬"),
    st.Page("views/lab_files.py", title="Lab files", icon="🧪"),
    st.Page("views/approvals.py", title="Approvals", icon="✅"),
    st.Page("views/outbox.py", title="Outbox", icon="📨"),
    st.Page("views/trace.py", title="Agent trace", icon="🔎"),
])
pages.run()
