import json

import pandas as pd
import pytest

from ingestion.fdic import FINANCIAL_FIELDS
from transform import silver


def _raw_record(cert=628, repdte="20260930"):
    rec = {field: None for field in FINANCIAL_FIELDS}
    rec.update({
        "ID": f"{cert}_{repdte}", "CERT": cert, "NAME": "TEST BANK", "REPDTE": repdte,
        "RSSDID": 1, "STALP": "OH", "CITY": "COLUMBUS",
        "ASSET": 1000, "DEP": 800, "DEPDOM": 700, "DEPFOR": 100, "EQ": 100, "LIAB": 900,
        "LNLSNET": 500, "NETINC": 15, "NETINCQ": 4, "ROA": 1.5, "ROE": 15.0,
        "LNLSDEPR": 62.5, "RBCRWAJ": 15.0, "RBC1AAJ": 7.0, "IDT1CER": 14.0,
    })
    return {"data": rec, "score": 0}


def test_load_bronze_flattens_files(tmp_path):
    for repdte in ["20260331", "20260630"]:
        d = tmp_path / f"report_date={repdte[:4]}-{repdte[4:6]}-{repdte[6:]}"
        d.mkdir()
        (d / "financials.json").write_text(json.dumps({"data": [_raw_record(repdte=repdte)]}))

    df = silver.load_bronze(tmp_path)
    assert len(df) == 2


def test_to_silver_types_and_keys():
    raw = pd.DataFrame([_raw_record()["data"]])
    out = silver.to_silver(raw)
    assert str(out["REPDTE"].iloc[0]) == "2026-09-30"
    assert str(out["ASSET"].dtype) == "Int64"
    assert out["ID"].is_unique


def test_to_silver_drops_duplicates():
    raw = pd.DataFrame([_raw_record()["data"], _raw_record()["data"]])
    assert len(silver.to_silver(raw)) == 1


def test_write_silver_fails_on_bad_data(tmp_path):
    bad = pd.DataFrame([{**_raw_record()["data"], "ASSET": 1000, "LIAB": 1, "EQ": 1}])
    with pytest.raises(ValueError, match="quality checks failed"):
        silver.write_silver(silver.to_silver(bad), root=tmp_path)


def test_write_silver_writes_good_data(tmp_path):
    good = silver.to_silver(pd.DataFrame([_raw_record()["data"]]))
    path = silver.write_silver(good, root=tmp_path)
    assert path.exists()
    assert len(pd.read_parquet(path)) == 1