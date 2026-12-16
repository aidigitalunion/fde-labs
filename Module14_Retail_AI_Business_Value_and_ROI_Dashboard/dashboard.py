"""ROI dashboard for the CFO and the retail operations director.   streamlit run dashboard.py

Every number is computed by value_model.py from the pilot data and the assumptions you set in the sidebar.
"""
import json

import pandas as pd
import streamlit as st
import yaml

import value_model as vm

st.set_page_config(page_title="AI replenishment — value & ROI", layout="wide")
df = vm.load()
A = yaml.safe_load((vm.H / "assumptions.yaml").read_text(encoding="utf-8"))
sm = vm.store_means(df)

st.sidebar.header("Assumptions")
method = st.sidebar.selectbox("Effect measurement method", ["diff_in_diff", "naive_pilot_vs_control", "naive_before_after"])
A["finance"]["gross_margin"] = st.sidebar.slider("Gross margin on recovered sales", 0.15, 0.45, A["finance"]["gross_margin"], 0.01)
A["finance"]["hours_benefit_realisation"] = st.sidebar.slider("Share of saved hours that become real savings", 0.0, 1.0, A["finance"]["hours_benefit_realisation"], 0.1)
A["costs"]["per_year_eur"]["licence_per_store"] = st.sidebar.number_input("Licence per store per year (€)", 0, 50000, A["costs"]["per_year_eur"]["licence_per_store"], 500)
A["rollout"]["stores"] = st.sidebar.slider("Stores in rollout", 12, 200, A["rollout"]["stores"], 4)
effect_haircut = st.sidebar.slider("Haircut on measured effect (prudence)", 0.0, 0.5, 0.0, 0.05)

eff = {k: vm.effect(sm, k, method) * (1 - effect_haircut) for k in vm.KPIS}
tok = sm[(sm.group == "pilot") & (sm.period == "pilot")].llm_tokens.mean()
bc = vm.business_case(eff, tok, A)

st.title("AI replenishment pilot — business value and ROI")
st.caption("Kempen Fresh (fictional) · 12 pilot stores vs 28 control stores · 12 weeks before vs 12 weeks during")
c = st.columns(4)
c[0].metric("NPV (3 years)", f"€{bc['npv'] / 1e6:,.2f} M")
c[1].metric("ROI (3 years)", f"{bc['roi']:.0%}")
c[2].metric("Payback", f"{bc['payback_months']} months" if bc["payback_months"] else "not within horizon")
c[3].metric("Benefit / year (full run-rate)", f"€{bc['benefit_full_year'] / 1e6:,.2f} M")
if method != "diff_in_diff":
    st.error(f"⚠️ '{method}' is biased for this pilot (season and/or store selection). Use diff_in_diff for decisions.")

st.subheader("1 · Did it work? Pilot vs control stores, week by week")
kpi = st.selectbox("KPI", list(vm.KPIS), format_func=lambda k: vm.KPIS[k])
trend = df.groupby(["week", "group"])[kpi].mean().unstack()
st.line_chart(trend)
st.caption("The pilot starts after week 12. Look at the gap between the lines BEFORE and AFTER, not at the level of the pilot line alone.")
rows = [{"KPI": vm.KPIS[k], **{m: round(vm.effect(sm, k, m), 4 if k == "stockout_rate" else 1) for m in ["naive_before_after", "naive_pilot_vs_control", "diff_in_diff"]}} for k in vm.KPIS]
st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")

st.subheader("2 · What is it worth?")
l, r = st.columns(2)
l.write("**Benefit per store per year**")
l.bar_chart(pd.Series(bc["benefit_per_store_year"]))
r.write("**Cash flow by year (€)**")
r.bar_chart(pd.Series(bc["cashflows"], index=[f"Y{i}" for i in range(len(bc["cashflows"]))]))
st.write(f"Run cost €{bc['run_cost_year']:,.0f}/year (LLM tokens only €{bc['llm_cost_year']:,.0f}) · one-off €{bc['one_off']:,.0f}")

st.subheader("3 · How sure are we? Sensitivity of NPV (±30 %)")
t = vm.sensitivity(eff, tok, A, bc["npv"])
st.dataframe(pd.DataFrame([{"Driver": n, "NPV at −30 %": round(lo), "NPV at +30 %": round(hi)} for n, lo, hi, _ in t]), hide_index=True, width="stretch")
with st.expander("Assumptions used (JSON)"):
    st.code(json.dumps(A, indent=1))
