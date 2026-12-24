"""
Higher-risk crypto ideas on past prices (fake money): concentrated bets, leverage, breakouts.
Same rules as research_crypto.py: decide at the close, hold the next day, 0.25% cost on every change.
Leverage is simulated as L times the daily return minus a 0.03% per day borrowing cost on the borrowed part;
it ignores forced liquidation, so real leveraged results would be WORSE than shown.

    python research_crypto2.py
"""
import json

import numpy as np
import pandas as pd

import crypto_bot as cb
from research_crypto import run_weights, stats

COINS = cb.COINS


def main():
    px = cb.fetch(days=2400)
    px = px[[c for c in COINS if c in px.columns]]
    R = px.pct_change()
    R = R.where(px.notna() & px.shift(1).notna(), 0.0)
    start = px.index[px.notna().any(axis=1).values.argmax()]
    ok = lambda r: r[r.index >= start]
    rows = {}
    for lb in (7, 14, 30):
        mom = px.pct_change(lb)
        best = mom.rank(axis=1, ascending=False) <= 1
        stats(ok(run_weights(best.astype(float), R)), f"all-in on the top 1 coin by {lb}-day gain", rows)
        stats(ok(run_weights((best & (mom > 0)).astype(float), R)), f"all-in top 1 by {lb}-day gain, cash if not rising", rows)
        top3 = (mom.rank(axis=1, ascending=False) <= 3) & (mom > 0)
        stats(ok(run_weights(top3.astype(float) / 3, R)), f"top 3 by {lb}-day gain, rising only", rows)
    # breakouts (Donchian): in when price makes a 20-day high, out on a 10-day low
    hi, lo = px.rolling(20).max().shift(1), px.rolling(10).min().shift(1)
    pos = pd.DataFrame(0.0, index=px.index, columns=px.columns)
    cur = pd.Series(0.0, index=px.columns)
    for d in px.index:
        cur[(px.loc[d] > hi.loc[d])] = 1.0
        cur[(px.loc[d] < lo.loc[d])] = 0.0
        pos.loc[d] = cur
    stats(ok(run_weights(pos / len(px.columns), R)), "breakout: 20-day high in, 10-day low out (10 coins, 10% each)", rows)
    n_in = pos.sum(axis=1).replace(0, np.nan)
    stats(ok(run_weights(pos.div(n_in, axis=0).fillna(0.0), R)), "breakout, fully invested in the coins that qualify", rows)
    # leverage on Bitcoin trend
    for ma in (50, 200):
        sig = (px["BTC"] > px["BTC"].rolling(ma).mean()).astype(float)
        for L in (1, 2, 3):
            w = sig.shift(1).fillna(0)
            r = L * w * R["BTC"] - 0.0003 * (L - 1) * w - cb.COST * L * w.diff().abs().fillna(0)
            stats(ok(r), f"Bitcoin above {ma}-day avg, {L}x leverage", rows)
    stats(ok(2 * R["BTC"] - 0.0003), "hold Bitcoin 2x leverage (no stop)", rows)
    json.dump(rows, open("research_crypto2.json", "w"), indent=1)


if __name__ == "__main__":
    main()
