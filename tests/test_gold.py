import pandas as pd
import pytest

from transform import gold


def _silver_row(cert=628, repdte="2026-09-30", asset=1000, dep=800, lnls=500, eq=100, roa=1.5, roe=15.0):
    return {
        "CERT": cert, "NAME": "TEST BANK", "REPDTE": repdte,
        "ASSET": asset, "DEP": dep, "LNLSNET": lnls, "EQ": eq,
        "ROA": roa, "ROE": roe, "RBCRWAJ": 15.0, "RBC1AAJ": 7.0,
    }


def test_loan_to_deposit_is_computed():
    silver = pd.DataFrame([_silver_row(dep=800, lnls=400)])
    out = gold.bank_quarterly_metrics(silver)
    assert out["loan_to_deposit"].iloc[0] == pytest.approx(50.0)


def test_equity_to_assets_is_computed():
    silver = pd.DataFrame([_silver_row(asset=1000, eq=80)])
    out = gold.bank_quarterly_metrics(silver)
    assert out["equity_to_assets"].iloc[0] == pytest.approx(8.0)


def test_fdic_ratios_are_carried_through():
    silver = pd.DataFrame([_silver_row(roa=1.23, roe=14.5)])
    out = gold.bank_quarterly_metrics(silver)
    assert out["ROA"].iloc[0] == pytest.approx(1.23)
    assert out["ROE"].iloc[0] == pytest.approx(14.5)


def test_metrics_sorted_by_bank_then_quarter():
    silver = pd.DataFrame([
        _silver_row(cert=628, repdte="2026-06-30"),
        _silver_row(cert=628, repdte="2026-03-31"),
        _silver_row(cert=3510, repdte="2026-03-31"),
    ])
    out = gold.bank_quarterly_metrics(silver)
    assert list(zip(out["CERT"], out["REPDTE"].astype(str))) == [
        (628, "2026-03-31"), (628, "2026-06-30"), (3510, "2026-03-31"),
    ]


def test_trend_is_difference_within_bank():
    silver = pd.DataFrame([
        _silver_row(cert=628, repdte="2026-03-31", roa=1.0),
        _silver_row(cert=628, repdte="2026-06-30", roa=1.5),
    ])
    metrics = gold.bank_quarterly_metrics(silver)
    trend = gold.bank_trend(metrics)
    assert pd.isna(trend["ROA_change"].iloc[0])
    assert trend["ROA_change"].iloc[1] == pytest.approx(0.5)


def test_trend_does_not_cross_banks():
    silver = pd.DataFrame([
        _silver_row(cert=628, repdte="2026-03-31", roa=1.0),
        _silver_row(cert=3510, repdte="2026-06-30", roa=9.0),
    ])
    metrics = gold.bank_quarterly_metrics(silver)
    trend = gold.bank_trend(metrics)
    assert trend["ROA_change"].isna().all()


def test_write_gold_creates_both_files(tmp_path):
    silver = pd.DataFrame([_silver_row()])
    metrics = gold.bank_quarterly_metrics(silver)
    trend = gold.bank_trend(metrics)
    paths = gold.write_gold(metrics, trend, root=tmp_path)
    assert all(p.exists() for p in paths)
    assert len(pd.read_parquet(paths[0])) == 1