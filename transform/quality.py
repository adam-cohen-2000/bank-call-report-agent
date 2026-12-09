import pandas as pd

ASSET_TOLERANCE = 0.001  # 0.1%


def check_no_duplicate_keys(df: pd.DataFrame) -> list[str]:
    dupes = df[df["ID"].duplicated(keep=False)]["ID"].unique()
    return [f"duplicate bank-quarter keys: {list(dupes)}"] if len(dupes) else []


def check_required_fields(df: pd.DataFrame) -> list[str]:
    failures = []
    for col in ["ASSET", "DEP", "EQ"]:
        missing = df[df[col].isna()]["ID"].tolist()
        if missing:
            failures.append(f"{col} is null for: {missing}")
    return failures


def check_balance_sheet(df: pd.DataFrame) -> list[str]:
    """ASSET should approximately equal LIAB + EQ."""
    sub = df.dropna(subset=["ASSET", "LIAB", "EQ"])
    gap = (sub["ASSET"] - (sub["LIAB"] + sub["EQ"])).abs() / sub["ASSET"]
    bad = sub[gap > ASSET_TOLERANCE]["ID"].tolist()
    return [f"assets != liabilities + equity beyond tolerance: {bad}"] if bad else []


def check_ratio_ranges(df: pd.DataFrame) -> list[str]:
    """ROA and ROE in percent. Values outside these bounds usually mean a unit error."""
    failures = []
    for col, low, high in [("ROA", -20, 20), ("ROE", -100, 100)]:
        bad = df[(df[col] < low) | (df[col] > high)]["ID"].tolist()
        if bad:
            failures.append(f"{col} outside [{low}, {high}] for: {bad}")
    return failures


def run_checks(df: pd.DataFrame) -> list[str]:
    """Run every check and return all failure messages. Empty list means pass."""
    return (
        check_no_duplicate_keys(df)
        + check_required_fields(df)
        + check_balance_sheet(df)
        + check_ratio_ranges(df)
    )