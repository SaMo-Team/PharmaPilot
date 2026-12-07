
import streamlit as st

from common import setup_page, render_sidebar


setup_page("Home", "💊")

user = render_sidebar()

st.title("💊 PharmaPilot")
st.subheader("AI Agent for Pharmaceutical Manufacturing")

st.markdown(
    """
    Welcome to **PharmaPilot**.

    An AI-powered assistant designed to support pharmaceutical
    manufacturing operations through three intelligent modules.
    """
)

st.divider()

st.header("Platform Modules")

col1, col2, col3 = st.columns(3)

with col1:
    st.subheader("M1 — Batch & Inventory")
    st.write(
        "Production planning, material availability, "
        "FEFO allocation, and purchase order proposals."
    )

with col2:
    st.subheader("M2 — Stability Monitor")
    st.write(
        "Laboratory data analysis, stability trends, "
        "OOT/OOS detection, and HPLC monitoring."
    )

with col3:
    st.subheader("M3 — API Intelligence")
    st.write(
        "API information, formulation evidence, "
        "impurity limits, and regulatory references."
    )

st.divider()

st.header("Human Approval Workflow")

st.info(
    """
    PharmaPilot does not execute proposed actions automatically.

    Actions requiring approval are reviewed by authorized demo roles
    before execution. All decisions are recorded for traceability.
    """
)

st.header("Current Session")

col1, col2 = st.columns(2)

with col1:
    st.metric("Logged-in User", user["name"])

with col2:
    st.metric("Assigned Role", user["role"])

st.caption(
    "PharmaPilot — RoboCraft 2.0 | SaMo Team | Pharmacy Track"
)
