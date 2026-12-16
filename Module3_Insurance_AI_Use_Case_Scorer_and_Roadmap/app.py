"""Interactive use-case scorer.  Run:  streamlit run app.py   (opens http://localhost:8501)"""
from pathlib import Path

import pandas as pd
import streamlit as st

from scoring import COLUMNS, Weights, load, score

HERE = Path(__file__).parent
st.set_page_config(page_title="AI Use-Case Scorer — VerzekerPlus", layout="wide")
st.title("AI use-case scorer · VerzekerPlus (fictional insurer)")
st.caption("Change the weights with the sponsor, edit scores in the table, and watch the ranking change. Digital Union AI Academy · FDE Module 3")

with st.sidebar:
    st.header("Group weights (must total 100%)")
    wv = st.slider("Value", 0.0, 1.0, 0.45, 0.05)
    wf = st.slider("Feasibility", 0.0, 1.0, 0.30, 0.05)
    wc = st.slider("Complexity (inverted)", 0.0, 1.0, 0.10, 0.05)
    wr = st.slider("Risk (inverted)", 0.0, 1.0, 0.15, 0.05)
    total = wv + wf + wc + wr
    st.metric("Total", f"{total:.0%}", delta=None if abs(total - 1) < 0.01 else "must be 100%")
    st.header("Thresholds")
    hv = st.slider("High value ≥", 1.0, 5.0, 3.5, 0.1)
    hf = st.slider("High feasibility ≥", 1.0, 5.0, 3.5, 0.1)
    real = st.slider("Realisation factor (time saved → €)", 0.0, 1.0, 0.6, 0.05)

st.subheader("1 · Scores (edit the cells — 1 to 5)")
df = st.data_editor(load(), width="stretch", num_rows="dynamic", key="uc")

if abs(total - 1) > 0.01:
    st.error("Group weights must add up to 100% before scoring.")
    st.stop()

ranked = score(df, Weights(value=wv, feasibility=wf, complexity=wc, risk=wr, high_value=hv, high_feasibility=hf, realisation=real))

c1, c2 = st.columns([3, 2])
with c1:
    st.subheader("2 · Ranking")
    st.dataframe(ranked[COLUMNS], width="stretch", hide_index=True)
with c2:
    st.subheader("3 · Value vs feasibility")
    st.scatter_chart(ranked, x="feasibility_score", y="value_score", color="quadrant", size="priority")
    st.caption(f"Quick win = value ≥ {hv} and feasibility ≥ {hf}")

st.subheader("4 · Portfolio check against the budget (EUR 900k one-off, EUR 250k run/yr)")
pick = st.multiselect("Select the use cases you propose for 2027", ranked["id"].tolist(), default=ranked["id"].head(3).tolist())
sel = ranked[ranked["id"].isin(pick)]
k1, k2, k3, k4 = st.columns(4)
k1.metric("Build cost", f"€{sel.build_cost_eur.sum():,.0f}", delta=f"€{900000 - sel.build_cost_eur.sum():,.0f} left")
k2.metric("Run cost / yr", f"€{sel.run_cost_per_year_eur.sum():,.0f}", delta=f"€{250000 - sel.run_cost_per_year_eur.sum():,.0f} left")
k3.metric("Annual benefit", f"€{sel.annual_benefit_eur.sum():,.0f}")
missing = [d for d in sel.depends_on.dropna() for d in str(d).split(";") if d and d not in pick]
k4.metric("Missing dependencies", len(missing))
if missing:
    st.warning(f"Selected use cases depend on: {', '.join(sorted(set(missing)))}")

st.download_button("Download ranking (CSV)", ranked.to_csv(index=False).encode(), "ranked_use_cases.csv", "text/csv")
