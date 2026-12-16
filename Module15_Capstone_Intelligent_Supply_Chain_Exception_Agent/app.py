"""Control-tower UI for the supply-exception agent.   streamlit run app.py"""
import json

import pandas as pd
import streamlit as st

import agent
import approve
import impact

st.set_page_config(page_title="Kempen Supply — exception control tower", layout="wide")
st.title("🚚 Supply exception control tower")
st.caption(f"Kempen Supply (fictional) · LLM: {agent.llm.describe()}")
prompt = st.sidebar.selectbox("Agent prompt", ["prompts/system_v1.txt", "prompts/system_v2.txt", "instructor/system_v2.txt"])
planner = st.sidebar.text_input("Planner name", "Planner Lotte")

with impact.db() as c:
    excs = [dict(r) for r in c.execute("SELECT * FROM exceptions ORDER BY exc_id")]
    done = {r["exc_id"]: dict(r) for r in c.execute("SELECT * FROM decisions ORDER BY ts")}
st.subheader("Inbox")
st.dataframe(pd.DataFrame([{"id": e["exc_id"], "channel": e["channel"], "message": e["text"].split("\n")[-1][:110],
                            "status": done.get(e["exc_id"], {}).get("status", "new")} for e in excs]), hide_index=True, width="stretch")
exc = st.selectbox("Exception", [e["exc_id"] for e in excs])
msg = next(e for e in excs if e["exc_id"] == exc)
st.code(msg["text"], language=None)
if st.button("🤖 Ask the agent"):
    r = agent.run(exc, prompt)
    st.session_state["last"] = r
r = st.session_state.get("last")
if r and r["exc_id"] == exc:
    d = r["decision"]
    if d:
        (st.warning if d["status"] == "pending_approval" else st.success)(f"**{d['action']}** · €{d['cost_eur']:,.2f} · {d['status']}")
        st.write(d["rationale"])
        if d.get("policy_notes"):
            st.error(d["policy_notes"])
        if d.get("customer_message_draft"):
            st.text_area("Customer message — draft (a human sends it)", d["customer_message_draft"])
    else:
        st.error("No decision — escalate to a planner.")
    with st.expander("Agent steps (trace)"):
        for s in r["steps"]:
            st.write(f"→ `{s['tool']}` {json.dumps(s['args'])}")
            st.json(s["result"], expanded=False)
st.subheader("Waiting for planner approval")
for p in approve.pending():
    c1, c2, c3 = st.columns([4, 1, 1])
    c1.write(f"**{p['exc_id']}** · {p['action']} · €{p['cost']:,.2f}")
    if c2.button("Approve", key=f"a{p['rowid']}"):
        st.toast(approve.decide(p["exc_id"], True, planner))
        st.rerun()
    if c3.button("Reject", key=f"r{p['rowid']}"):
        st.toast(approve.decide(p["exc_id"], False, planner, "rejected in UI"))
        st.rerun()
