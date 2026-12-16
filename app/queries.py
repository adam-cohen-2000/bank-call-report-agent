import datetime
import json
from pathlib import Path
import duckdb
import pandas as pd

# Display label -> column in bank_quarterly_metrics. Column names can't be
# bound as query parameters, so only these fixed values are ever put into SQL.
METRICS = {
    "Loan-to-deposit (%)": "loan_to_deposit",
    "Equity-to-assets (%)": "equity_to_assets",
    "ROA (%)": "ROA",
    "ROE (%)": "ROE",
    "Risk-based capital ratio (%)": "RBCRWAJ",
    "Tier 1 capital ratio (%)": "RBC1AAJ",
}


def _check_metric(metric_col: str) -> None:
    if metric_col not in METRICS.values():
        raise ValueError(f"unknown metric: {metric_col}")


def list_banks(con: duckdb.DuckDBPyConnection) -> list[str]:
    sql = "SELECT DISTINCT NAME FROM bank_quarterly_metrics ORDER BY NAME"
    return con.execute(sql).df()["NAME"].tolist()


def list_quarters(con: duckdb.DuckDBPyConnection) -> list[str]:
    sql = "SELECT DISTINCT REPDTE FROM bank_quarterly_metrics ORDER BY REPDTE"
    return con.execute(sql).df()["REPDTE"].astype(str).tolist()


def bank_trend(con: duckdb.DuckDBPyConnection, bank: str, metric_col: str) -> pd.DataFrame:
    """One bank's metric across all quarters, oldest first."""
    _check_metric(metric_col)
    sql = f"SELECT REPDTE, {metric_col} FROM bank_quarterly_metrics WHERE NAME = ? ORDER BY REPDTE"
    return con.execute(sql, [bank]).df()


def quarter_ranking(con: duckdb.DuckDBPyConnection, quarter: str, metric_col: str) -> pd.DataFrame:
    """All banks ranked by one metric for one quarter, highest first."""
    _check_metric(metric_col)
    sql = (
        f"SELECT NAME, {metric_col} FROM bank_quarterly_metrics "
        f"WHERE REPDTE = ? ORDER BY {metric_col} DESC NULLS LAST"
    )
    return con.execute(sql, [datetime.date.fromisoformat(quarter)]).df()

EVAL_RESULTS = Path("evals/results.json")

def load_eval_results(path: Path = EVAL_RESULTS) -> dict | None:
    """Return the latest eval run, or None if no run exists yet."""
    if not path.exists():
        return None
    return json.loads(path.read_text())