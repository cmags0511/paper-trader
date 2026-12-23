"""
Earnings-event research (fake money, past prices only): does a stock keep moving for days
after a big reaction to its earnings report?  (Often called post-earnings drift.)

Data: earnings release times come from SEC EDGAR (8-K filings with Item 2.02, time-stamped to
the second, free). Daily prices come from Alpaca (free plan). A trade is judged by its return
relative to SPY over the same days, so a rising market does not make it look better.

Rules tested: after a release, the reaction day is the first session that can react to it.
If the reaction-day gap (open vs previous close) is at least X% and the day closes in the same
direction, buy (gap up) or short (gap down) at that day's close and hold for H trading days.
Costs: 0.05% per side. No borrowing fee is charged on shorts (so shorts look a bit better than real).

Honest limits: uses today's S&P 500 members (survivors), many variants are tried, and trades on the
same day are not independent. Results are shown by year; only variants that work in most years matter.

    python research_events.py
"""
import json
import os
import sys
import time
from datetime import datetime

import numpy as np
import pandas as pd
import requests

import alpaca_data as ad
import sp500_picker as sp

UA = {"User-Agent": "Mozilla/5.0 (paper-trader research project) research@example.com", "Accept-Encoding": "gzip, deflate"}
START = "2018-12-01"
COST = 0.0005
HOLDS = (1, 5, 10, 20, 40)
GAPS = (0.02, 0.04, 0.06)


def sec_get(url):
    for attempt in range(4):
        r = requests.get(url, headers=UA, timeout=30)
        if r.status_code != 200 and attempt == 0:
            print("SEC status", r.status_code, url[:70], r.text[:120].replace("\n", " "), flush=True)
        if r.status_code == 200:
            time.sleep(0.12)
            return r.json()
        if r.status_code in (429, 403):
            time.sleep(5 * (attempt + 1))
            continue
        return None
    return None


def earnings_times(cik):
    """List of release timestamps (New York time) from 8-K Item 2.02 filings."""
    js = sec_get(f"https://data.sec.gov/submissions/CIK{int(cik):010d}.json")
    if not js:
        return []
    blocks = [js["filings"]["recent"]]
    oldest = min(blocks[0]["filingDate"]) if blocks[0]["filingDate"] else "9999"
    if oldest > "2019-03-01":
        for f in js["filings"].get("files", []):
            if f.get("filingTo", "0") >= "2018-12-01":
                extra = sec_get("https://data.sec.gov/submissions/" + f["name"])
                if extra:
                    blocks.append(extra)
    out = []
    for b in blocks:
        for form, items, acc in zip(b["form"], b["items"], b["acceptanceDateTime"]):
            if form == "8-K" and "2.02" in str(items).split(","):
                out.append(pd.Timestamp(acc).tz_convert("America/New_York"))
    return sorted(set(out))


def reaction_day(ts, days):
    """First trading session that can react to a release made at `ts` (None if during the session)."""
    d = pd.Timestamp(ts.date())
    t = ts.time()
    if t < pd.Timestamp("09:30").time():
        cand = d
    elif t >= pd.Timestamp("16:00").time():
        cand = d + pd.Timedelta(days=1)
    else:
        return None
    i = days.searchsorted(cand)
    return int(i) if i < len(days) else None


def main():
    if not ad.have_keys():
        raise SystemExit("No Alpaca keys in the environment.")
    tickers = sp.get_sp500()
    cmap = {k.upper(): v["cik_str"] for k, v in (sec_get("https://www.sec.gov/files/company_tickers.json") or {}).items()
            for k in [v["ticker"]]}
    print("SEC ticker map:", len(cmap))
    # prices
    px = {}
    for i in range(0, len(tickers) + 1, 50):
        grp = tickers[i:i + 50] + (["SPY"] if i == 0 else [])
        if grp:
            for t, d in ad.get_bars(grp, "1Day", START + "T00:00:00Z", rth_only=False).items():
                d.index = pd.to_datetime(d.index.date)
                px[t] = d
    spy = px["SPY"]
    days = spy.index
    print(f"prices for {len(px)} symbols, {days[0].date()} to {days[-1].date()}")
    spy_open, spy_close = spy["Open"].values, spy["Close"].values
    events = []
    for n, t in enumerate(tickers):
        cik = cmap.get(t.upper()) or cmap.get(t.replace("-", ".").upper())
        if cik is None or t not in px:
            continue
        d = px[t].reindex(days)
        O, C, V = d["Open"].values, d["Close"].values, d["Volume"].values
        times = earnings_times(cik)
        for ts in times:
            i = reaction_day(ts, days)
            if i is None or i < 25 or i + max(HOLDS) + 1 >= len(days):
                continue
            if np.isnan(O[i]) or np.isnan(C[i - 1]) or np.isnan(C[i]):
                continue
            rv = V[i] / np.nanmean(V[i - 20:i]) if np.nanmean(V[i - 20:i]) > 0 else np.nan
            row = dict(t=t, day=days[i], gap=O[i] / C[i - 1] - 1, dayret=C[i] / O[i] - 1, rv=float(rv))
            for h in HOLDS:
                if i + h < len(days) and not np.isnan(C[i + h]):
                    row[f"abn{h}"] = (C[i + h] / C[i] - 1) - (spy_close[i + h] / spy_close[i] - 1)
                    row[f"abn_open{h}"] = (C[i + h] / O[i + 1] - 1) - (spy_close[i + h] / spy_open[i + 1] - 1) if i + 1 < len(days) and not np.isnan(O[i + 1]) else np.nan
            events.append(row)
        if n % 50 == 0:
            print(f"  {n}/{len(tickers)} stocks, {len(events)} events so far", flush=True)
    ev = pd.DataFrame(events)
    print(f"{len(ev)} earnings reactions for {ev['t'].nunique()} stocks, {ev['day'].min().date()} to {ev['day'].max().date()}")
    print(ev.groupby(ev["day"].dt.year).size().to_dict())
    res = {"events": len(ev), "variants": {}}
    for gap in GAPS:
        for h in HOLDS:
            col = f"abn{h}"
            up = ev[(ev["gap"] >= gap) & (ev["dayret"] > 0)][col].dropna() - 2 * COST
            dn = -(ev[(ev["gap"] <= -gap) & (ev["dayret"] < 0)][col].dropna()) - 2 * COST
            for name, s, sel in (("long after gap up", up, (ev["gap"] >= gap) & (ev["dayret"] > 0)),
                                 ("short after gap down", dn, (ev["gap"] <= -gap) & (ev["dayret"] < 0))):
                if len(s) < 30:
                    continue
                years = {}
                sub = ev.loc[s.index]
                for y, g in s.groupby(sub["day"].dt.year):
                    years[str(y)] = round(float(g.mean()) * 1e4, 0)
                res["variants"][f"{name} gap>={gap:.0%} hold {h}d"] = {
                    "trades": int(len(s)), "avg_net_bps": round(float(s.mean()) * 1e4, 1),
                    "t_stat": round(float(s.mean() / s.std() * np.sqrt(len(s))), 2),
                    "hit": round(float((s > 0).mean()), 2), "by_year_bps": years}
                v = res["variants"][f"{name} gap>={gap:.0%} hold {h}d"]
                print(f"{name:22s} gap>={gap:.0%} hold {h:2d}d  n={v['trades']:5d} avg {v['avg_net_bps']:7.1f}bps t={v['t_stat']:5.2f} hit {v['hit']:.0%}  years {v['by_year_bps']}")
    json.dump(res, open("research_events.json", "w"), indent=1)


if __name__ == "__main__":
    main()
