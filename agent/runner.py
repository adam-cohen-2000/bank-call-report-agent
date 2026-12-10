from pathlib import Path

import duckdb
import pandas as pd

from agent.guardrails import validate_sql

GOLD_DIR = Path("data/gold")
TABLES = ["bank_quarterly_metrics", "bank_trend"]


def open_readonly(gold_dir: Path = GOLD_DIR) -> duckdb.DuckDBPyConnection:
    """In-memory DuckDB with the gold tables as views over parquet files.

    Nothing here is writable: the tables are views, and run_query only
    accepts validated SELECTs. The connection itself is not read-only.
    """
    con = duckdb.connect(database=":memory:", read_only=False)
    for name in TABLES:
        path = (gold_dir / f"{name}.parquet").as_posix()
        con.execute(f"CREATE VIEW {name} AS SELECT * FROM read_parquet('{path}')")
    return con


def run_query(sql: str, con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Validate, then execute. Only SELECTs reach the engine."""
    safe_sql = validate_sql(sql)
    return con.execute(safe_sql).df()