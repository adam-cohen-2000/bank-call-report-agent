import json
from pathlib import Path

from ingestion.fdic import FINANCIAL_FIELDS

FIXTURE = Path(__file__).parent / "fixtures" / "financials_628_20260930.json"


def test_financial_fields_exist_in_real_response():
    record = json.loads(FIXTURE.read_text())["data"][0]["data"]
    missing = [f for f in FINANCIAL_FIELDS if f not in record]
    assert missing == [], f"fields not in FDIC response: {missing}"