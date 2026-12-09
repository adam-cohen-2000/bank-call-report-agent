import pandas as pd

from transform import quality


def _row(id_="628_20260930", asset=1000, liab=900, eq=100, roa=1.5, roe=15.0):
    return {"ID": id_, "ASSET": asset, "DEP": 800, "LIAB": liab, "EQ": eq, "ROA": roa, "ROE": roe}


def test_duplicate_keys_fail():
    df = pd.DataFrame([_row(), _row()])
    assert quality.check_no_duplicate_keys(df)


def test_unique_keys_pass():
    df = pd.DataFrame([_row("a"), _row("b")])
    assert quality.check_no_duplicate_keys(df) == []


def test_null_required_field_fails():
    df = pd.DataFrame([_row(), {**_row("b"), "DEP": None}])
    assert quality.check_required_fields(df)


def test_balance_sheet_passes_when_it_balances():
    df = pd.DataFrame([_row(asset=1000, liab=900, eq=100)])
    assert quality.check_balance_sheet(df) == []


def test_balance_sheet_fails_when_off():
    df = pd.DataFrame([_row(asset=1000, liab=500, eq=100)])
    assert quality.check_balance_sheet(df)


def test_ratio_out_of_range_fails():
    df = pd.DataFrame([_row(roe=5000)])
    assert quality.check_ratio_ranges(df)


def test_ratio_in_range_passes():
    df = pd.DataFrame([_row(roa=1.2, roe=14.0)])
    assert quality.check_ratio_ranges(df) == []


def test_run_checks_aggregates_failures():
    df = pd.DataFrame([_row(), _row(), _row(roe=5000)])
    assert len(quality.run_checks(df)) >= 2