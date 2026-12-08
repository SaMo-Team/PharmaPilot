import streamlit as st
import textwrap

from common import setup_page, render_sidebar, ROLE_LABELS


setup_page("Home", "💊")
user = render_sidebar()

# Pharmaceutical hero section
st.html(
    textwrap.dedent("""
    <style>
    .pp-hero {
        position: relative;
        overflow: hidden;
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 25px;
        padding: 38px 40px;
        min-height: 300px;
        border-radius: 22px;
        background: linear-gradient(115deg, #103B32 0%, #176653 58%, #20A68A 100%);
        box-shadow: 0 12px 32px rgba(16, 59, 50, .18);
        color: white;
    }
    .pp-hero:before {
        content: "";
        position: absolute;
        width: 330px;
        height: 330px;
        border: 1px solid rgba(255,255,255,.13);
        border-radius: 50%;
        right: 7%;
        top: -100px;
    }
    .pp-hero:after {
        content: "";
        position: absolute;
        width: 230px;
        height: 230px;
        border: 1px solid rgba(255,255,255,.12);
        border-radius: 50%;
        right: 12%;
        top: -50px;
    }
    .pp-hero-copy { position: relative; z-index: 2; max-width: 650px; }
    .pp-eyebrow {
        color: #A8F0D8;
        font-size: 12px;
        font-weight: 800;
        letter-spacing: 2.5px;
        margin-bottom: 17px;
    }
    .pp-hero-title {
        color: white;
        font-size: 39px;
        font-weight: 850;
        line-height: 1.15;
        margin-bottom: 12px;
    }
    .pp-hero-subtitle {
        color: #D5F5E9;
        font-size: 19px;
        font-weight: 600;
        margin-bottom: 15px;
    }
    .pp-hero-description {
        color: #E0F2EB;
        font-size: 14px;
        line-height: 1.8;
        max-width: 570px;
    }
    .pp-lab-art {
        position: relative;
        z-index: 2;
        width: 235px;
        min-width: 190px;
        text-align: center;
        padding: 15px;
        border: 1px solid rgba(255,255,255,.22);
        border-radius: 22px;
        background: rgba(255,255,255,.10);
        backdrop-filter: blur(5px);
    }
    .pp-lab-art svg { width: 100%; max-width: 190px; height: auto; }
    .pp-lab-caption {
        color: #D9F8EA;
        font-size: 11px;
        font-weight: 800;
        letter-spacing: 1.5px;
        margin-top: 5px;
    }
    @media(max-width: 700px) {
        .pp-hero { padding: 28px 23px; }
        .pp-hero-title { font-size: 30px; }
        .pp-lab-art { display: none; }
    }
    </style>

    <div class="pp-hero">
        <div class="pp-hero-copy">
            <div class="pp-eyebrow">PHARMACEUTICAL INTELLIGENCE PLATFORM</div>
            <div class="pp-hero-title">PharmaPilot</div>
            <div class="pp-hero-subtitle">
                Smarter Science. Safer Manufacturing.
            </div>
            <div class="pp-hero-description">
                Your intelligent pharmaceutical operations companion.
                Monitor laboratory results, follow stability studies,
                assess production readiness, and support quality decisions
                with human oversight at every critical step.
            </div>
        </div>

        <div class="pp-lab-art">
            <svg viewBox="0 0 190 190" fill="none"
                 xmlns="http://www.w3.org/2000/svg">
                <circle cx="95" cy="95" r="83"
                        stroke="#B7F5DC" stroke-opacity=".24"/>
                <circle cx="95" cy="95" r="65"
                        stroke="#B7F5DC" stroke-opacity=".18"/>
                <path d="M78 35H112M85 35V78L54 137C50 147 58 156 69 156H121C132 156 140 147 136 137L105 78V35"
                      stroke="#F2FFF8" stroke-width="5"
                      stroke-linecap="round" stroke-linejoin="round"/>
                <path d="M66 119H124L137 143C140 150 133 156 125 156H65C57 156 51 150 55 143L66 119Z"
                      fill="#77DFC0" fill-opacity=".75"/>
                <circle cx="78" cy="133" r="5" fill="#F5FFF9"/>
                <circle cx="104" cy="143" r="4" fill="#F5FFF9"/>
                <circle cx="116" cy="128" r="3" fill="#F5FFF9"/>
                <path d="M24 56L34 46L44 56L34 66L24 56Z"
                      stroke="#B7F5DC" stroke-width="2"/>
                <path d="M145 48L153 40L161 48L153 56L145 48Z"
                      stroke="#B7F5DC" stroke-width="2"/>
                <circle cx="151" cy="117" r="5"
                        stroke="#B7F5DC" stroke-width="2"/>
                <circle cx="39" cy="119" r="4"
                        stroke="#B7F5DC" stroke-width="2"/>
                <path d="M34 66L39 115M153 56L151 112"
                      stroke="#B7F5DC" stroke-opacity=".55"
                      stroke-dasharray="3 5"/>
            </svg>
            <div class="pp-lab-caption">SCIENCE ? QUALITY ? TRUST</div>
        </div>
    </div>
    """)
)# Session overview
st.markdown("### Your Workspace")

