"""
Congress-trade research (fake money, past prices only), House of Representatives.

Question: if you could only act when a member's stock purchase became PUBLIC (their filing date),
do those stocks beat the S&P 500 over the next 1 to 6 months?

Data: the House Clerk's official yearly filing index (FD.xml) and each member's Periodic Transaction
Report PDF (free). Prices: Alpaca daily bars. Entry is the close of the first trading day after the
filing date. Result = stock return minus SPY return over the same days, minus 0.05% per side.
A stock re-enters only 20 trading days after its last signal.

Also shown: the same purchases measured from the (unknowable) trade date, to show what the delay costs.

    python research_congress.py            (env CONGRESS_LIMIT=40 reads only 40 filings, for a trial)
"""
import io
import json
import os
import re
import time
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import pdfplumber
import requests

import alpaca_data as ad

UA = {"User-Agent": "Mozilla/5.0 (paper-trader research project) research@example.com"}
YEARS = range(2019, 2027)
COST = 0.0005
HOLDS = (20, 60, 120)
BUDGET = 70 * 60
T0 = time.time()
ROW = re.compile(r"\(([A-Z][A-Z0-9.\-]{0,5})\)\s*(?:\[([A-Z]{2})\])?(.{0,260}?)\b(P|S|E)(?:\s*\(partial\))?\s+(\d{2}/\d{2}/\d{4})\s+(\d{2}/\d{2}/\d{4})\s+\$([\d,]+)\s*-?\s*\$?([\d,]*)", re.S)


def get(url, tries=3):
    for k in range(tries):
        try:
            r = requests.get(url, headers=UA, timeout=60)
            if r.status_code == 200:
                return r
            if r.status_code == 404:
                return None
        except Exception:
            pass
        time.sleep(2 * (k + 1))
    return None


def index_rows():
    return index_rows_years(YEARS)


def index_rows_years(years):
    out = []
    for y in sorted(set(years)):
        r = get(f"https://disclosures-clerk.house.gov/public_disc/financial-pdfs/{y}FD.xml")
        if r is None:
            print("no index for", y)
            continue
        root = ET.fromstring(r.content.decode("utf-8-sig").encode("utf-8"))
        n = 0
        for m in root.iter("Member"):
            g = lambda t: (m.findtext(t) or "").strip()
            if g("FilingType") == "P" and g("DocID"):
                out.append({"year": y, "docid": g("DocID"), "filed": pd.to_datetime(g("FilingDate"), format="%m/%d/%Y", errors="coerce"),
                            "member": f"{g('First')} {g('Last')}".strip(), "state": g("StateDst")})
                n += 1
        print(f"{y}: {n} periodic transaction reports", flush=True)
    return out


def parse_doc(d):
    if time.time() - T0 > BUDGET:
        return d, None
    r = get(f"https://disclosures-clerk.house.gov/public_disc/ptr-pdfs/{d['year']}/{d['docid']}.pdf")
    if r is None:
        return d, []
    try:
        with pdfplumber.open(io.BytesIO(r.content)) as pdf:
            text = "\n".join((p.extract_text() or "") for p in pdf.pages)
    except Exception:
        return d, []
    rows = []
    for m in ROW.finditer(text.replace("\u0000", " ")):
        tk, kind, _, side, td, nd, lo, hi = m.groups()
        if kind not in (None, "ST"):
            continue
        rows.append({"ticker": tk, "side": side, "traded": pd.to_datetime(td, format="%m/%d/%Y", errors="coerce"),
                     "lo": int(lo.replace(",", "") or 0), "hi": int((hi or "0").replace(",", "") or 0)})
    d["_sample"] = text[:600] if not rows else ""
    return d, rows


