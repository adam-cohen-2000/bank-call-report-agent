import os
import time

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


if __name__ == "__main__":
    profile = get_institution(628)  # replace with a CERT you looked up
    for key in sorted(profile):
        print(f"{key}: {profile[key]}")