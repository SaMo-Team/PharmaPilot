
import sys
from pathlib import Path
from contextlib import contextmanager

import streamlit as st

# Add the project root to Python's import path.
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from pharmapilot_agent import config, store


DEMO_USERS = {
    "Sara": {
        "username": "sara",
        "role": "qa_manager",
    },
    "Omar": {
        "username": "omar",
        "role": "qc_supervisor",
    },
    "Lina": {
        "username": "lina",
        "role": "procurement",
    },
    "Yousef": {
        "username": "yousef",
        "role": "rnd_lead",
    },
    "Planner": {
        "username": "planner",
        "role": "planner",
    },
}


ROLE_LABELS = {
    "qa_manager": "QA Manager",
    "qc_supervisor": "QC Supervisor",
    "procurement": "Procurement",
    "rnd_lead": "R&D Lead",
    "planner": "Planner",
    "admin": "Administrator",
}


def setup_page(title: str, icon: str = "??"):
    st.set_page_config(
        page_title=f"{title} | PharmaPilot",
        page_icon=icon,
        layout="wide",
        initial_sidebar_state="expanded",
    )

    st.markdown(
        """
        <style>
        :root {
            --pp-navy: #10243A;
            --pp-teal: #13B8A6;
            --pp-bg: #F3F7FA;
        }

        .stApp {
            background: var(--pp-bg);
        }

        [data-testid="stSidebar"] {
            background: var(--pp-navy);
        }

        [data-testid="stSidebar"] * {
            color: #EAF2F8;
        }

        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
            color: #C3D2DF;
        }

        h1, h2, h3 {
            color: var(--pp-navy);
            font-weight: 750;
        }

        [data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #E1EAF0;
            border-radius: 14px;
            padding: 18px 20px;
            box-shadow: 0 3px 12px rgba(16, 36, 58, 0.05);
        }

        [data-testid="stMetricLabel"] {
            color: #63778A;
        }

        [data-testid="stMetricValue"] {
            color: var(--pp-navy);
            font-weight: 800;
        }

        .stButton > button[kind="primary"] {
            background: var(--pp-teal);
            color: white;
            border: 0;
            border-radius: 10px;
            font-weight: 700;
        }

        .stButton > button[kind="primary"]:hover {
            background: #0E9F91;
            color: white;
        }

        .stButton > button {
            border-radius: 10px;
        }

        [data-testid="stExpander"] {
            background: white;
            border: 1px solid #E1EAF0;
            border-radius: 12px;
        }

        hr {
            border-color: #DFE8EE;
        }

        [data-testid="stAlert"] {
            border-radius: 12px;
        }

        #MainMenu, footer {
            visibility: hidden;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def init_session():
    if "current_user" not in st.session_state:
        st.session_state.current_user = None


def login_panel():
    """Demo identity selector. This is not production authentication."""
    init_session()

    if st.session_state.current_user:
        return

    st.title("💊 PharmaPilot")
    st.subheader("Demo Login")

    st.info(
        "Choose a demo user to explore the approval workflow. "
        "This is a simulated login, not production authentication."
    )

    selected_name = st.selectbox(
        "Select your demo user",
        list(DEMO_USERS.keys()),
    )

    if st.button("Continue", type="primary"):
        user = DEMO_USERS[selected_name]
        st.session_state.current_user = {
            "name": selected_name,
            **user,
        }
        st.rerun()


def current_user():
    init_session()
    return st.session_state.current_user


def require_login():
    user = current_user()

    if user is None:
        login_panel()
        st.stop()

    return user


def logout_button():
    if st.sidebar.button("Log out"):
        st.session_state.current_user = None
        st.rerun()


def render_sidebar():
    user = require_login()

    st.sidebar.title("💊 PharmaPilot")
    st.sidebar.caption("Pharmaceutical Operations Agent")
    st.sidebar.divider()

    st.sidebar.write(f"**User:** {user['name']}")
    st.sidebar.write(
        f"**Role:** {ROLE_LABELS.get(user['role'], user['role'])}"
    )

    logout_button()

    return user


@contextmanager
def database_connection():
    """Open and close the application database connection."""
    conn = store.connect(config.APP_DB)
    try:
        yield conn
    finally:
        conn.close()


def format_timestamp(value):
    if not value:
        return "—"
    return str(value)


def show_message(status: str, message: str):
    if status in ("success", "executed"):
        st.success(message)
    elif status in ("failed", "error"):
        st.error(message)
    elif status in ("warning", "pending"):
        st.warning(message)
    else:
        st.info(message)
