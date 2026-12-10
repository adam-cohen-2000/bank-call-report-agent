import json
from unittest.mock import patch

from ingestion import fdic


def _row(cert=628, repdte="20260930"):
    return {"data": {"CERT": cert, "REPDTE": repdte, "ID": f"{cert}_{repdte}"}, "score": 0}


def test_write_bronze_writes_one_file_per_bank(tmp_path):
    paths = fdic.write_bronze("20260930", {"data": [_row(628), _row(3510)]}, root=tmp_path)

    assert tmp_path / "report_date=2026-09-30" / "cert=628.json" in paths
    saved = tmp_path / "report_date=2026-09-30" / "cert=3510.json"
    assert json.loads(saved.read_text()) == _row(3510)


def test_run_ingestion_skips_quarter_when_all_banks_present(tmp_path):
    fdic.write_bronze("20260930", {"data": [_row(628)]}, root=tmp_path)

    with patch.object(fdic, "fetch_quarter_raw") as fetch:
        written = fdic.run_ingestion(["20260930"], [628], root=tmp_path)

    fetch.assert_not_called()
    assert written == []


def test_run_ingestion_fetches_only_missing_banks(tmp_path):
    fdic.write_bronze("20260930", {"data": [_row(628)]}, root=tmp_path)

    with patch.object(fdic, "fetch_quarter_raw", return_value={"data": [_row(3510)]}) as fetch:
        written = fdic.run_ingestion(["20260930"], [628, 3510], root=tmp_path)

    fetch.assert_called_once_with("20260930", [3510])
    assert len(written) == 1


def test_run_ingestion_fetches_missing_quarter(tmp_path):
    with patch.object(fdic, "fetch_quarter_raw", return_value={"data": [_row(628)]}) as fetch:
        written = fdic.run_ingestion(["20260930"], [628], root=tmp_path)

    fetch.assert_called_once_with("20260930", [628])
    assert len(written) == 1