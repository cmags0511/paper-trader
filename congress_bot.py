"""
Congress-copy paper bot + S&P 500 benchmark (FAKE money, no broker).

Copy Congress: when a House member's Periodic Transaction Report becomes public (the filing date) and
shows a stock PURCHASE of $50,001 or more, buy that stock at the close of the next trading day, hold
60 trading days, then sell. 3% of the account per position (max 25), 0.05% cost each way.
Past-price tests (2019-2026) found this does NOT beat the S&P 500 reliably, so this is a live check,
expected to lag. The S&P 500 benchmark simply buys SPY once and holds it, for fair comparison.
Data: House Clerk filings (free) + Alpaca daily prices. House only (Senate filings need a click-through).

    python congress_bot.py daily
"""
import json
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

import alpaca_data as ad
import research_congress as rc

HOLD, SIZE, MAX_POS, COST, MIN_AMT = 60, 0.03, 25, 0.0005, 50_001


def eq(s):
    return s["cash"] + sum(sh * s["prices"].get(t, 0) for t, sh in s["shares"].items())


def load(path):
    return json.load(open(path)) if os.path.exists(path) else \
        {"cash": 10000.0, "shares": {}, "last_date": None, "trades": [], "equity": [], "prices": {}, "entries": {}, "seen": []}


def main():
    if not ad.have_keys():
        raise SystemExit("No Alpaca keys in the environment.")
    cg, sp = load("state_congress.json"), load("state_spy.json")
    start = (datetime.utcnow() - timedelta(days=170)).strftime("%Y-%m-%dT00:00:00Z")
    spy = ad.get_bars(["SPY"], "1Day", start, rth_only=False)["SPY"]["Close"]
    spy.index = pd.to_datetime(spy.index.date)
    days = spy.index
    now_et = datetime.now(ZoneInfo("America/New_York"))
    if days[-1].date() == now_et.date() and now_et.time() < pd.Timestamp("16:30").time():
        days = days[:-1]
    # --- benchmark: buy SPY once
    if sp["last_date"] is None:
        d = days[-1]; p = float(spy.loc[d]); amt = sp["cash"] / (1 + rc.COST)
        sp["shares"]["SPY"] = amt / p; sp["cash"] -= amt * (1 + rc.COST); sp["prices"]["SPY"] = p
        sp["trades"].append({"date": str(d.date()), "side": "BUY", "ticker": "SPY", "shares": round(amt / p, 4), "price": round(p, 2), "why": "bought the S&P 500 index fund once for comparison; never sells"})
        sp["equity"].append([str(d.date()), round(eq(sp), 2)]); sp["last_date"] = str(d.date())
    else:
        for d in [x for x in days if str(x.date()) > sp["last_date"]]:
            sp["prices"]["SPY"] = round(float(spy.loc[d]), 4)
            sp["equity"].append([str(d.date()), round(eq(sp), 2)]); sp["last_date"] = str(d.date())
    json.dump(sp, open("state_spy.json", "w"), indent=1)
    # --- congress copy
    if cg["last_date"] is None:
        cg["equity"].append([str(days[-1].date()), 10000.0]); cg["last_date"] = str(days[-1].date())
        json.dump(cg, open("state_congress.json", "w"), indent=1)
        print("Congress bot started on", cg["last_date"])
        return
    todo = [d for d in days if str(d.date()) > cg["last_date"]]
    if not todo:
        print("Nothing new."); return
    first = days[days.get_loc(todo[0]) - 1]
    idx = [r for r in rc.index_rows_years([todo[-1].year, todo[0].year]) if pd.notna(r["filed"]) and r["filed"] >= first and str(r["docid"]) not in cg["seen"]]
    print(len(idx), "new filings to read")
    new = []
    for d, rows in map(rc.parse_doc, idx):
        cg["seen"].append(str(d["docid"]))
        for r in rows or []:
            if r["side"] == "P" and r["lo"] >= MIN_AMT:
                new.append({**{k: v for k, v in d.items() if not k.startswith("_")}, **r})
    cg["seen"] = cg["seen"][-3000:]
    need = sorted({r["ticker"] for r in new} | set(cg["shares"]))
    px = {}
    for i in range(0, len(need), 50):
        try:
            for t, df in ad.get_bars(need[i:i + 50], "1Day", start, rth_only=False).items():
                df.index = pd.to_datetime(df.index.date); px[t] = df["Close"]
        except Exception as e:
            print("price fetch problem", need[i:i + 50][:3], str(e)[:80])
    for d in todo:
        i = days.get_loc(d); ds = str(d.date()); prev = days[i - 1]
        for t in list(cg["shares"]):
            if t in px and d in px[t].index and not np.isnan(px[t].loc[d]):
                cg["prices"][t] = round(float(px[t].loc[d]), 4)
        for t in list(cg["shares"]):
            e = cg["entries"].get(t)
            if e and i - e["pos"] >= HOLD and cg["prices"].get(t):
                p = cg["prices"][t]
                cg["cash"] += cg["shares"][t] * p * (1 - rc.COST)
                cg["trades"].append({"date": ds, "side": "SELL", "ticker": t, "shares": round(cg["shares"][t], 4), "price": round(p, 2),
                                     "why": f"held {HOLD} trading days; {(p / e['price'] - 1) * 100:+.1f}% since buying on {e['date']}"})
                del cg["shares"][t], cg["entries"][t]
        for r in new:
            if not (prev <= r["filed"] < d) or r["ticker"] in cg["shares"] or r["ticker"] not in px:
                continue
            if d not in px[r["ticker"]].index or len(cg["shares"]) >= MAX_POS:
                continue
            price = float(px[r["ticker"]].loc[d])
            amt = min(SIZE * eq(cg), cg["cash"] / (1 + rc.COST))
            if amt < 50 or np.isnan(price):
                continue
            t = r["ticker"]; sh = amt / price
            cg["cash"] -= amt * (1 + rc.COST); cg["shares"][t] = sh; cg["prices"][t] = round(price, 4)
            cg["entries"][t] = {"date": ds, "price": price, "pos": i}
            cg["trades"].append({"date": ds, "side": "BUY", "ticker": t, "shares": round(sh, 4), "price": round(price, 2),
                                 "why": f"{r['member']} ({r['state']}) bought ${r['lo']:,}-${r['hi']:,}; filing public {r['filed'].date()}, traded {r['traded'].date() if pd.notna(r['traded']) else '?'}"})
        cg["equity"].append([ds, round(eq(cg), 2)]); cg["last_date"] = ds
        print(f"{ds}: {len(cg['shares'])} positions, account ${eq(cg):,.2f}")
    cg["trades"] = cg["trades"][-300:]
    json.dump(cg, open("state_congress.json", "w"), indent=1)


if __name__ == "__main__":
    main()
