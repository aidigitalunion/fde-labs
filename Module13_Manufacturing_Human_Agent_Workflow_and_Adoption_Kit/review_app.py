"""Shift-lead / technician review screen.   streamlit run review_app.py"""
import json

import streamlit as st

from review import REASONS, decide, pending

st.set_page_config(page_title="Work-order review", layout="wide")
st.title("🛠️ Work orders waiting for your decision")
st.caption("Drafts by the AI agent. You stay responsible for what is released. Kempen Plastics (fictional)")
user = st.sidebar.text_input("Your user id", "E07")
role = st.sidebar.selectbox("Your role", ["shift_lead", "technician", "all"])
items = pending(None if role == "all" else role)
st.sidebar.metric("Pending", len(items))
if not items:
    st.success("Nothing waiting. Run `python agent_drafter.py` to draft new work orders.")
for it in items:
    d = json.loads(it["draft"])
    safety = it["autonomy"] == "L1_human_decides"
    with st.expander(f"{'⚠️ SAFETY · ' if safety else ''}{it['wo_id']} · {d.get('priority')} · {d.get('asset_id')} · {d.get('problem', '')[:60]}", expanded=safety):
        st.write(f"**Rule:** {it['rule']} · **Autonomy:** `{it['autonomy']}` · created {it['created']}")
        if safety:
            st.warning("Safety-related. The draft is advisory only. Check lockout/tagout and guarding before releasing.")
        c1, c2 = st.columns(2)
        asset = c1.text_input("Asset", d.get("asset_id", ""), key=f"a{it['wo_id']}")
        problem = c1.text_area("Problem", d.get("problem", ""), key=f"p{it['wo_id']}")
        actions = c2.text_area("Actions (one per line)", "\n".join(d.get("actions", [])), key=f"ac{it['wo_id']}")
        parts = c2.text_input("Spare parts (comma separated)", ", ".join(d.get("spare_parts", [])), key=f"sp{it['wo_id']}")
        checked = st.checkbox("I have checked LOTO / safety measures", key=f"s{it['wo_id']}") if safety else False
        final = {**d, "asset_id": asset, "problem": problem, "actions": [x for x in actions.splitlines() if x.strip()],
                 "spare_parts": [x.strip() for x in parts.split(",") if x.strip()]}
        edited = final != d
        b1, b2, b3 = st.columns([1, 2, 1])
        if b1.button("✅ Release" + (" with my edits" if edited else ""), key=f"ok{it['wo_id']}"):
            st.toast(decide(it["wo_id"], "edit" if edited else "approve", user, final=final, safety_checked=checked))
            st.rerun()
        reason = b2.selectbox("Reject reason", REASONS, key=f"r{it['wo_id']}")
        if b3.button("❌ Reject", key=f"no{it['wo_id']}"):
            st.toast(decide(it["wo_id"], "reject", user, reason=reason))
            st.rerun()
