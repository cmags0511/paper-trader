"""
"Stocks in play" day-trading research (fake money, past prices only).

Idea (from published day-trading research, e.g. Zarattini, Barbon & Aziz 2024): most stocks on
most days are not worth trading. Trade only the ones with unusual volume right at the open
("stocks in play"), in the direction of the first candle, and close the position at the end of
the day. Our earlier test (research_daytrade.py) traded ANY stock and lost money; the open
question here is whether the volume filter is what makes the difference.

Rules tested, all on the full S&P 500 list:
  1. A stock is eligible if its price is above $5, it traded at least 1 million shares a day on
     average over the previous 14 days, and its 14-day average daily range (ATR) is above $0.50.
  2. Relative volume (RV) = volume of the first bar today / average first-bar volume of the
     previous 14 sessions. Each day we keep the N eligible stocks with the highest RV.
  3. If the first bar closed up we buy at the open of the second bar; if it closed down we sell short.
  4. Stop at some multiple of the 14-day ATR from the entry (or none); everything is closed at the
     last bar of the day.
Costs are charged on entry and exit. We compare against two controls using the SAME rules but
without the volume filter: N random eligible stocks, and all eligible stocks capped at 50.

    python research_sip.py [--demo]
"""
import json
import sys
import time
import zlib

import numpy as np
import pandas as pd

import sp500_picker as sp
from research_daytrade import metrics, trade_exit

TOP_N = 20
COSTS = (0.0003, 0.001)


def fetch(tickers, interval, period):
    import yfinance as yf
    out = {}
    for i in range(0, len(tickers), 20):
        chunk = tickers[i:i + 20]
        for attempt in range(3):
            try:
                df = yf.download(chunk, period=period, interval=interval, auto_adjust=True, progress=False,
                                 threads=False, group_by="ticker")
                for t in chunk:
                    try:
                        d = df[t].dropna(how="all")
                    except KeyError:
                        continue
                    if interval != "1d":
                        d = d.tz_convert("America/New_York") if d.index.tz is not None else d
                        d = d[(d.index.time >= pd.Timestamp("09:30").time()) & (d.index.time < pd.Timestamp("16:00").time())]
                    if len(d) > 100:
                        out[t] = d
                break
            except Exception as e:
                print("retry", chunk[0], e)
                time.sleep(5)
        time.sleep(1)
    return out


def demo_data(tickers, interval):
    rng = np.random.default_rng(9)
    per_day = 7 if interval == "1h" else 78
    days = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=150)
    intr, daily = {}, {}
    for t in tickers[:15]:
        rows, idx, p = [], [], 100.0
        dr = []
        for d in days:
            day_o = p
            for k in range(per_day):
                o = p
                p = p * (1 + rng.normal(0, 0.002 if interval == "1h" else 0.0007))
                rows.append((o, max(o, p) * 1.0005, min(o, p) * 0.9995, p, rng.uniform(1e4, 1e6)))
                idx.append(d + pd.Timedelta(minutes=570 + k * (60 if interval == "1h" else 5)))
            dr.append((day_o, max(r[1] for r in rows[-per_day:]), min(r[2] for r in rows[-per_day:]), p, rng.uniform(2e6, 9e6)))
        intr[t] = pd.DataFrame(rows, index=pd.DatetimeIndex(idx), columns=["Open", "High", "Low", "Close", "Volume"])
        daily[t] = pd.DataFrame(dr, index=days, columns=["Open", "High", "Low", "Close", "Volume"])
    return intr, daily


def signals_for(t, bars, daily):
    """One record per eligible session of one stock."""
    dd = daily.copy()
    dd.index = pd.to_datetime(dd.index).tz_localize(None).normalize()
    pc = dd["Close"].shift(1)
    tr = pd.concat([dd["High"] - dd["Low"], (dd["High"] - pc).abs(), (dd["Low"] - pc).abs()], axis=1).max(axis=1)
    atr = tr.rolling(14).mean().shift(1)
    avgvol = dd["Volume"].rolling(14).mean().shift(1)
    recs, first_vols = [], []
    for day, v in bars.groupby(bars.index.date):
        if len(v) < 6:
            continue
        key = pd.Timestamp(day)
        fv = float(v["Volume"].iloc[0])
        rv = fv / np.mean(first_vols[-14:]) if len(first_vols) >= 14 and np.mean(first_vols[-14:]) > 0 else np.nan
        first_vols.append(fv)
        if key not in atr.index or np.isnan(rv) or np.isnan(atr[key]) or np.isnan(avgvol[key]):
            continue
        O, H, L, C = (v[c].values for c in ("Open", "High", "Low", "Close"))
        if O[0] <= 5 or avgvol[key] < 1e6 or atr[key] < 0.5 or C[0] == O[0]:
            continue
        recs.append(dict(day=key, t=t, rv=rv, atr=float(atr[key]), O=O, H=H, L=L, C=C))
    return recs


