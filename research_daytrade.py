"""
Day-trading research (fake money, past prices only). Tests simple intraday trend strategies
that open and close every position on the same day (flat overnight), long and short.

Data: Yahoo 1-hour bars (about 2 years) and 5-minute bars (about 60 days) for 50 liquid stocks.
Costs are charged on every entry and exit (3 bps and 10 bps per side are both reported;
1 bp = 0.01%). Entries happen at the NEXT bar's open after a signal, never on the signal bar.
Each day we take at most 8 trades, in time order, each using 1/8 of the account.

Honest limits: many variants are tried, so some will look good by luck. Each is scored on two
halves of the period and only variants positive in BOTH halves at the higher cost are interesting.

    python research_daytrade.py [--demo]
"""
import json
import sys
import zlib

import numpy as np
import pandas as pd

TICKERS = ["AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "AVGO", "AMD", "NFLX", "JPM", "BAC",
           "XOM", "CVX", "COST", "WMT", "LLY", "UNH", "V", "MA", "HD", "ORCL", "CRM", "ADBE", "INTC",
           "MU", "QCOM", "CSCO", "PEP", "KO", "DIS", "BA", "GS", "MS", "C", "WFC", "PFE", "MRK", "ABBV",
           "T", "VZ", "UBER", "PYPL", "NKE", "CAT", "GE", "IBM", "TXN", "AMAT", "LRCX"]
MAX_TRADES = 8


# ---------- data ----------
def load_bars(interval, period, demo):
    if demo:
        return demo_bars(interval)
    import yfinance as yf
    df = yf.download(TICKERS, period=period, interval=interval, auto_adjust=True, progress=False,
                     threads=False, group_by="ticker")
    out = {}
    for t in TICKERS:
        try:
            d = df[t].dropna(how="all")
        except KeyError:
            continue
        d = d.tz_convert("America/New_York") if d.index.tz is not None else d
        d = d[(d.index.time >= pd.Timestamp("09:30").time()) & (d.index.time < pd.Timestamp("16:00").time())]
        if len(d) > 100:
            out[t] = d[["Open", "High", "Low", "Close"]]
    return out


def demo_bars(interval):
    rng = np.random.default_rng(5)
    per_day = 7 if interval == "1h" else 78
    days = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=120)
    out = {}
    for t in TICKERS[:12]:
        rows, idx, p = [], [], 100.0
        for d in days:
            for k in range(per_day):
                o = p
                p = p * (1 + rng.normal(0, 0.002 if interval == "1h" else 0.0007))
                rows.append((o, max(o, p) * 1.0005, min(o, p) * 0.9995, p))
                minute = 570 + k * (60 if interval == "1h" else 5)
                idx.append(d + pd.Timedelta(minutes=minute))
        out[t] = pd.DataFrame(rows, index=pd.DatetimeIndex(idx), columns=["Open", "High", "Low", "Close"])
    return out


def sessions(bars):
    """{ticker: [(date, O, H, L, C arrays, prev_close, trend50)]}, trend50 = prev close vs its 50-day average."""
    out = {}
    for t, d in bars.items():
        g = d.groupby(d.index.date)
        days = [(k, v) for k, v in g if len(v) >= 6]
        closes = pd.Series([v["Close"].iloc[-1] for _, v in days], index=[k for k, _ in days])
        ma50 = closes.rolling(50).mean()
        lst = []
        for i, (k, v) in enumerate(days):
            if i < 50:
                continue
            lst.append((k, v["Open"].values, v["High"].values, v["Low"].values, v["Close"].values,
                        closes.iloc[i - 1], 1 if closes.iloc[i - 1] > ma50.iloc[i - 1] else -1))
        out[t] = lst
    return out


