import os
import time
import pandas as pd
import requests
import json
from pathlib import Path

BASE_URL = "https://banks.data.fdic.gov/api"
USER_AGENT = os.getenv("FDIC_USER_AGENT", "bank-call-report-agent")
HEADERS = {"User-Agent": USER_AGENT}


def _get(path: str, params: dict, retries: int = 3) -> dict:
    """GET from the FDIC API with retries on request failures."""
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(f"{BASE_URL}/{path}", params=params, headers=HEADERS, timeout=30)
            resp.raise_for_status()
            return resp.json()
        except requests.RequestException:
            if attempt == retries:
                raise
            time.sleep(2 ** attempt)


def get_institution(cert: int) -> dict:
    """Return the profile record for one FDIC-insured institution."""
    data = _get("institutions", {"filters": f"CERT:{cert}", "limit": 1})
    if not data.get("data"):
        raise ValueError(f"No institution found for CERT {cert}")
    return data["data"][0]["data"]

# Fields kept for silver/gold. Everything else in the record is dropped here
# so bronze stays raw but the rest of the pipeline sees a stable schema.
FINANCIAL_FIELDS = [
    "ID", "CERT", "NAME", "REPDTE", "RSSDID", "STALP", "CITY",
    "ASSET", "DEP", "DEPDOM", "DEPFOR", "EQ", "LIAB", "LNLSNET",
    "NETINC", "ROA", "ROE", "LNLSDEPR",
    "RBCRWAJ", "RBC1AAJ", "IDT1CER",
]


def fetch_quarter(report_date: str, certs: list[int]) -> pd.DataFrame:
    """Fetch Call Report financials for many banks in one quarter.

    report_date: 'YYYYMMDD', e.g. '20260930'
    certs: FDIC certificate numbers, e.g. [628, 3510]
    """
    cert_filter = " OR ".join(f"CERT:{c}" for c in certs)
    filters = f"({cert_filter}) AND REPDTE:{report_date}"
    data = _get("financials", {"filters": filters, "limit": len(certs)})

    records = [row["data"] for row in data.get("data", [])]
    found = {r["CERT"] for r in records}
    missing = set(certs) - found
    if missing:
        raise ValueError(f"No financials for CERTs {sorted(missing)} at {report_date}")

    df = pd.DataFrame(records)[FINANCIAL_FIELDS]
    df["REPDTE"] = pd.to_datetime(df["REPDTE"], format="%Y%m%d").dt.date
    df["ASSET"] = df["ASSET"].astype("Int64")
    return df

BRONZE_DIR = Path("data/bronze")


def fetch_quarter_raw(report_date: str, certs: list[int]) -> dict:
    """Return the unmodified API response for one quarter."""
    cert_filter = " OR ".join(f"CERT:{c}" for c in certs)
    filters = f"({cert_filter}) AND REPDTE:{report_date}"
    return _get("financials", {"filters": filters, "limit": len(certs)})


def _cert_path(report_date: str, cert: int, root: Path = BRONZE_DIR) -> Path:
    iso_date = f"{report_date[:4]}-{report_date[4:6]}-{report_date[6:]}"
    return root / f"report_date={iso_date}" / f"cert={cert}.json"


def write_bronze(report_date: str, raw: dict, root: Path = BRONZE_DIR) -> list[Path]:
    """Write each bank's raw record unchanged to report_date=YYYY-MM-DD/cert=N.json."""
    paths = []
    for row in raw.get("data", []):
        path = _cert_path(report_date, row["data"]["CERT"], root)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(row, indent=2))
        paths.append(path)
    return paths


def is_loaded(report_date: str, cert: int, root: Path = BRONZE_DIR) -> bool:
    return _cert_path(report_date, cert, root).exists()


def run_ingestion(quarters: list[str], certs: list[int], root: Path = BRONZE_DIR) -> list[Path]:
    """Load each quarter, fetching only the banks not yet on disk."""
    written = []
    for report_date in quarters:
        missing = [c for c in certs if not is_loaded(report_date, c, root)]
        if not missing:
            print(f"skip {report_date}: all banks already in bronze")
            continue
        raw = fetch_quarter_raw(report_date, missing)
        written.extend(write_bronze(report_date, raw, root))
        print(f"wrote {report_date}: {len(raw.get('data', []))} of {len(missing)} missing banks")
    return written

if __name__ == "__main__":
    QUARTERS = ["20250331", "20250630", "20250930", "20251231", "20260331", "20260630", "20260930"]
    CERTS = [628, 3510, 3511, 6548, 6384, 9846, 57957, 6672]
    run_ingestion(QUARTERS, CERTS)