import os
import time
import pandas as pd
import requests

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
    "NETINC", "NETINCQ", "ROA", "ROE", "LNLSDEPR",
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

if __name__ == "__main__":
    profile = get_institution(628)  # replace with a CERT you looked up
    for key in sorted(profile):
        print(f"{key}: {profile[key]}")