col1, col2, col3 = st.columns(3)

with col1:
    st.metric("Logged-in User", user["name"])

with col2:
    role_label = ROLE_LABELS.get(user["role"], user["role"])
    st.metric("Assigned Role", role_label)

with col3:
    st.metric("Platform", "RoboCraft 2.0")

st.markdown("---")

# Platform modules
st.markdown("### Platform Modules")
st.caption("Explore the three intelligent modules powering PharmaPilot.")

col1, col2, col3 = st.columns(3)

with col1:
    st.markdown(
        """
        <div style="
            background: white;
            border: 1px solid #DCE8EF;
            border-top: 5px solid #13B8A6;
            border-radius: 14px;
            padding: 22px;
            min-height: 220px;
            box-shadow: 0 4px 14px rgba(16,36,58,0.04);
        ">
            <div style="font-size: 28px;">📦</div>
            <div style="color:#10243A;font-size:19px;font-weight:800;margin:10px 0;">
                M1 — Batch & Inventory
            </div>
            <div style="color:#63778A;font-size:14px;line-height:1.7;">
                Production planning, material availability, FEFO allocation,
                and purchase order proposals.
            </div>
            <div style="color:#0E9F91;font-size:12px;font-weight:700;margin-top:16px;">
                PRODUCTION OPERATIONS
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col2:
    st.markdown(
        """
        <div style="
            background: white;
            border: 1px solid #DCE8EF;
            border-top: 5px solid #4385D1;
            border-radius: 14px;
            padding: 22px;
            min-height: 220px;
            box-shadow: 0 4px 14px rgba(16,36,58,0.04);
        ">
            <div style="font-size: 28px;">🧪</div>
            <div style="color:#10243A;font-size:19px;font-weight:800;margin:10px 0;">
                M2 — Stability Monitor
            </div>
            <div style="color:#63778A;font-size:14px;line-height:1.7;">
                Laboratory data analysis, stability trends, OOT/OOS detection,
                and HPLC monitoring.
            </div>
            <div style="color:#4385D1;font-size:12px;font-weight:700;margin-top:16px;">
                QUALITY & LABORATORY
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

with col3:
    st.markdown(
        """
        <div style="
            background: white;
            border: 1px solid #DCE8EF;
            border-top: 5px solid #9670D5;
            border-radius: 14px;
            padding: 22px;
            min-height: 220px;
            box-shadow: 0 4px 14px rgba(16,36,58,0.04);
        ">
            <div style="font-size: 28px;">🔬</div>
            <div style="color:#10243A;font-size:19px;font-weight:800;margin:10px 0;">
                M3 — API Intelligence
            </div>
            <div style="color:#63778A;font-size:14px;line-height:1.7;">
                API information, formulation evidence, impurity limits,
                and regulatory references.
            </div>
            <div style="color:#9670D5;font-size:12px;font-weight:700;margin-top:16px;">
                PHARMACEUTICAL INTELLIGENCE
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown("---")

# Approval workflow
st.markdown("### 🛡️ Human Approval Workflow")

st.markdown(
    """
    <div style="
        background: #EAF7F5;
        border: 1px solid #BCE8DF;
        border-left: 5px solid #13B8A6;
        border-radius: 12px;
        padding: 20px 22px;
        color: #244B4B;
        line-height: 1.8;
    ">
        <div style="font-size:16px;font-weight:800;color:#126B63;margin-bottom:6px;">
            Human oversight is always in control
        </div>
        PharmaPilot does not execute proposed actions automatically.
        Actions requiring approval are reviewed by authorized demo roles
        before execution. All decisions are recorded for traceability.
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown("---")

st.caption(
    "PharmaPilot — RoboCraft 2.0 | SaMo Team | Pharmacy Track"
)
