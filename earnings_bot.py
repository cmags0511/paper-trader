"""
Earnings-jump paper bot (FAKE money, no broker).

Rule (from research_events.py, past prices 2019-2026): when an S&P 500 stock jumps 6% or more at
the open on its earnings report and finishes that day up, buy it at the close and hold 20 trading
days, then sell. Each position is 5% of the account (max 20 at once). Costs: 0.05% each way.
Earnings release times come from SEC EDGAR (8-K filings), prices from Alpaca.

Past-price tests showed about +1.3% per trade over the S&P 500 (positive in 6 of 8 years), but
many variations were tried and the stock list has survivor bias, so this live run is the real test.

    python earnings_bot.py daily [--state state_earnings.json]
"""
import argparse
import json
import os
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

import alpaca_data as ad
import research_events as re_
import sp500_picker as sp

GAP = 0.06
HOLD = 20
SIZE = 0.05
MAX_POS = 20
COST = 0.0005


def equity_of(state):
    return state["cash"] + sum(sh * state["prices"].get(t, 0) for t, sh in state["shares"].items())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["daily"])
    ap.add_argument("--state", default="state_earnings.json")
    a = ap.parse_args()
    if not ad.have_keys():
        raise SystemExit("No Alpaca keys in the environment.")
    state = json.load(open(a.state)) if os.path.exists(a.state) else \
        {"cash": 10000.0, "shares": {}, "last_date": None, "trades": [], "equity": [], "prices": {}, "entries": {}}
    tickers = sp.get_sp500()
    held = list(state["shares"])
    start = (datetime.utcnow() - timedelta(days=150)).strftime("%Y-%m-%dT00:00:00Z")
    px = {}
    for i in range(0, len(tickers), 50):
        grp = tickers[i:i + 50] + (["SPY"] if i == 0 else [])
        for t, d in ad.get_bars(grp, "1Day", start, rth_only=False).items():
            d.index = pd.to_datetime(d.index.date)
            px[t] = d
    spy = px["SPY"]
    days = spy.index
    now_et = datetime.now(ZoneInfo("America/New_York"))
    if days[-1].date() == now_et.date() and now_et.time() < pd.Timestamp("16:30").time():
        days = days[:-1]
    todo = [d for d in days if state["last_date"] is None or str(d.date()) > state["last_date"]]
    if state["last_date"] is None:
        todo = todo[-1:]
    if not todo:
        print("Nothing new to trade.")
        return
    cmap = {v["ticker"].upper(): v["cik_str"] for v in (re_.sec_get("https://www.sec.gov/files/company_tickers.json") or {}).values()}
    for d in todo:
        i = days.get_loc(d)
        ds = str(d.date())
        # prices at this close
        for t in list(state["shares"]):
            if t in px and d in px[t].index and not np.isnan(px[t].loc[d, "Close"]):
                state["prices"][t] = round(float(px[t].loc[d, "Close"]), 4)
        # exits: held 20 trading days
        for t in list(state["shares"]):
            e = state["entries"].get(t)
            if e and i - e["idx_date_pos"] >= HOLD:
                p = state["prices"].get(t)
                if p:
                    proceeds = state["shares"][t] * p * (1 - COST)
                    state["cash"] += proceeds
                    ret = p / e["price"] - 1
                    state["trades"].append({"date": ds, "side": "SELL", "ticker": t, "shares": round(state["shares"][t], 4), "price": round(p, 2),
                                            "why": f"held {HOLD} trading days; {ret * 100:+.1f}% since buying on {e['date']}"})
                    del state["shares"][t], state["entries"][t]
        # entries: stocks that jumped 6%+ on earnings today
        cands = []
        for t in tickers:
            if t in state["shares"] or t not in px or d not in px[t].index or i < 1:
                continue
            row = px[t].loc[d]
            prev = px[t].reindex(days)["Close"].iloc[i - 1]
            if np.isnan(prev) or np.isnan(row["Open"]):
                continue
            gap, dayret = row["Open"] / prev - 1, row["Close"] / row["Open"] - 1
            if gap >= GAP and dayret > 0:
                cands.append((t, gap, float(row["Close"])))
        for t, gap, price in sorted(cands, key=lambda c: -c[1]):
            cik = cmap.get(t.upper()) or cmap.get(t.replace("-", ".").upper())
            if cik is None:
                continue
            ok = any(re_.reaction_day(ts, days) == i for ts in re_.earnings_times(cik)[-4:])
            if not ok:
                print(f"{ds} {t}: jumped {gap:.1%} but no earnings report that day; skipped")
                continue
            if len(state["shares"]) >= MAX_POS:
                break
            amount = min(SIZE * equity_of(state), state["cash"] / (1 + COST))
            if amount < 50:
                continue
            sh = amount / price
            state["cash"] -= amount * (1 + COST)
            state["shares"][t] = sh
            state["prices"][t] = round(price, 4)
            state["entries"][t] = {"date": ds, "price": price, "idx_date_pos": i}
            state["trades"].append({"date": ds, "side": "BUY", "ticker": t, "shares": round(sh, 4), "price": round(price, 2),
                                    "why": f"jumped {gap * 100:.1f}% at the open on its earnings report and closed up; will hold {HOLD} trading days"})
        eq = round(equity_of(state), 2)
        state["equity"].append([ds, eq])
        state["last_date"] = ds
        print(f"{ds}: {len(state['shares'])} positions, account ${eq:,.2f}")
    state["trades"] = state["trades"][-300:]
    json.dump(state, open(a.state, "w"), indent=1)


if __name__ == "__main__":
    main()
