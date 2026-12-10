import datetime

import pandas as pd
import pytest

from agent.runner import open_readonly
from app.queries import bank_trend, list_banks, list_quarters, quarter_ranking


@pytest.fixture
def con(tmp_path):
    rows = []
    for cert, name, roa_q1, roa_q2 in [(628, "BANK A", 1.0, 1.5), (3510, "BANK B", 2.0, 1.2)]:
        for repdte, roa in [("2026-03-31", roa_q1), ("2026-06-30", roa_q2)]:
            rows.append({
                "CERT": cert, "NAME": name, "REPDTE": datetime.date.fromisoformat(repdte),
                "ROA": roa, "ROE": 12.0, "loan_to_deposit": 50.0, "equity_to_assets": 8.0,
                "RBCRWAJ": 15.0, "RBC1AAJ": 7.0, "ASSET": 1, "DEP": 1, "LNLSNET": 1, "EQ": 1,
            })
    pd.DataFrame(rows).to_parquet(tmp_path / "bank_quarterly_metrics.parquet")
    pd.DataFrame([{"CERT": 628, "NAME": "BANK A", "REPDTE": datetime.date(2026, 3, 31)}]).to_parquet(
        tmp_path / "bank_trend.parquet")
    return open_readonly(tmp_path)


def test_list_banks_is_distinct_and_sorted(con):
    assert list_banks(con) == ["BANK A", "BANK B"]


def test_list_quarters_is_sorted(con):
    assert list_quarters(con) == ["2026-03-31", "2026-06-30"]


def test_bank_trend_returns_one_bank_oldest_first(con):
    df = bank_trend(con, "BANK A", "ROA")
    assert list(df["ROA"]) == [1.0, 1.5]


def test_bank_name_with_quote_is_treated_as_text(con):
    df = bank_trend(con, "x' OR '1'='1", "ROA")
    assert df.empty


def test_quarter_ranking_highest_first(con):
    df = quarter_ranking(con, "2026-03-31", "ROA")
    assert list(df["NAME"]) == ["BANK B", "BANK A"]


def test_unknown_metric_is_rejected(con):
    with pytest.raises(ValueError):
        bank_trend(con, "BANK A", "ASSET; DROP VIEW bank_trend")