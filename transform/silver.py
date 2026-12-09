import json
from pathlib import Path

import pandas as pd

from ingestion.fdic import FINANCIAL_FIELDS
from transform.quality import run_checks

BRONZE_DIR = Path("data/bronze")
SILVER_DIR = Path("data/silver")

# Fields that must be cast to numbers. Everything else stays as text or date.
NUMERIC_FIELDS = [
    "ASSET", "DEP", "DEPDOM", "DEPFOR", "EQ", "LIAB", "LNLSNET",
    "NETINC", "NETINCQ", "ROA", "ROE", "LNLSDEPR",
    "RBCRWAJ", "RBC1AAJ", "IDT1CER",
]


def load_bronze(root: Path = BRONZE_DIR) -> pd.DataFrame:
    """Flatten every bronze financials.json into one DataFrame of raw records."""
    records = []
    for path in sorted(root.glob("report_date=*/financials.json")):
        raw = json.loads(path.read_text())
        records.extend(row["data"] for row in raw.get("data", []))
    return pd.DataFrame(records)


def to_silver(df: pd.DataFrame) -> pd.DataFrame:
    """Select the fields we keep, cast types, and drop exact duplicates."""
    out = df[FINANCIAL_FIELDS].copy()
    out["REPDTE"] = pd.to_datetime(out["REPDTE"].astype(str), format="%Y%m%d").dt.date
    out["CERT"] = out["CERT"].astype("int64")
    for col in NUMERIC_FIELDS:
        out[col] = pd.to_numeric(out[col], errors="coerce")
    out["ASSET"] = out["ASSET"].astype("Int64")
    return out.drop_duplicates(subset=["ID"]).reset_index(drop=True)


def write_silver(df: pd.DataFrame, root: Path = SILVER_DIR) -> Path:
    """Run the quality checks, then write silver as parquet. Fails the run on any violation."""
    failures = run_checks(df)
    if failures:
        raise ValueError("Silver quality checks failed:\n" + "\n".join(failures))
    root.mkdir(parents=True, exist_ok=True)
    out_path = root / "financials.parquet"
    df.to_parquet(out_path, index=False)
    return out_path


if __name__ == "__main__":
    silver = to_silver(load_bronze())
    path = write_silver(silver)
    print(f"wrote {len(silver)} rows to {path}")