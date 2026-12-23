"""
Alpaca market-data helper (historical bars, free plan). Keys come from the environment
(GitHub secrets APCA_API_KEY_ID and APCA_API_SECRET_KEY); they are never printed or saved.

Free-plan rule: bars newer than 15 minutes cannot be requested, so `end` defaults to 20 minutes ago.
"""
import os
import time
from datetime import datetime, timedelta, timezone

import pandas as pd
import requests

URL = "https://data.alpaca.markets/v2/stocks/bars"


def have_keys():
    return bool(os.environ.get("APCA_API_KEY_ID") and os.environ.get("APCA_API_SECRET_KEY"))


def _headers():
    return {"APCA-API-KEY-ID": os.environ["APCA_API_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["APCA_API_SECRET_KEY"]}


def get_bars(symbols, timeframe, start, end=None, feed="sip", adjustment="split", rth_only=True, pause=0.35):
    """{symbol: DataFrame(Open, High, Low, Close, Volume)} indexed by New York time."""
    back = {s.replace("-", "."): s for s in symbols}          # Alpaca writes BRK.B where Yahoo writes BRK-B
    symbols = list(back)
    end = end or (datetime.now(timezone.utc) - timedelta(minutes=20)).strftime("%Y-%m-%dT%H:%M:%SZ")
    params = {"symbols": ",".join(symbols), "timeframe": timeframe, "start": start, "end": end,
              "limit": 10000, "adjustment": adjustment, "feed": feed, "sort": "asc"}
    rows = {s: [] for s in symbols}
    token = None
    while True:
        p = dict(params)
        if token:
            p["page_token"] = token
        for attempt in range(6):
            r = requests.get(URL, headers=_headers(), params=p, timeout=60)
            if r.status_code == 429:
                time.sleep(10 * (attempt + 1))
                continue
            break
        if r.status_code != 200:
            raise RuntimeError(f"Alpaca error {r.status_code}: {r.text[:300]}")
        js = r.json()
        for s, bars in (js.get("bars") or {}).items():
            rows[s].extend(bars)
        token = js.get("next_page_token")
        time.sleep(pause)
        if not token:
            break
    out = {}
    for s, b in rows.items():
        if not b:
            continue
        d = pd.DataFrame(b)
        d.index = pd.to_datetime(d["t"], utc=True).dt.tz_convert("America/New_York")
        d = d.rename(columns={"o": "Open", "h": "High", "l": "Low", "c": "Close", "v": "Volume"})[["Open", "High", "Low", "Close", "Volume"]]
        if rth_only and timeframe != "1Day":
            d = d[(d.index.time >= pd.Timestamp("09:30").time()) & (d.index.time < pd.Timestamp("16:00").time())]
        out[s] = d.astype("float32") if timeframe != "1Day" else d
    return {back[k]: v for k, v in out.items()}
