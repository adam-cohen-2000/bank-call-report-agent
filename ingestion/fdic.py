import requests

BASE_URL = "https://banks.data.fdic.gov/api"
HEADERS = {"User-Agent": "Adam Cohen REDACTED"}

def get_institution(cert: int) -> dict:
    """Return the profile record for one FDIC-insured institution."""
    params = {"filters": f"CERT:{cert}", "limit": 1}
    resp = requests.get(f"{BASE_URL}/institutions", params=params, headers=HEADERS, timeout=30)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("data"):
        raise ValueError(f"No institution found for CERT {cert}")
    return data["data"][0]["data"]

if __name__ == "__main__":
    profile = get_institution(628)  # replace with a CERT you looked up
    for key in sorted(profile):
        print(f"{key}: {profile[key]}")