def simulate(rec, stop_mult):
    O, H, L, C = rec["O"], rec["H"], rec["L"], rec["C"]
    side = 1 if C[0] > O[0] else -1
    entry = O[1]
    stop = entry - side * stop_mult * rec["atr"] if stop_mult else None
    return side * (trade_exit(side, O, H, L, C, 1, entry, stop) / entry - 1)


def evaluate(recs, pick, stop_mult, cost):
    by_day = {}
    for r in recs:
        by_day.setdefault(r["day"], []).append(r)
    days = sorted(by_day)
    daily, per_day = [], []
    for d in days:
        rs = by_day[d]
        if pick == "rv":
            rs = sorted(rs, key=lambda r: -r["rv"])[:TOP_N]
        elif pick == "random":
            rs = sorted(rs, key=lambda r: zlib.crc32(f"{r['t']}{d}".encode()))[:TOP_N]
        else:   # everything eligible, capped at 50 in a fixed pseudo-random order
            rs = sorted(rs, key=lambda r: zlib.crc32(f"{r['t']}{d}".encode()))[:50]
        net = [simulate(r, stop_mult) - 2 * cost for r in rs]
        per_day.append(net)
        daily.append(float(np.mean(net)) if net else 0.0)
    return pd.Series(daily, index=days), per_day


def run(label, recs, out):
    print(f"{label}: {len(recs)} eligible stock-sessions on {len({r['day'] for r in recs})} days")
    res = {}
    for pick, pname in (("rv", f"top {TOP_N} by relative volume"), ("random", f"{TOP_N} random eligible"),
                        ("all", "all eligible (max 50)")):
        for sm in (0.1, 0.5, None):
            row = {}
            for cost in COSTS:
                s, pd_ = evaluate(recs, pick, sm, cost)
                m = metrics(s, pd_)
                if m is None:
                    continue
                mid = len(s) // 2
                row[f"cost_{round(cost * 1e4)}bps"] = {"all": m, "first_half": metrics(s.iloc[:mid], pd_[:mid]),
                                                      "second_half": metrics(s.iloc[mid:], pd_[mid:])}
            if len(row) == 2:
                name = f"{pname}, stop {'none' if sm is None else f'{sm} ATR'}"
                res[name] = row
                c3, c10 = row["cost_3bps"], row["cost_10bps"]
                print(f"  {name:45s} avg trade {c3['all']['avg_trade_bps']:6.1f}bps @3bps cost, {c10['all']['avg_trade_bps']:6.1f}bps @10bps | "
                      f"year {c3['all']['per_year_pct']:7.1f}% / {c10['all']['per_year_pct']:7.1f}% | halves {(c3['first_half'] or {}).get('avg_trade_bps', 0):6.1f} / "
                      f"{(c3['second_half'] or {}).get('avg_trade_bps', 0):6.1f}bps | win {c3['all']['win_rate']:.0%} trades {c3['all']['trades']}")
    out[label] = {"sessions": len(recs), "variants": res}


def main():
    demo = "--demo" in sys.argv
    tickers = sp.get_sp500() if not demo else [f"T{i}" for i in range(15)]
    out = {}
    for interval, period, label in (("1h", "730d", "hourly_2y"), ("5m", "60d", "five_min_60d")):
        if demo:
            bars, daily = demo_data(tickers, interval)
        else:
            bars = fetch(tickers, interval, period)
            daily = fetch(list(bars), "1d", "3y")
        recs = []
        for t, b in bars.items():
            if t in daily:
                recs += signals_for(t, b, daily[t])
        print(f"{label}: {len(bars)} stocks with data")
        run(label, recs, out)
    if not demo:
        json.dump(out, open("research_sip.json", "w"), indent=1)


if __name__ == "__main__":
    main()
