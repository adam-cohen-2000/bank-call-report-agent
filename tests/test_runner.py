import pandas as pd
import pytest

from agent.guardrails import UnsafeSQLError
from agent.runner import open_readonly, run_query


@pytest.fixture
def con(tmp_path):
    pd.DataFrame([{
        "CERT": 628, "NAME": "TEST", "REPDTE": "2026-09-30", "ASSET": 1000,
        "DEP": 800, "LNLSNET": 500, "EQ": 100, "loan_to_deposit": 62.5,
        "equity_to_assets": 10.0, "ROA": 1.5, "ROE": 15.0, "RBCRWAJ": 15.0, "RBC1AAJ": 7.0,
    }]).to_parquet(tmp_path / "bank_quarterly_metrics.parquet")
    pd.DataFrame([{
        "CERT": 628, "NAME": "TEST", "REPDTE": "2026-09-30", "loan_to_deposit_change": None,
        "equity_to_assets_change": None, "ROA_change": None, "ROE_change": None,
        "RBCRWAJ_change": None, "RBC1AAJ_change": None,
    }]).to_parquet(tmp_path / "bank_trend.parquet")
    return open_readonly(tmp_path)


def test_select_returns_rows(con):
    df = run_query("SELECT NAME, loan_to_deposit FROM bank_quarterly_metrics", con)
    assert len(df) == 1
    assert df["loan_to_deposit"].iloc[0] == pytest.approx(62.5)


def test_unsafe_sql_never_reaches_engine(con):
    with pytest.raises(UnsafeSQLError):
        run_query("DROP VIEW bank_trend", con)
    # The view still works afterward.
    assert len(run_query("SELECT * FROM bank_trend", con)) == 1