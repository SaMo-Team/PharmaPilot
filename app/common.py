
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
            --pp-navy: #123D35;
            --pp-teal: #20A68A;
            --pp-bg: #F4F8F5;
            --pp-mint: #E8F4EE;
            --pp-text: #23443B;
        }

        .stApp {
            background:
                radial-gradient(ellipse at 90% 0%, #E2F3EA 0%, transparent 34%),
                var(--pp-bg);
        }

        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #123D35 0%, #0D302A 100%);
            border-right: 1px solid #28594B;
        }

        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h1,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h2,
        [data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 {
            color: #FFFFFF;
        }

        [data-testid="stSidebar"] a {
            color: #D5F2E5;
        }

        [data-testid="stSidebar"] a:hover {
            color: #73DFC0;
        }

        [data-testid="stSidebar"] [aria-current="page"] {
            background: #245B4B;
            border-radius: 9px;
        }

        .stApp [data-testid="stVerticalBlock"] {
            gap: 1rem;
        }

        .stApp h1, .stApp h2, .stApp h3 {
            color: var(--pp-navy);
            letter-spacing: -0.3px;
        }

        .stApp h1 {
            font-weight: 800;
        }

        [data-testid="stTextInput"] input,
        [data-testid="stSelectbox"] > div > div {
            border-radius: 10px;
        }

        [data-testid="stMetric"] {
            background: linear-gradient(145deg, #FFFFFF, #F1F8F3);
            border: 1px solid #DCEBE1;
            border-radius: 16px;
            padding: 18px 20px;
            box-shadow: 0 5px 18px rgba(18, 61, 53, 0.06);
        }

        .stButton > button[kind="primary"] {
            background: linear-gradient(110deg, #167A63, #20A68A);
            color: white;
            border: 0;
            border-radius: 11px;
            font-weight: 750;
            min-height: 42px;
            box-shadow: 0 4px 12px rgba(32, 166, 138, 0.18);
        }

        .stButton > button[kind="primary"]:hover {
            background: #126B56;
            color: white;
            border: 0;
        }

        [data-testid="stExpander"] {
            background: white;
            border: 1px solid #DCEBE1;
            border-radius: 13px;
        }

        [data-testid="stAlert"] {
            border-radius: 12px;
        }

        hr {
            border-color: #DCEBE1;
        }

        #MainMenu, footer {
            visibility: hidden;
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

    left, right = st.columns([1.1, 1], gap="large")

    with left:
        st.markdown(
            """
            <div style="
                position:relative; overflow:hidden;
                background:linear-gradient(150deg,#F4FBF8 0%,#E2F3EC 55%,#C8E9DE 100%);
                padding:32px 30px 26px; border-radius:22px;
                min-height:510px; color:#123D35;
                border:1px solid #D2E8DE;
                box-shadow:0 18px 42px rgba(18,61,53,.12);
            ">
                <div style="display:flex;align-items:center;gap:9px;
                    font-size:11px;letter-spacing:2px;font-weight:800;
                    color:#16836D;">
                    <span style="width:9px;height:9px;border-radius:50%;
                        background:#20A68A;display:inline-block;"></span>
                    PHARMACEUTICAL SCIENCE
                </div>
                <div style="font-size:39px;font-weight:850;
                    letter-spacing:-1.5px;margin-top:19px;color:#123D35;">
                    PharmaPilot
                </div>
                <div style="font-size:19px;font-weight:650;
                    color:#267A68;margin-top:5px;">
                    Precision in Every Batch.
                </div>
                <div style="font-size:14px;line-height:1.8;
                    color:#52736A;margin-top:12px;max-width:390px;">
                    Intelligent quality control, laboratory insights,
                    and safer pharmaceutical manufacturing.
                </div>
                <div style="margin-top:22px;background:rgba(255,255,255,.56);
                    border:1px solid rgba(255,255,255,.9);
                    border-radius:17px;padding:8px;">
                    <svg viewBox="0 0 520 245" width="100%"
                         xmlns="http://www.w3.org/2000/svg">
                        <defs>
                            <linearGradient id="flaskLiquid" x1="0" y1="0" x2="0" y2="1">
                                <stop offset="0%" stop-color="#65D6B4" stop-opacity=".55"/>
                                <stop offset="100%" stop-color="#159B80" stop-opacity=".9"/>
                            </linearGradient>
                            <linearGradient id="glass" x1="0" y1="0" x2="1" y2="1">
                                <stop offset="0%" stop-color="#FFFFFF" stop-opacity=".95"/>
                                <stop offset="100%" stop-color="#B9E6D8" stop-opacity=".55"/>
                            </linearGradient>
                        </defs>
                        <circle cx="260" cy="120" r="104" fill="#D9F0E7" opacity=".65"/>
                        <circle cx="260" cy="120" r="78" fill="#EAF7F1"/>
                        <!-- Erlenmeyer flask -->
                        <path d="M230 35 L290 35 L290 93 L337 188
                                 Q344 207 322 211 L198 211
                                 Q176 207 183 188 L230 93 Z"
                              fill="url(#glass)" stroke="#398F7B" stroke-width="4"/>
                        <path d="M211 153 L309 153 L335 192
                                 Q340 204 322 207 L198 207
                                 Q180 204 185 192 Z"
                              fill="url(#flaskLiquid)" opacity=".9"/>
                        <path d="M230 35 L290 35" stroke="#398F7B"
                              stroke-width="7" stroke-linecap="round"/>
                        <path d="M216 151 Q260 143 304 151"
                              fill="none" stroke="#FFFFFF" stroke-width="3" opacity=".8"/>
                        <circle cx="238" cy="174" r="5" fill="#FFFFFF" opacity=".8"/>
                        <circle cx="277" cy="185" r="7" fill="#FFFFFF" opacity=".7"/>
                        <circle cx="292" cy="166" r="3.5" fill="#FFFFFF"/>
                        <!-- Test tubes -->
                        <g transform="translate(82 63) rotate(-12)">
                            <rect x="0" y="0" width="25" height="116" rx="12"
                                  fill="url(#glass)" stroke="#398F7B" stroke-width="3"/>
                            <path d="M3 76 L22 76 L22 103 Q22 113 12 113
                                     Q3 113 3 103 Z" fill="#8BD8C0"/>
                            <path d="M-2 4 L27 4" stroke="#398F7B"
                                  stroke-width="6" stroke-linecap="round"/>
                        </g>
                        <g transform="translate(405 77) rotate(13)">
                            <rect x="0" y="0" width="24" height="105" rx="11"
                                  fill="url(#glass)" stroke="#398F7B" stroke-width="3"/>
                            <path d="M3 61 L21 61 L21 93 Q21 102 12 102
                                     Q3 102 3 93 Z" fill="#4DB99C"/>
                            <path d="M-2 4 L26 4" stroke="#398F7B"
                                  stroke-width="6" stroke-linecap="round"/>
                        </g>
                        <!-- Molecule -->
                        <g stroke="#23977E" stroke-width="3" fill="#F7FFFB">
                            <path d="M120 38 L148 20 L177 38 L177 70 L148 87 L120 70 Z"
                                  fill="none"/>
                            <circle cx="120" cy="38" r="7"/>
                            <circle cx="148" cy="20" r="7"/>
                            <circle cx="177" cy="38" r="7"/>
                            <circle cx="177" cy="70" r="7"/>
                            <circle cx="148" cy="87" r="7"/>
                            <circle cx="120" cy="70" r="7"/>
                        </g>
                        <g stroke="#23977E" stroke-width="3" fill="#F7FFFB">
                            <path d="M365 36 L390 20 L415 36 L415 64"
                                  fill="none"/>
                            <circle cx="365" cy="36" r="6"/>
                            <circle cx="390" cy="20" r="6"/>
                            <circle cx="415" cy="36" r="6"/>
                            <circle cx="415" cy="64" r="6"/>
                        </g>
                        <circle cx="350" cy="208" r="5" fill="#20A68A"/>
                        <circle cx="160" cy="205" r="4" fill="#20A68A"/>
                    </svg>
                </div>
                <div style="display:flex;justify-content:space-between;
                    gap:8px;margin-top:18px;flex-wrap:wrap;">
                    <span style="background:#FFFFFFB8;padding:8px 11px;
                        border-radius:9px;font-size:11px;font-weight:750;
                        color:#267A68;">QUALITY CONTROL</span>
                    <span style="background:#FFFFFFB8;padding:8px 11px;
                        border-radius:9px;font-size:11px;font-weight:750;
                        color:#267A68;">LAB ANALYTICS</span>
                    <span style="background:#FFFFFFB8;padding:8px 11px;
                        border-radius:9px;font-size:11px;font-weight:750;
                        color:#267A68;">TRACEABILITY</span>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with right:
        st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)
        st.markdown("### Welcome back")
        st.markdown("Choose a demo identity to access your workspace.")
        st.markdown(
            """
            <div style="background:#EAF7F5;border-left:4px solid #13B8A6;
                padding:12px 15px;border-radius:8px;
                color:#315B5A;font-size:13px;margin:20px 0;">
                Demo environment | Simulated login, not production authentication.
            </div>
            """,
            unsafe_allow_html=True,
        )

        selected_name = st.selectbox(
            "Select your demo user",
            list(DEMO_USERS.keys()),
        )

        selected_user = DEMO_USERS[selected_name]
        role_label = ROLE_LABELS.get(
            selected_user["role"], selected_user["role"]
        )
        st.markdown(
            f"""
            <div style="background:#F3F7FA;border:1px solid #DCE8EF;
                padding:14px 16px;border-radius:10px;margin:12px 0 20px;">
                <div style="font-size:12px;color:#718096;">SELECTED ROLE</div>
                <div style="font-size:17px;font-weight:700;color:#10243A;
                    margin-top:4px;">{role_label}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        if st.button("Continue", type="primary", use_container_width=True):
            user = DEMO_USERS[selected_name]
            st.session_state.current_user = {
                "name": selected_name,
                **user,
            }
            st.rerun()

    st.markdown(
        "<div style='text-align:center;color:#8293A3;font-size:12px;"
        "margin-top:35px;'>PharmaPilot | RoboCraft 2.0</div>",
        unsafe_allow_html=True,
    )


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
