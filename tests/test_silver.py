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
        "LNLSNET": 500, "NETINC": 15, "ROA": 1.5, "ROE": 15.0,
        "LNLSDEPR": 62.5, "RBCRWAJ": 15.0, "RBC1AAJ": 7.0, "IDT1CER": 14.0,
    })
    return {"data": rec, "score": 0}

def test_load_bronze_flattens_files(tmp_path):
    for repdte in ["20260331", "20260630"]:
        d = tmp_path / f"report_date={repdte[:4]}-{repdte[4:6]}-{repdte[6:]}"
        d.mkdir()
        (d / "cert=628.json").write_text(json.dumps(_raw_record(repdte=repdte)))

    df = silver.load_bronze(tmp_path)
    assert len(df) == 2