def main():
    if not ad.have_keys():
        raise SystemExit("No Alpaca keys in the environment.")
    idx = index_rows()
    lim = int(os.environ.get("CONGRESS_LIMIT") or 0)
    if lim:
        idx = idx[-lim:]
    print(len(idx), "filings to read", flush=True)
    recs, empty, skipped, shown = [], 0, 0, 0
    with ThreadPoolExecutor(6) as ex:
        for d, rows in ex.map(parse_doc, idx):
            if rows is None:
                skipped += 1
                continue
            if not rows:
                empty += 1
                if shown < 3 and d.get("_sample"):
                    shown += 1
                    print("NO TRADES PARSED, text starts:", repr(d["_sample"][:500]), flush=True)
            for r in rows:
                recs.append({**{k: v for k, v in d.items() if not k.startswith("_")}, **r})
    df = pd.DataFrame(recs)
    print(f"parsed {len(df)} stock trades from {len(idx) - empty - skipped} filings; {empty} filings gave no rows; {skipped} skipped for time", flush=True)
    if df.empty:
        return
    df.to_csv("research_congress_trades.csv", index=False)
    print(df.groupby("side").size().to_dict(), "| sample:\n", df.head(5).to_string(), flush=True)
    buys = df[(df["side"] == "P") & df["filed"].notna() & df["traded"].notna()].copy()
    buys["delay"] = (buys["filed"] - buys["traded"]).dt.days
    print("purchases:", len(buys), "median days from trade to filing:", float(buys["delay"].median()), flush=True)
    syms = sorted(set(buys["ticker"]))
    px = {}

    def grab(group):
        try:
            for t, d in ad.get_bars(group, "1Day", "2018-12-01T00:00:00Z", rth_only=False).items():
                d.index = pd.to_datetime(d.index.date)
                px[t] = d["Close"]
        except Exception:
            if len(group) > 1:
                h = len(group) // 2
                grab(group[:h]); grab(group[h:])
    for i in range(0, len(syms), 50):
        grab((syms[i:i + 50] + (["SPY"] if i == 0 else [])))
    if "SPY" not in px:
        grab(["SPY"])
    spy = px["SPY"]
    days = spy.index
    print("prices for", len(px), "of", len(syms), "tickers", flush=True)

    def evaluate(sel, label, from_trade=False, out=None):
        last, rows = {}, []
        for _, r in sel.sort_values("traded" if from_trade else "filed").iterrows():
            t = r["ticker"]
            if t not in px:
                continue
            i = int(days.searchsorted(r["traded"] if from_trade else r["filed"], side="right"))
            if i < 1 or i >= len(days) - max(HOLDS) - 1:
                continue
            if t in last and i - last[t] < 20:
                continue
            c = px[t].reindex(days).values
            if np.isnan(c[i]):
                continue
            last[t] = i
            row = {"y": days[i].year}
            for h in HOLDS:
                if not np.isnan(c[i + h]):
                    row[h] = (c[i + h] / c[i] - 1) - (spy.values[i + h] / spy.values[i] - 1) - 2 * COST
            rows.append(row)
        for h in HOLDS:
            s = pd.Series([o[h] for o in rows if h in o], dtype=float)
            ys = pd.Series([o["y"] for o in rows if h in o])
            if len(s) < 30:
                continue
            yrs = {str(y): round(float(g.mean()) * 1e4) for y, g in s.groupby(ys.values)}
            v = {"trades": int(len(s)), "avg_bps": round(float(s.mean()) * 1e4), "median_bps": round(float(s.median()) * 1e4),
                 "t": round(float(s.mean() / s.std() * np.sqrt(len(s))), 2), "beat_spy": round(float((s > 0).mean()), 2), "by_year_bps": yrs}
            out[f"{label} hold {h}d"] = v
            print(f"{label:46s} hold {h:3d}d n={v['trades']:5d} avg {v['avg_bps']:6d}bps median {v['median_bps']:6d} t={v['t']:5.2f} beat SPY {v['beat_spy']:.0%} {yrs}", flush=True)

    res = {}
    evaluate(buys, "all purchases, from filing date", out=res)
    evaluate(buys[buys["lo"] >= 50_001], "purchases of $50k+ , from filing date", out=res)
    evaluate(buys[buys["lo"] >= 100_001], "purchases of $100k+, from filing date", out=res)
    evaluate(buys[buys["lo"] >= 250_001], "purchases of $250k+, from filing date", out=res)
    evaluate(buys[buys["delay"] <= 15], "filed within 15 days, from filing date", out=res)
    evaluate(buys[buys["delay"] > 40], "filed after 40+ days, from filing date", out=res)
    evaluate(buys, "all purchases, from TRADE date (not tradable)", from_trade=True, out=res)
    # most frequent buyers: members with 20+ purchases
    top = buys.groupby("member").size()
    heavy = buys[buys["member"].isin(top[top >= 20].index)]
    evaluate(heavy, "frequent buyers (20+ purchases), from filing", out=res)
    json.dump(res, open("research_congress.json", "w"), indent=1)


if __name__ == "__main__":
    main()
