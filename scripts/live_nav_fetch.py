"""Fetch live NAV history from mfapi.in and store raw CSVs in data/raw/live/.

Run:  python scripts/live_nav_fetch.py            (default 6 schemes)
      python scripts/live_nav_fetch.py 125497     (any scheme code)
"""
import sys
import time

import pandas as pd
import requests

from config import RAW

DEFAULT = {"125497": "HDFC Top 100", "119551": "SBI Bluechip", "120503": "ICICI Bluechip",
           "118632": "Nippon Large Cap", "119092": "Axis Bluechip", "120841": "Kotak Bluechip"}


def fetch(code):
    r = requests.get(f"https://api.mfapi.in/mf/{code}", timeout=30)
    r.raise_for_status()
    js = r.json()
    df = pd.DataFrame(js["data"])
    df["date"] = pd.to_datetime(df["date"], format="%d-%m-%Y")
    df["nav"] = pd.to_numeric(df["nav"], errors="coerce")
    df = df.dropna().sort_values("date")
    df.insert(0, "amfi_code", code)
    df.insert(1, "scheme_name", js["meta"].get("scheme_name", ""))
    return df


def main(codes):
    for code in codes:
        try:
            df = fetch(code)
            path = RAW / "live" / f"live_nav_{code}.csv"
            df.to_csv(path, index=False)
            print(f"OK   {code}: {len(df)} rows -> {path.name}")
        except Exception as exc:  # network / bad code: keep going
            print(f"FAIL {code}: {exc}")
        time.sleep(1)


if __name__ == "__main__":
    main(sys.argv[1:] or list(DEFAULT))