# ---------- strategies: return (side, entry_bar, entry_price, exit_price) or None ----------
def trade_exit(side, O, H, L, C, j, entry, stop=None, target=None):
    n = len(C)
    for b in range(j, n):
        if stop is not None:
            if side > 0 and L[b] <= stop:
                return min(stop, O[b]) if b > j else stop
            if side < 0 and H[b] >= stop:
                return max(stop, O[b]) if b > j else stop
        if target is not None:
            if side > 0 and H[b] >= target:
                return max(target, O[b]) if b > j else target
            if side < 0 and L[b] <= target:
                return min(target, O[b]) if b > j else target
    return C[-1]


def s_orb(p, O, H, L, C, prev, trend):
    n, k0 = len(C), p["or_bars"]
    hi, lo = H[:k0].max(), L[:k0].min()
    for k in range(k0, n - 1):
        for side, brk in ((1, C[k] > hi), (-1, C[k] < lo)):
            if not brk or (side not in p["sides"]):
                continue
            if p.get("trend") and side != trend:
                continue
            entry = O[k + 1]
            stop = lo if side > 0 else hi
            risk = abs(entry - stop)
            if risk / entry < 0.002 or risk / entry > 0.04:
                continue
            tgt = entry + side * p["rr"] * risk if p.get("rr") else None
            return side, k + 1, entry, trade_exit(side, O, H, L, C, k + 1, entry, stop if p.get("stop", True) else None, tgt)
    return None


def s_gap(p, O, H, L, C, prev, trend):
    gap = O[0] / prev - 1
    if abs(gap) < p["thr"]:
        return None
    side = 1 if gap > 0 else -1
    if p.get("fade"):
        side = -side
    elif C[0] / O[0] - 1 < 0 and side > 0 or C[0] / O[0] - 1 > 0 and side < 0:
        return None                                        # first bar must confirm the gap direction
    if p.get("trend") and side != trend:
        return None
    return side, 1, O[1], C[-1]


def s_lastbars(p, O, H, L, C, prev, trend):
    n, m = len(C), p["last"]
    ret = C[n - m - 1] / O[0] - 1
    if abs(ret) < p["thr"]:
        return None
    side = 1 if ret > 0 else -1
    if p.get("fade"):
        side = -side
    if p.get("trend") and side != trend:
        return None
    return side, n - m, O[n - m], C[-1]


def s_dip(p, O, H, L, C, prev, trend):
    n = len(C)
    m = int(n * p["at"])
    ret = C[m] / O[0] - 1
    if ret < -p["thr"] and trend > 0:
        return 1, m + 1, O[m + 1], C[-1]
    if p.get("both") and ret > p["thr"] and trend < 0:
        return -1, m + 1, O[m + 1], C[-1]
    return None


FAMILIES = {"orb": s_orb, "gap": s_gap, "last": s_lastbars, "dip": s_dip}


def run_variant(sess, fam, p, cost):
    f = FAMILIES[fam]
    byday = {}
    for t, lst in sess.items():
        for (day, O, H, L, C, prev, trend) in lst:
            r = f(p, O, H, L, C, prev, trend)
            if r is None:
                continue
            side, j, entry, exit_ = r
            net = side * (exit_ / entry - 1) - 2 * cost
            # ties in entry time are broken by a fixed pseudo-random number, never by the outcome
            byday.setdefault(day, []).append((j, zlib.crc32(f"{t}{day}".encode()), net))
    days = sorted({d for lst in sess.values() for (d, *_x) in lst})
    daily, per_day = [], []
    for d in days:
        tr = sorted(byday.get(d, []), key=lambda x: (x[0], x[1]))[:MAX_TRADES]
        per_day.append([x[2] for x in tr])
        daily.append(sum(x[2] for x in tr) / MAX_TRADES)
    return pd.Series(daily, index=pd.to_datetime(days)), per_day


