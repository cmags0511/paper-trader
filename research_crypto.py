"""
Crypto past-price test (fake money). Daily prices from Alpaca for 10 big coins.

A rule decides at each day's close which coins to hold for the NEXT day. Cost 0.25% on every change in
position. Results: total return, per-year return, worst drop, and the first half vs second half of the
history. Compared with simply holding.

Honest limits: the coin list is today's biggest coins (coins that collapsed and left the list are missing),
history is short (about 2021 onward, one big bull run and one big crash), and many variants are shown.

    python research_crypto.py
"""
import json

import numpy as np
import pandas as pd

import crypto_bot as cb

COST = cb.COST
COINS = cb.COINS


def stats(ret, name, rows):
    ret = ret.dropna()
    eq = (1 + ret).cumprod()
    yrs = len(ret) / 365.0
    mid = len(ret) // 2
    h1, h2 = (1 + ret.iloc[:mid]).prod() - 1, (1 + ret.iloc[mid:]).prod() - 1
    dd = float((eq / eq.cummax() - 1).min())
    by = {str(y): round(float((1 + g).prod() - 1) * 100) for y, g in ret.groupby(ret.index.str[:4])}
    r = {"total_pct": round(float(eq.iloc[-1] - 1) * 100), "per_year_pct": round(float(eq.iloc[-1] ** (1 / yrs) - 1) * 100, 1),
         "worst_drop_pct": round(dd * 100), "first_half_pct": round(float(h1) * 100), "second_half_pct": round(float(h2) * 100), "by_year_pct": by}
    rows[name] = r
    print(f"{name:42s} total {r['total_pct']:6d}%  /yr {r['per_year_pct']:6.1f}%  worst drop {r['worst_drop_pct']:4d}%  halves {r['first_half_pct']:5d}% / {r['second_half_pct']:5d}%  {by}", flush=True)


def run_weights(W, R):
    """W: target weights decided at each close (rows=days); applied to the next day's returns."""
    w = W.shift(1).fillna(0)
    turn = w.diff().abs().sum(axis=1).fillna(w.abs().sum(axis=1))
    return (w * R).sum(axis=1) - COST * turn


def main():
    px = cb.fetch(days=2400)
    px = px[[c for c in COINS if c in px.columns]]
    print("prices:", px.index[0], "to", px.index[-1], "coins:", list(px.columns), "first dates:", {c: px[c].first_valid_index() for c in px.columns})
    R = px.pct_change()
    R = R.where(px.notna() & px.shift(1).notna(), 0.0)
    n = len(px.columns)
    rows = {}
    start = px.index[px.notna().any(axis=1).values.argmax()]
    ok = lambda ret: ret[ret.index >= start]

    held = pd.DataFrame(1.0, index=px.index, columns=px.columns) * px.notna() / n
    stats(ok(run_weights(pd.DataFrame({"BTC": 1.0}, index=px.index).reindex(columns=px.columns, fill_value=0.0), R)), "hold Bitcoin", rows)
    if "SOL" in px:
        sol = pd.DataFrame(0.0, index=px.index, columns=px.columns); sol["SOL"] = px["SOL"].notna().astype(float)
        stats(ok(run_weights(sol, R))[px["SOL"].first_valid_index():], "hold Solana (from its start)", rows)
    stats(ok(run_weights(held, R)), "hold all 10 equally", rows)
    for ma in (20, 50, 100, 200):
        sig = (px > px.rolling(ma).mean()).astype(float)
        stats(ok(run_weights(sig / n, R)), f"trend {ma}-day, 10 coins, 10% each (the live bot at 50)", rows)
        w2 = sig.div(sig.sum(axis=1).replace(0, np.nan), axis=0).fillna(0.0)
        stats(ok(run_weights(w2, R)), f"trend {ma}-day, fully invested in qualifiers", rows)
        b = pd.DataFrame(0.0, index=px.index, columns=px.columns); b["BTC"] = sig["BTC"]
        stats(ok(run_weights(b, R)), f"trend {ma}-day, Bitcoin only", rows)
    # momentum: top 3 by 30-day return, only if above 50-day average
    mom = px.pct_change(30)
    sig50 = px > px.rolling(50).mean()
    rank = mom.where(sig50).rank(axis=1, ascending=False)
    top = ((rank <= 3) & sig50).astype(float) / 3
    stats(ok(run_weights(top, R)), "momentum: top 3 of 30-day winners above 50-day avg", rows)
    json.dump(rows, open("research_crypto.json", "w"), indent=1)


if __name__ == "__main__":
    main()
