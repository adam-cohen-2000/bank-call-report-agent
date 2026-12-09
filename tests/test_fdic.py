from unittest.mock import patch

import pytest

from ingestion import fdic


def _sample_row(cert=628, repdte="20260930"):
    return {
        "data": {
            "ID": f"{cert}_{repdte}", "CERT": cert, "NAME": "TEST BANK",
            "REPDTE": repdte, "RSSDID": 1, "STALP": "OH", "CITY": "COLUMBUS",
            "ASSET": 4174631000, "DEP": 2901316000, "DEPDOM": 2285468000,
            "DEPFOR": 615848000, "EQ": 331583000, "LIAB": 3843018000,
            "LNLSNET": 1582013000, "NETINC": 44485000, "NETINCQ": 13150000,
            "ROA": 1.48, "ROE": 17.64, "LNLSDEPR": 54.53,
            "RBCRWAJ": 15.37, "RBC1AAJ": 7.24, "IDT1CER": 14.19,
        },
        "score": 0,
    }


def test_fetch_quarter_returns_typed_dataframe():
    response = {"data": [_sample_row(628), _sample_row(3510)]}
    with patch.object(fdic, "_get", return_value=response):
        df = fdic.fetch_quarter("20260930", [628, 3510])

    assert len(df) == 2
    assert list(df.columns) == fdic.FINANCIAL_FIELDS
    assert str(df["REPDTE"].iloc[0]) == "2026-09-30"
    assert str(df["ASSET"].dtype) == "Int64"


def test_fetch_quarter_raises_on_missing_bank():
    response = {"data": [_sample_row(628)]}
    with patch.object(fdic, "_get", return_value=response):
        with pytest.raises(ValueError, match="3510"):
            fdic.fetch_quarter("20260930", [628, 3510])