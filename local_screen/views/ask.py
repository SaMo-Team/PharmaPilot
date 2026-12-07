"""Ask the agent: give it a goal and watch it work."""

import streamlit as st

from agent_view import run_and_show, show_result
from common import brain

EXAMPLES = {
    "M1 Production": "هل نقدر نصنع 200000 حبة Paracetamol 500 mg بتاريخ 2026-12-01؟",
    "M2 HPLC run": "Check HPLC run 7844 and tell me if its results can be trusted.",
    "M2 Trend": "Will the assay of stability study 104 stay within its limit until the end of shelf life?",
    "M3 Dossier": "Give me the verified dossier for montelukast sodium and any regulatory concerns.",
}

st.title("💬 Ask the agent")
st.caption("Give a goal, not steps. The agent chooses the tools.")

cols = st.columns(len(EXAMPLES))
for col, (label, text) in zip(cols, EXAMPLES.items()):
    if col.button(label, use_container_width=True):
        st.session_state["goal"] = text

goal = st.text_area("Goal", key="goal", height=90, placeholder="e.g. Can we make 200000 Paracetamol 500 mg on 2026-12-01?")

if brain() == "offline":
    st.info("Offline rules only check lab files. For free questions, choose Claude Code as the brain in the sidebar.")

if st.button("Run the agent", type="primary", disabled=not goal.strip()):
    run_and_show(goal.strip())
elif st.session_state.get("last_result"):
    st.divider()
    st.caption("Last result")
    show_result(st.session_state["last_result"])
