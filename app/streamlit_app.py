import sys
from pathlib import Path
import os
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from agent.agent import ask  # noqa: E402
from agent.runner import open_readonly  # noqa: E402
from app.queries import (  # noqa: E402
    METRICS, bank_trend, list_banks, list_quarters, load_eval_results, quarter_ranking,
)

ALLOW_LIVE_AGENT = os.getenv("ALLOW_LIVE_AGENT") == "1"

st.set_page_config(page_title="Bank Call Report Explorer", layout="wide")


@st.cache_resource
def get_con():
    return open_readonly(ROOT / "data" / "gold")


@st.cache_data
def latest_quarter_stats(_con, quarter: str) -> dict:
    df = quarter_ranking(_con, quarter, "ROA")
    return {"banks": len(df), "median_roa": float(df["ROA"].median())}


EXAMPLE_QUESTIONS = [
    ("Which bank had the highest ROA in the latest quarter?",
     "JPMorgan Chase, at about 1.48% ROA for September 2026."),
    ("What was U.S. Bank's loan-to-deposit ratio at June 30, 2026?",
     "About 74.9%."),
    ("Which bank had the highest loan-to-deposit ratio at March 31, 2026?",
     "Truist Bank, at about 78.9%."),
    ("Which bank's loan-to-deposit ratio rose the most from June 30, 2026 to September 30, 2026?",
     "Bank of America, up about 1.5 points."),
]

con = get_con()
banks = list_banks(con)
quarters = list_quarters(con)
latest = quarters[-1]
stats = latest_quarter_stats(con, latest)
eval_run = load_eval_results()

st.title("Bank Call Report Explorer")
st.write(
    "Quarterly financial and regulatory ratios for eight large US banks, "
    "from the FDIC BankFind API. Ratios are in percent. "
    "Every number here comes from the FDIC Call Report data, transformed in this project."
)

m1, m2, m3, m4 = st.columns(4)
m1.metric("Banks tracked", len(banks))
m2.metric("Latest quarter", latest)
m3.metric("Median ROA, latest quarter", f"{stats['median_roa']:.2f}%")
if eval_run:
    m4.metric("Agent eval score", f"{eval_run['passed']} of {eval_run['total']}")
else:
    m4.metric("Agent eval score", "not run yet")

explore_tab, agent_tab, eval_tab = st.tabs(["Explore", "Ask (agent)", "Eval"])

with explore_tab:
    st.subheader("Compare banks over time")
    col1, col2 = st.columns([3, 1])
    selected = col1.multiselect("Banks", banks, default=banks[:3], key="compare_banks")
    metric_label = col2.selectbox("Metric", list(METRICS), key="compare_metric")
    if selected:
        frames = []
        for bank in selected:
            t = bank_trend(con, bank, METRICS[metric_label])
            t = t.rename(columns={METRICS[metric_label]: bank}).set_index("REPDTE")
            frames.append(t)
        chart_df = pd.concat(frames, axis=1)
        st.line_chart(chart_df)
    else:
        st.info("Pick at least one bank to see its trend.")

    st.subheader("Banks ranked in one quarter")
    col3, col4 = st.columns(2)
    quarter = col3.selectbox("Quarter", quarters, index=len(quarters) - 1, key="rank_quarter")
    rank_label = col4.selectbox("Metric", list(METRICS), key="rank_metric")
    ranking = quarter_ranking(con, quarter, METRICS[rank_label])
    ranking = ranking.rename(columns={"NAME": "Bank", METRICS[rank_label]: rank_label})
    st.dataframe(ranking, use_container_width=True, hide_index=True)

with agent_tab:
    st.subheader("Example questions")
    st.caption("Answers below were checked against the data. They cost nothing to view.")
    for question, answer in EXAMPLE_QUESTIONS:
        with st.container(border=True):
            st.write(f"**{question}**")
            st.write(answer)

    st.divider()
    if not ALLOW_LIVE_AGENT:
        st.info("The live agent is turned off in this public demo. The example questions above show what it answers.")
        enabled = False
    else:
        enabled = st.toggle(
            "Enable live agent",
            value=False,
            help="Each question calls Claude and costs a small amount. Off by default.",
        )
    if not enabled:
        st.info("The live agent is off. Turn it on above to ask your own question.")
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

with eval_tab:
    st.subheader("How the score is produced")
    st.write(
        "Twenty questions with answers computed directly from the gold data, "
        "not from the model. The agent writes SQL, the SQL runs on the data, "
        "and the result is compared to the expected value."
    )
    with st.expander("Known limitations"):
        st.write(
            "Bank names are free text, so the agent sometimes guesses a name fragment that doesn't match. "
            "Ranking questions with near-ties can flip between runs. Questions about live prices or "
            "anything outside the dataset are refused by design."
        )
    if eval_run:
        rows = [
            {"Question": r["question"], "Passed": r["passed"], "SQL": r.get("sql") or ""}
            for r in eval_run["results"]
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
    else:
        st.info("No eval run found. Run `python3 -m evals.run_evals` to generate one.")