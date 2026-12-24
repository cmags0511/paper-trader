"""
Crypto paper bots (FAKE money, no exchange). Seven portfolios start with $10,000 each:

  btc     buy Bitcoin once and hold
  sol     buy Solana once and hold
  hold10  buy 10 big coins equally once and hold
  breakout  buys a coin when it makes a 20-day high, sells on a 10-day low (10% each, 10 coins)
  top1    puts everything in whichever of the 10 coins gained the most over 30 days (high risk)
  btc200  hold Bitcoin only while it is above its 200-day average, otherwise cash
  trend   each day, own a coin only while its price is above its own 50-day average
          (10% of the account per coin, the rest stays in cash). Sells when it falls below.

Cost: 0.25% on every buy and sell (typical for a US crypto exchange). Prices: Alpaca crypto daily
bars (free, 24/7). A "day" is one completed daily bar; the run uses the last finished one.

    python crypto_bot.py daily          # writes state_crypto_<name>.json
    python crypto_bot.py daily --demo   # synthetic prices, for testing the logic
"""
import argparse
import json
import os
from datetime import datetime, timedelta, timezone

import numpy as np
import pandas as pd
import requests

COINS = ["BTC", "ETH", "SOL", "XRP", "DOGE", "AVAX", "LINK", "LTC", "DOT", "BCH"]
NAMES = ["btc", "sol", "hold10", "trend", "btc200", "breakout", "top1"]
COST = 0.0025
MA = 50
URL = "https://data.alpaca.markets/v1beta3/crypto/us/bars"


def fetch(days=270):
    headers = {}
    if os.environ.get("APCA_API_KEY_ID") and os.environ.get("APCA_API_SECRET_KEY"):
        headers = {"APCA-API-KEY-ID": os.environ["APCA_API_KEY_ID"], "APCA-API-SECRET-KEY": os.environ["APCA_API_SECRET_KEY"]}
    start = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT00:00:00Z")
    p = {"symbols": ",".join(c + "/USD" for c in COINS), "timeframe": "1Day", "start": start, "limit": 10000}
    rows = {c + "/USD": [] for c in COINS}
    while True:
        r = requests.get(URL, headers=headers, params=p, timeout=60)
        if r.status_code != 200:
            raise RuntimeError(f"Alpaca crypto error {r.status_code}: {r.text[:200]}")
        js = r.json()
        for s, b in (js.get("bars") or {}).items():
            rows[s].extend(b)
        if not js.get("next_page_token"):
            break
        p["page_token"] = js["next_page_token"]
    now = datetime.now(timezone.utc)
    out = {}
    for s, b in rows.items():
        if not b:
            continue
        d = pd.DataFrame(b)
        ts = pd.to_datetime(d["t"], utc=True)
        d = d[ts + pd.Timedelta(days=1) <= now]               # drop the bar that is still forming
        ts = ts[d.index]
        out[s.split("/")[0]] = pd.Series(d["c"].astype(float).values, index=[t.strftime("%Y-%m-%d") for t in ts])
    df = pd.DataFrame(out).sort_index().ffill()
    return df[~df.index.duplicated()]


def demo_prices():
    rng = np.random.default_rng(1)
    idx = [(datetime(2026, 8, 1) + timedelta(days=i)).strftime("%Y-%m-%d") for i in range(260)]
    return pd.DataFrame({c: 100 * np.exp(np.cumsum(rng.normal(0.001, 0.04, 260))) for c in COINS}, index=idx)


def equity_of(s):
    return s["cash"] + sum(sh * s["prices"].get(t, 0) for t, sh in s["shares"].items())


def buy(s, day, coin, amount, why):
    amount = min(amount, s["cash"] / (1 + COST))
    if amount < 5:
        return
    px = s["prices"][coin]
    sh = round(amount / px, 6)
    s["cash"] -= sh * px * (1 + COST)
    s["shares"][coin] = s["shares"].get(coin, 0) + sh
    s["trades"].append({"date": day, "side": "BUY", "ticker": coin, "shares": sh, "price": round(px, 4), "why": why})


def sell(s, day, coin, why):
    sh = s["shares"].pop(coin, 0)
    if sh <= 0:
        return
    px = s["prices"][coin]
    s["cash"] += sh * px * (1 - COST)
    s["trades"].append({"date": day, "side": "SELL", "ticker": coin, "shares": sh, "price": round(px, 4), "why": why})


