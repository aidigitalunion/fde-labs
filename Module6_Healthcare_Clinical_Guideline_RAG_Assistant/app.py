"""Clinical guideline assistant UI.  Run:  streamlit run app.py   (after: python rag.py ingest)"""
import streamlit as st

import rag

st.set_page_config(page_title="Guideline Assistant", page_icon="🏥", layout="wide")
st.title("🏥 Clinical Guideline Assistant")
st.caption("FICTIONAL training guidelines — not clinical advice · answers only from approved, current documents for your role and site")
with st.sidebar:
    role = st.selectbox("Your role", ["nurse", "physician", "pharmacist", "visitor_desk"])
    site = st.selectbox("Your site", ["Antwerp", "Ghent"])
    mode = st.radio("Search mode", ["hybrid", "keyword", "vector"])
    k = st.slider("Sources (k)", 1, 8, 4)
    show = st.checkbox("Show retrieved chunks", True)
q = st.text_input("Ask a question", "When do I record observations during a blood transfusion?")
if st.button("Ask", type="primary") and q:
    with st.spinner("Searching approved guidelines..."):
        r = rag.ask(q, role, site, k=k, mode=mode)
    st.markdown(f"### Answer\n{r['answer']}")
    if r["sources"]:
        st.markdown("**Sources:** " + " · ".join(r["sources"]))
    if show and r["hits"]:
        st.markdown("#### Retrieved (after access-control and version filters)")
        for i, h in enumerate(r["hits"], 1):
            with st.expander(f"S{i} · {h.doc_id} v{h.version} › {h.section} · score {h.score}"):
                st.write(h.text)
