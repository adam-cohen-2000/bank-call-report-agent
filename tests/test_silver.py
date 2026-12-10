import json

import pandas as pd
import pytest

from ingestion.fdic import FINANCIAL_FIELDS
from transform import silver


def test_load_bronze_flattens_files(tmp_path):
    for repdte in ["20260331", "20260630"]:
        d = tmp_path / f"report_date={repdte[:4]}-{repdte[4:6]}-{repdte[6:]}"
        d.mkdir()
        (d / "cert=628.json").write_text(json.dumps(_raw_record(repdte=repdte)))

    df = silver.load_bronze(tmp_path)
    assert len(df) == 2