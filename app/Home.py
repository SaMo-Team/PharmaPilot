import streamlit as st

from common import setup_page, render_sidebar, ROLE_LABELS


setup_page("Home", "💊")
user = render_sidebar()

# Hero section
st.markdown(
    """
    <div style="
        background: linear-gradient(120deg, #10243A 0%, #174B63 65%, #13B8A6 100%);
        padding: 34px 36px;
        border-radius: 18px;
        margin-bottom: 26px;
        color: white;
        box-shadow: 0 8px 24px rgba(16, 36, 58, 0.13);
    ">
        <div style="
            color: #8DE8DC;
            font-size: 13px;
            font-weight: 700;
            letter-spacing: 2px;
            margin-bottom: 10px;
        ">PHARMACEUTICAL OPERATIONS PLATFORM</div>
        <div style="
            color: white;
            font-size: 36px;
            font-weight: 800;
            margin-bottom: 8px;
        ">💊 PharmaPilot</div>
        <div style="
            color: #E0F2F1;
            font-size: 17px;
        ">AI Agent for Pharmaceutical Manufacturing</div>
        <div style="
            color: #D1E7E8;
            font-size: 14px;
            margin-top: 18px;
            max-width: 750px;
            line-height: 1.7;
        ">
            Intelligent support for manufacturing operations, laboratory
            monitoring, and pharmaceutical knowledge — with human oversight
            at every critical decision.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# Session overview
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
