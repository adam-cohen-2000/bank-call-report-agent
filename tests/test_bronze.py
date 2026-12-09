import json
from unittest.mock import patch

from ingestion import fdic


def test_write_bronze_writes_raw_json(tmp_path):
    raw = {"data": [{"data": {"CERT": 628}}]}
    path = fdic.write_bronze("20260930", raw, root=tmp_path)

    assert path == tmp_path / "report_date=2026-09-30" / "financials.json"
    assert json.loads(path.read_text()) == raw


def test_run_ingestion_skips_existing_quarter(tmp_path):
    raw = {"data": []}
    fdic.write_bronze("20260930", raw, root=tmp_path)

    with patch.object(fdic, "fetch_quarter_raw") as fetch:
        written = fdic.run_ingestion(["20260930"], [628], root=tmp_path)

    fetch.assert_not_called()
    assert written == []


def test_run_ingestion_fetches_missing_quarter(tmp_path):
    raw = {"data": []}
    with patch.object(fdic, "fetch_quarter_raw", return_value=raw) as fetch:
        written = fdic.run_ingestion(["20260930"], [628], root=tmp_path)

    fetch.assert_called_once_with("20260930", [628])
    assert len(written) == 1
    assert written[0].exists()