def metrics(s, per_day):
    trades = [x for d in per_day for x in d]
    if len(s) < 10 or not trades:
        return None
    eq = (1 + s).cumprod()
    yrs = len(s) / 252
    return {"trades": len(trades), "avg_trade_bps": round(float(np.mean(trades)) * 1e4, 1),
            "win_rate": round(float(np.mean(np.array(trades) > 0)), 3),
            "per_year_pct": round(float(eq.iloc[-1] ** (1 / yrs) - 1) * 100, 1),
            "worst_drop_pct": round(float((eq / eq.cummax() - 1).min()) * 100, 1),
            "sharpe": round(float(s.mean() / s.std() * np.sqrt(252)), 2) if s.std() > 0 else 0.0}


def variants():
    v = {}
    for ob in (1, 2):
        for rr in (None, 2.0):
            for trend in (False, True):
                v[f"orb or={ob} rr={rr} trend={trend}"] = ("orb", dict(or_bars=ob, rr=rr, trend=trend, sides=(1, -1)))
    v["orb long-only or=1 trend"] = ("orb", dict(or_bars=1, rr=None, trend=True, sides=(1,)))
    for thr in (0.01, 0.02):
        v[f"gap continue {thr:.0%}"] = ("gap", dict(thr=thr))
        v[f"gap continue {thr:.0%} with trend"] = ("gap", dict(thr=thr, trend=True))
        v[f"gap fade {thr:.0%}"] = ("gap", dict(thr=thr, fade=True))
    for thr in (0.005, 0.015):
        v[f"last bar follows day move {thr:.1%}"] = ("last", dict(last=1, thr=thr))
        v[f"last bar fades day move {thr:.1%}"] = ("last", dict(last=1, thr=thr, fade=True))
    v["last bar follows day move 1% with trend"] = ("last", dict(last=1, thr=0.01, trend=True))
    for thr in (0.015, 0.03):
        v[f"buy dip {thr:.1%} in uptrend"] = ("dip", dict(at=0.6, thr=thr))
        v[f"buy dip / short rip {thr:.1%} against trend"] = ("dip", dict(at=0.6, thr=thr, both=True))
    return v


def main():
    demo = "--demo" in sys.argv
    out = {}
    for interval, period, label in (("1h", "730d", "hourly_2y"), ("5m", "60d", "five_min_60d")):
        bars = load_bars(interval, period, demo)
        sess = sessions(bars)
        if interval == "5m":     # 5-minute bars: opening range of 30 minutes = 6 bars, last 30 minutes = 6 bars
            scale = {"or_bars": {1: 6, 2: 12}, "last": {1: 6}}
        res = {}
        for name, (fam, p) in variants().items():
            p = dict(p)
            if interval == "5m":
                if fam == "orb":
                    p["or_bars"] = scale["or_bars"][p["or_bars"]]
                if fam == "last":
                    p["last"] = 6
            row = {}
            for cost in (0.0003, 0.001):
                s, tr = run_variant(sess, fam, p, cost)
                m = metrics(s, tr)
                if m is None:
                    continue
                mid = len(s) // 2
                row[f"cost_{round(cost * 1e4)}bps"] = {"all": m, "first_half": metrics(s.iloc[:mid], tr[:mid]),
                                                    "second_half": metrics(s.iloc[mid:], tr[mid:])}
            if len(row) == 2:
                res[name] = row
                c3, c10 = row.get("cost_3bps", {}), row.get("cost_10bps", {})
                print(f"{label:13s} {name:45s} 3bps {c3['all']['per_year_pct']:7.1f}%/yr (1st {(c3['first_half'] or {}).get('per_year_pct', 0):6.1f} 2nd {(c3['second_half'] or {}).get('per_year_pct', 0):6.1f})"
                      f"  10bps {c10['all']['per_year_pct']:7.1f}%  trades {c3['all']['trades']:5d} avg {c3['all']['avg_trade_bps']:5.1f}bps win {c3['all']['win_rate']:.0%}")
        out[label] = {"stocks": len(sess), "variants": res}
    if not demo:
        json.dump(out, open("research_daytrade.json", "w"), indent=1)


if __name__ == "__main__":
    main()
