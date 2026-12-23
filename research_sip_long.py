"""
Stocks-in-play day trading on YEARS of real 5-minute data (Alpaca free plan, full-market SIP bars).
Same rules as research_sip.py; see that file. Uses the 150 most-traded stocks of today's S&P 500.

    python research_sip_long.py [years]
"""
import json
import sys
import time

import numpy as np
import pandas as pd

import alpaca_data as ad
import research_sip as rs
import sp500_picker as sp

YEARS = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 3
UNIVERSE = 150
FETCH_BUDGET = 50 * 60      # stop downloading new stocks after 50 minutes and test what we have


def by_year(recs, pick, stop, cost):
    s, per = rs.evaluate(recs, pick, stop, cost)
    rows = {}
    for day, trades in zip(s.index, per):
        rows.setdefault(day.year, []).extend(trades)
    return {str(y): {"trades": len(v), "avg_bps": round(float(np.mean(v)) * 1e4, 1),
                     "win": round(float(np.mean(np.array(v) > 0)), 2)} for y, v in sorted(rows.items()) if v}


def main():
    if not ad.have_keys():
        raise SystemExit("No Alpaca keys found in the environment (GitHub secrets APCA_API_KEY_ID / APCA_API_SECRET_KEY).")
    now = pd.Timestamp.now(tz="UTC")
    start = (now - pd.DateOffset(years=YEARS)).strftime("%Y-%m-%dT00:00:00Z")
    # 0) smoke test: one stock, 5 days
    t0 = ad.get_bars(["AAPL"], "5Min", (now - pd.Timedelta(days=7)).strftime("%Y-%m-%dT00:00:00Z"))
    print("smoke test AAPL 5-minute bars:", {k: v.shape for k, v in t0.items()})
    print(t0["AAPL"].tail(3))
    tickers = sp.get_sp500()
    # 1) daily bars for everyone: used for ATR / average volume and to pick the most-traded stocks
    daily = {}
    for i in range(0, len(tickers), 50):
        daily.update(ad.get_bars(tickers[i:i + 50], "1Day", start, rth_only=False))
    print(f"daily bars for {len(daily)} stocks")
    for d in daily.values():
        d.index = pd.to_datetime(d.index.date)
    liq = {t: float((d["Close"] * d["Volume"]).iloc[-60:].mean()) for t, d in daily.items() if len(d) > 100}
    top = sorted(liq, key=liq.get, reverse=True)[:UNIVERSE]
    print("universe:", len(top), "stocks, e.g.", top[:8])
    # 2) intraday bars in small groups; turn each into trade candidates straight away to save memory
    recs, t_start = [], time.time()
    for i in range(0, len(top), 10):
        if time.time() - t_start > FETCH_BUDGET:
            print("time budget used; testing the stocks fetched so far", flush=True)
            break
        group = top[i:i + 10]
        bars = ad.get_bars(group, "5Min", start)
        for t, b in bars.items():
            recs += rs.signals_for(t, b, daily[t])
        print(f"  {i + len(group)}/{len(top)} stocks done, {len(recs)} candidate sessions, {time.time() - t_start:.0f}s", flush=True)
    out = {}
    rs.run(f"alpaca_5min_{YEARS}y", recs, out)
    out["by_year_top20_rv_stop0.5ATR_3bps"] = by_year(recs, "rv", 0.5, 0.0003)
    out["by_year_top20_rv_stop0.5ATR_10bps"] = by_year(recs, "rv", 0.5, 0.001)
    out["by_year_random20_stop0.5ATR_3bps"] = by_year(recs, "random", 0.5, 0.0003)
    for k in [k for k in out if k.startswith("by_year")]:
        print(k, json.dumps(out[k]))
    json.dump(out, open("research_sip_long.json", "w"), indent=1)


if __name__ == "__main__":
    main()
