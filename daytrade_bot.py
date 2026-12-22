"""
Day-trading paper bot, "stocks in play" version (FAKE money, no broker).

Each trading day it finds the 20 S&P 500 stocks with the most unusual volume in the first
5 minutes, goes long if the first 5-minute candle closed up (short if it closed down), enters
at the open of the second candle, and closes at the end of the day. A stop sits 0.5 x the
stock's 14-day average daily range away. Costs: 0.03% on entry and on exit.

It runs after the close and replays that day's 5-minute bars in time order, using only
information that was available at each moment. No position is ever held overnight.

    python daytrade_bot.py daily [--state state_daytrade.json] [--demo]

Past-price tests (research_sip.py) found no reliable profit after costs; this live fake-money run
is a forward test of that idea.
"""
import argparse
import json
import os
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

import research_sip as rs
import sp500_picker as sp
from research_daytrade import trade_exit

COST = 0.0003
TOP_N = 20
STOP_ATR = 0.5


def complete_only(bars):
    """Drop a stock's last session if its 5-minute bars stop before the close."""
    out = {}
    for t, b in bars.items():
        last_day = b.index[-1].date()
        day_bars = b[b.index.date == last_day]
        if day_bars.index[-1].time() < pd.Timestamp("15:50").time():
            b = b[b.index.date != last_day]
        if len(b):
            out[t] = b
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["daily"])
    ap.add_argument("--state", default="state_daytrade.json")
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()

    tickers = sp.get_sp500() if not a.demo else [f"T{i}" for i in range(30)]
    if a.demo:
        bars, daily = rs.demo_data(tickers, "5m")
    else:
        bars = rs.fetch(tickers, "5m", "60d")
        daily = rs.fetch(list(bars), "1d", "1y")
    bars = complete_only(bars)
    recs = []
    for t, b in bars.items():
        if t in daily:
            recs += rs.signals_for(t, b, daily[t])
    if not recs:
        print("No usable sessions.")
        return
    state = json.load(open(a.state)) if os.path.exists(a.state) else \
        {"cash": 10000.0, "shares": {}, "last_date": None, "trades": [], "equity": [], "prices": {}, "days": []}
    days = sorted({r["day"] for r in recs})
    todo = [d for d in days if state["last_date"] is None or str(d.date()) > state["last_date"]]
    if state["last_date"] is None:
        todo = todo[-1:]                       # a fresh start trades only the latest finished day
    if not todo:
        print("Nothing new to trade.")
        return
    for d in todo:
        day_recs = sorted([r for r in recs if r["day"] == d], key=lambda r: -r["rv"])[:TOP_N]
        nets = []
        for r in day_recs:
            O, H, L, C = r["O"], r["H"], r["L"], r["C"]
            side = 1 if C[0] > O[0] else -1
            entry = O[1]
            stop = entry - side * STOP_ATR * r["atr"]
            exit_ = trade_exit(side, O, H, L, C, 1, entry, stop)
            net = side * (exit_ / entry - 1) - 2 * COST
            nets.append(net)
            state["trades"].append({"date": str(d.date()), "side": "LONG" if side > 0 else "SHORT", "ticker": r["t"],
                                    "shares": round(state["cash"] / len(day_recs) / entry, 2), "price": round(float(entry), 2),
                                    "why": f"relative volume {r['rv']:.1f}x; closed out at {exit_:.2f} ({net * 1e4:+.0f} bps after costs)"})
        day_ret = float(np.mean(nets)) if nets else 0.0
        state["cash"] *= 1 + day_ret
        state["equity"].append([str(d.date()), round(state["cash"], 2)])
        state["days"].append({"date": str(d.date()), "trades": len(nets), "return_pct": round(day_ret * 100, 3),
                              "win_rate": round(float(np.mean(np.array(nets) > 0)), 2) if nets else 0})
        state["last_date"] = str(d.date())
        print(f"{d.date()}: {len(nets)} trades, day return {day_ret:+.2%}, account ${state['cash']:,.2f}")
    state["trades"] = state["trades"][-300:]
    json.dump(state, open("/tmp/state_dt_demo.json" if a.demo else a.state, "w"), indent=1)


if __name__ == "__main__":
    main()