def step(name, s, day, df, i):
    row = df.iloc[i]
    for c in COINS:
        if c in df.columns and not np.isnan(row[c]):
            s["prices"][c] = round(float(row[c]), 6)
    first = not s["trades"] and not s["shares"]
    if name in ("btc", "sol") and first:
        coin = "BTC" if name == "btc" else "SOL"
        buy(s, day, coin, s["cash"], "initial purchase; never sells")
    elif name == "hold10" and first:
        each = s["cash"] / len(COINS) / (1 + COST)
        for c in COINS:
            if c in s["prices"]:
                buy(s, day, c, each, "initial purchase; never sells")
    elif name == "trend" and i >= MA:
        ma = df[COINS].iloc[i - MA + 1:i + 1].mean()
        for c in COINS:
            if c not in s["prices"] or np.isnan(ma[c]):
                continue
            above = row[c] > ma[c]
            if above and c not in s["shares"]:
                buy(s, day, c, equity_of(s) / len(COINS), f"price {row[c]:,.2f} moved above its {MA}-day average {ma[c]:,.2f}")
            elif not above and c in s["shares"]:
                sell(s, day, c, f"price {row[c]:,.2f} fell below its {MA}-day average {ma[c]:,.2f}")
    elif name == "breakout" and i >= 21:
        for c in COINS:
            if c not in s["prices"] or c not in df.columns:
                continue
            hi, lo = df[c].iloc[i - 20:i].max(), df[c].iloc[i - 10:i].min()
            if row[c] > hi and c not in s["shares"]:
                buy(s, day, c, equity_of(s) / len(COINS), f"price {row[c]:,.2f} broke above its 20-day high {hi:,.2f}")
            elif row[c] < lo and c in s["shares"]:
                sell(s, day, c, f"price {row[c]:,.2f} fell below its 10-day low {lo:,.2f}")
    elif name == "top1" and i >= 30:
        gain = (df[COINS].iloc[i] / df[COINS].iloc[i - 30] - 1).dropna()
        best = gain.idxmax()
        if list(s["shares"]) != [best]:
            for c in list(s["shares"]):
                sell(s, day, c, f"{best} became the biggest 30-day winner ({gain[best] * 100:+.0f}%)")
            buy(s, day, best, s["cash"], f"biggest 30-day winner of the 10 coins ({gain[best] * 100:+.0f}%); everything goes in this one coin")
    elif name == "btc200" and i >= 200:
        ma = df["BTC"].iloc[i - 199:i + 1].mean()
        if row["BTC"] > ma and "BTC" not in s["shares"]:
            buy(s, day, "BTC", s["cash"], f"Bitcoin {row['BTC']:,.0f} moved above its 200-day average {ma:,.0f}")
        elif row["BTC"] <= ma and "BTC" in s["shares"]:
            sell(s, day, "BTC", f"Bitcoin {row['BTC']:,.0f} fell below its 200-day average {ma:,.0f}")
    s["equity"].append([day, round(equity_of(s), 2)])
    s["last_date"] = day


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["daily"])
    ap.add_argument("--demo", action="store_true")
    a = ap.parse_args()
    df = demo_prices() if a.demo else fetch()
    if len(df) < 201:
        raise SystemExit(f"Only {len(df)} days of prices; need 201.")
    for name in NAMES:
        path = f"/tmp/state_crypto_{name}.json" if a.demo else f"state_crypto_{name}.json"
        s = json.load(open(path)) if os.path.exists(path) else \
            {"cash": 10000.0, "shares": {}, "last_date": None, "trades": [], "equity": [], "prices": {}}
        days = list(df.index)
        todo = [d for d in days if s["last_date"] is None or d > s["last_date"]]
        if s["last_date"] is None:
            todo = todo[-1:]
        if a.demo and s["last_date"] is None:
            todo = days[MA:]                      # replay the whole fake history to test the logic
        for d in todo:
            step(name, s, d, df, days.index(d))
        s["trades"] = s["trades"][-300:]
        json.dump(s, open(path, "w"), indent=1)
        print(f"{name}: {s['last_date']} account ${equity_of(s):,.2f}, {len(s['shares'])} coins, {len(s['trades'])} trades")


if __name__ == "__main__":
    main()
