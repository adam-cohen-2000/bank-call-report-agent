from pathlib import Path

import pandas as pd

SILVER_PATH = Path("data/silver/financials.parquet")
GOLD_DIR = Path("data/gold")

METRIC_COLS = ["loan_to_deposit", "equity_to_assets", "ROA", "ROE", "RBCRWAJ", "RBC1AAJ"]


def load_silver(path: Path = SILVER_PATH) -> pd.DataFrame:
    return pd.read_parquet(path)


def bank_quarterly_metrics(silver: pd.DataFrame) -> pd.DataFrame:
    """One row per bank per quarter with ratios computed from balance sheet fields."""
    out = pd.DataFrame({
        "CERT": silver["CERT"],
        "NAME": silver["NAME"],
        "REPDTE": silver["REPDTE"],
        "ASSET": silver["ASSET"],
        "DEP": silver["DEP"],
        "LNLSNET": silver["LNLSNET"],
        "EQ": silver["EQ"],
    })
    # Ratios computed from raw fields, not copied from FDIC, so the math is ours.
    out["loan_to_deposit"] = out["LNLSNET"] / out["DEP"] * 100
    out["equity_to_assets"] = out["EQ"] / out["ASSET"] * 100
    # Ratios FDIC already computes are carried through as-is.
    out["ROA"] = silver["ROA"]
    out["ROE"] = silver["ROE"]
    out["RBCRWAJ"] = silver["RBCRWAJ"]
    out["RBC1AAJ"] = silver["RBC1AAJ"]
    return out.sort_values(["CERT", "REPDTE"]).reset_index(drop=True)


def bank_trend(metrics: pd.DataFrame) -> pd.DataFrame:
    """Quarter-over-quarter change in each metric, per bank."""
    out = metrics[["CERT", "NAME", "REPDTE"]].copy()
    grouped = metrics.groupby("CERT")[METRIC_COLS]
    for col in METRIC_COLS:
        out[f"{col}_change"] = grouped[col].diff()
    return out.reset_index(drop=True)


def write_gold(metrics: pd.DataFrame, trend: pd.DataFrame, root: Path = GOLD_DIR) -> list[Path]:
    root.mkdir(parents=True, exist_ok=True)
    paths = [root / "bank_quarterly_metrics.parquet", root / "bank_trend.parquet"]
    metrics.to_parquet(paths[0], index=False)
    trend.to_parquet(paths[1], index=False)
    return paths


if __name__ == "__main__":
    silver = load_silver()
    metrics = bank_quarterly_metrics(silver)
    trend = bank_trend(metrics)
    for path in write_gold(metrics, trend):
        print(f"wrote {path}")