import sys
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
# Streamlit puts app/ on the import path, not the project root, so add the root.
sys.path.insert(0, str(ROOT))

from agent.agent import ask  # noqa: E402
from agent.runner import open_readonly  # noqa: E402
from app.queries import METRICS, bank_trend, list_banks, list_quarters, quarter_ranking  # noqa: E402

st.set_page_config(page_title="Bank Call Report Explorer", layout="wide")
st.title("Bank Call Report Explorer")
st.caption("Public FDIC Call Report data. Ratios are in percent.")


@st.cache_resource
def get_con():
    return open_readonly(ROOT / "data" / "gold")


con = get_con()
banks = list_banks(con)
quarters = list_quarters(con)

explore_tab, agent_tab = st.tabs(["Explore", "Ask (agent)"])

with explore_tab:
    st.subheader("Bank over time")
    col1, col2 = st.columns(2)
    bank = col1.selectbox("Bank", banks, key="trend_bank")
    metric_label = col2.selectbox("Metric", list(METRICS), key="trend_metric")
    trend = bank_trend(con, bank, METRICS[metric_label])
    st.line_chart(trend.set_index("REPDTE"))

    st.subheader("Banks ranked in one quarter")
    col3, col4 = st.columns(2)
    quarter = col3.selectbox("Quarter", quarters, index=len(quarters) - 1, key="rank_quarter")
    rank_label = col4.selectbox("Metric", list(METRICS), key="rank_metric")
    ranking = quarter_ranking(con, quarter, METRICS[rank_label])
    st.dataframe(ranking, use_container_width=True, hide_index=True)

with agent_tab:
    enabled = st.toggle(
        "Enable live agent",
        value=False,
        help="Each question calls Claude and costs a small amount. Off by default.",
    )
    if not enabled:
        st.info("The live agent is off. Turn it on above to ask a question in plain English.")
    else:
        question = st.text_input(
            "Ask a question about the bank data",
            placeholder="Which bank had the highest ROE in the latest quarter?",
        )
        if st.button("Ask") and question.strip():
            with st.spinner("Asking Claude..."):
                try:
                    result = ask(question, con=con)
                except Exception as e:
                    st.error(f"The agent call failed: {e}")
                    result = None
            if result:
                st.write(result["answer"])
                if result["sql"]:
                    st.code(result["sql"], language="sql")
                if result.get("rows") is not None:
                    st.dataframe(result["rows"], use_container_width=True, hide_index=True)