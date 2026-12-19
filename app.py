import json

import streamlit as st
from checker import check, split_claims
from examples import EXAMPLES, POLICY

st.set_page_config(page_title="GroundCheck", page_icon="🔎", layout="wide")
st.markdown("""
<style>
.block-container {max-width: 1140px; padding-top: 3.5rem;}
h1 {letter-spacing: -0.05em;}
[data-testid="stMetricValue"] {font-weight: 650;}
textarea {line-height: 1.65 !important;}
</style>
""", unsafe_allow_html=True)


@st.cache_resource
def load_model():
    from fastembed import TextEmbedding
    return TextEmbedding("sentence-transformers/all-MiniLM-L6-v2", threads=2)


def load_example():
    st.session_state.policy = POLICY
    st.session_state.answer = EXAMPLES[st.session_state.example]
    st.session_state.required = [split_claims(POLICY)[-1]]


st.caption("SUPPORT  /  ANSWER REVIEW")
st.title("GroundCheck")
st.write("Check each claim in an AI answer against your policy.")
examples, reset = st.columns([4, 1], vertical_alignment="bottom")
examples.selectbox("Load an example", list(EXAMPLES), key="example", on_change=load_example)
reset.button("Reset example", on_click=load_example, use_container_width=True)
if "policy" not in st.session_state:
    load_example()

left, right = st.columns(2)
policy = left.text_area("Reference policy", key="policy", height=165, max_chars=6000)
answer = right.text_area("AI answer", key="answer", height=165, max_chars=3000)
facts = list(dict.fromkeys(split_claims(policy)))
st.session_state.required = [f for f in st.session_state.required if f in facts]
required = st.multiselect("Facts the answer must include", facts, key="required")
semantic = st.toggle("Use MiniLM to rank similar evidence", help="Downloads model weights on first use. Text stays on the machine running the app.")

if not facts or not split_claims(answer):
    st.info("Enter both a policy and an answer to see the review.")
    st.stop()

# Recompute as the inputs change so an old report never appears under new text.
try:
    report = check(policy, answer, required, load_model().embed if semantic else None)
except Exception:
    if not semantic:
        raise
    st.warning("MiniLM unavailable. Showing the rule-based review instead.")
    report = check(policy, answer, required)

st.divider()
rows = report["claims"]
a, b, c = st.columns(3)
a.metric("Groundedness", f"{report['score']:g}%")
b.metric("Supported claims", f"{sum(r['verdict'] == 'Supported' for r in rows)} / {len(rows)}")
c.metric("Required facts missing", len(report["missing"]))
st.caption("Groundedness counts supported claims only. Missing facts are tracked separately.")
colors = {"Supported": "green", "Contradicted": "red", "Unsupported": "orange", "Off topic": "gray"}
for i, row in enumerate(rows, 1):
    with st.container(border=True):
        verdict = row["verdict"]
        st.markdown(f"**Claim {i}**  :{colors[verdict]}-badge[{verdict}]")
        st.text(row["claim"])
        st.caption(row["reason"])
        if row["evidence"]:
            st.caption("Closest policy text" if verdict == "Unsupported" else "Policy evidence")
            st.text(row["evidence"])

if report["missing"]:
    st.subheader("Required facts missing or stated incorrectly")
    for fact in report["missing"]:
        st.text(fact)
st.download_button("Download report", data=json.dumps(report, indent=2),
                   file_name="groundcheck.json", mime="application/json")
st.caption("Heuristic review for short English policies. Check the evidence before relying on a verdict.")
