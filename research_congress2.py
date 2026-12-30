"""
Second look at House congressional trades (fake money, past prices). Uses research_congress_trades.csv.
Ideas: (1) several different members buy the same stock within 30 days, (2) members SELLING a stock
(does it then lag the market?), (3) first half vs second half of the years for the filed-within-15-days group.
Entry = close of the first trading day after the filing date. Result = stock minus SPY, minus 0.05% per side.
"""
import json
import numpy as np
import pandas as pd
import alpaca_data as ad

COST, HOLDS = 0.0005, (20, 60, 120)
df = pd.read_csv("research_congress_trades.csv", parse_dates=["filed", "traded"])
df = df[df["filed"].notna()]
syms = sorted(set(df["ticker"]))
px = {}
def grab(g):
    try:
        for t, d in ad.get_bars(g, "1Day", "2018-12-01T00:00:00Z", rth_only=False).items():
            d.index = pd.to_datetime(d.index.date); px[t] = d["Close"]
    except Exception:
        if len(g) > 1:
            h = len(g) // 2; grab(g[:h]); grab(g[h:])
for i in range(0, len(syms), 50):
    grab(syms[i:i + 50] + (["SPY"] if i == 0 else []))
spy = px["SPY"]; days = spy.index
res = {}

def evaluate(sel, label, sign=1):
    last, rows = {}, []
    for _, r in sel.sort_values("filed").iterrows():
        t = r["ticker"]
        if t not in px: continue
        i = int(days.searchsorted(r["filed"], side="right"))
        if i < 1 or i >= len(days) - max(HOLDS) - 1: continue
        if t in last and i - last[t] < 20: continue
        c = px[t].reindex(days).values
        if np.isnan(c[i]): continue
        last[t] = i
        row = {"y": days[i].year}
        for h in HOLDS:
            if not np.isnan(c[i + h]):
                row[h] = sign * ((c[i + h] / c[i] - 1) - (spy.values[i + h] / spy.values[i] - 1)) - 2 * COST
        rows.append(row)
    for h in HOLDS:
        s = pd.Series([o[h] for o in rows if h in o], dtype=float); ys = pd.Series([o["y"] for o in rows if h in o])
        if len(s) < 30: continue
        yrs = {str(y): round(float(g.mean()) * 1e4) for y, g in s.groupby(ys.values)}
        v = {"trades": int(len(s)), "avg_bps": round(float(s.mean()) * 1e4), "t": round(float(s.mean() / s.std() * np.sqrt(len(s))), 2),
             "beat": round(float((s > 0).mean()), 2), "by_year_bps": yrs}
        res[f"{label} hold {h}d"] = v
        print(f"{label:48s} hold {h:3d}d n={v['trades']:5d} avg {v['avg_bps']:6d}bps t={v['t']:5.2f} beat {v['beat']:.0%} {yrs}", flush=True)

buys = df[df["side"] == "P"]
sells = df[df["side"] == "S"]
# cluster: signal on the filing of the Nth different member within 30 days
sig = []
for t, g in buys.sort_values("filed").groupby("ticker"):
    seen = []
    for _, r in g.iterrows():
        seen = [(m, d) for m, d in seen if (r["filed"] - d).days <= 30 and m != r["member"]] + [(r["member"], r["filed"])]
        if len({m for m, _ in seen}) >= 2:
            sig.append(r)
evaluate(pd.DataFrame(sig), "2+ different members bought within 30 days")
sig3 = []
for t, g in buys.sort_values("filed").groupby("ticker"):
    seen = []
    for _, r in g.iterrows():
        seen = [(m, d) for m, d in seen if (r["filed"] - d).days <= 30 and m != r["member"]] + [(r["member"], r["filed"])]
        if len({m for m, _ in seen}) >= 3:
            sig3.append(r)
if sig3:
    evaluate(pd.DataFrame(sig3), "3+ different members bought within 30 days")
evaluate(sells, "members SELLING (result = stock minus SPY; negative is 'lags')", sign=1)
evaluate(sells, "SHORTING what members sold (sign flipped, no borrow fee)", sign=-1)
json.dump(res, open("research_congress2.json", "w"), indent=1)
