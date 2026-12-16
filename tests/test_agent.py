from types import SimpleNamespace

from agent import agent
from agent.runner import open_readonly
import pandas as pd


class StubClient:
    def __init__(self, sql):
        self.sql = sql
        self.messages = self

    def create(self, **kwargs):
        return SimpleNamespace(content=[SimpleNamespace(type="text", text=self.sql)])


def _con(tmp_path):
    pd.DataFrame([{"CERT": 628, "NAME": "T", "REPDTE": "2026-09-30", "ROA": 1.5,
                   "ROE": 15.0, "loan_to_deposit": 60.0, "equity_to_assets": 8.0,
                   "RBCRWAJ": 15.0, "RBC1AAJ": 7.0, "ASSET": 1, "DEP": 1,
                   "LNLSNET": 1, "EQ": 1}]).to_parquet(tmp_path / "bank_quarterly_metrics.parquet")
    pd.DataFrame([{"CERT": 628, "NAME": "T", "REPDTE": "2026-09-30"}]).to_parquet(
        tmp_path / "bank_trend.parquet")
    return open_readonly(tmp_path)


def test_cannot_answer_returns_message(tmp_path):
    r = agent.ask("what is the weather", client=StubClient("CANNOT_ANSWER"), con=_con(tmp_path))
    assert r["sql"] is None
    assert "can't answer" in r["answer"]


def test_unsafe_model_output_is_blocked(tmp_path):
    r = agent.ask("delete everything", client=StubClient("DROP VIEW bank_trend"), con=_con(tmp_path))
    assert r["rows"] is None
    assert "can't run" in r["answer"]


def test_valid_sql_returns_rows_and_citation(tmp_path):
    r = agent.ask("top roa", client=StubClient("SELECT NAME FROM bank_quarterly_metrics"), con=_con(tmp_path))
    assert len(r["rows"]) == 1
    assert "bank_quarterly_metrics" in r["answer"]

def test_markdown_fenced_sql_is_accepted(tmp_path):
    fenced = "```sql\nSELECT NAME FROM bank_quarterly_metrics\n```"
    r = agent.ask("top roa", client=StubClient(fenced), con=_con(tmp_path))
    assert r["rows"] is not None
    assert len(r["rows"]) == 1