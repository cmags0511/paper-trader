"""
Tests ONE proposed rule change against the current live rules on ~5 years of past prices
(fake money, report only). Reads experiments/candidate.json, writes experiments/result.json.

candidate.json:  {"portfolio": "picker_a" | "picker_b", "changes": {"margin": 0.15}, "why": "..."}
"""
import json
import sys

import pandas as pd

import sp500_picker as sp
from research import WARM, picker_sim, score, stats
from research_rotation import rotation_sim

PICKER_A_KEYS = {"slots", "margin", "look", "skip", "need_up"}
PICKER_B_KEYS = {"ma", "rank", "stop", "look", "skip"}


def run(cfg, close, vol, spy):
    if cfg["type"] == "rotate":
        eq = rotation_sim(close, vol, dict(n=cfg["slots"], margin=cfg["margin"], look=cfg["look"],
                                           skip=cfg["skip"], need_up=cfg.get("need_up", True), rank="plain"))
    else:
        eq = picker_sim(close, vol, spy, dict(ma=cfg["ma"], rank="mom" if cfg.get("rank") == "plain" else "mom_risk",
                                              stop=cfg.get("stop"), mom_look=cfg["look"], mom_skip=cfg["skip"]))
    out = score(eq)
    out["last_60_days"] = stats(eq.iloc[-60:])
    return out


def main():
    cand = json.load(open("experiments/candidate.json"))
    cfg = json.load(open("strategy_config.json"))[cand["portfolio"]]
    allowed = PICKER_A_KEYS if cfg["type"] == "rotate" else PICKER_B_KEYS
    bad = set(cand["changes"]) - allowed
    if bad:
        raise SystemExit(f"not allowed to change {bad}")
    new = {**cfg, **cand["changes"]}
    close, vol = sp.download(sp.get_sp500() + ["SPY"], 6)
    spy = close["SPY"]
    stocks = [c for c in close.columns if c != "SPY"]
    cur, can = run(cfg, close[stocks], vol[stocks], spy), run(new, close[stocks], vol[stocks], spy)
    ok = (can["all"]["per_year"] >= cur["all"]["per_year"] + 3
          and can["first_half"]["per_year"] >= cur["first_half"]["per_year"] - 2
          and can["second_half"]["per_year"] >= cur["second_half"]["per_year"] - 2
          and can["all"]["worst_drop"] >= cur["all"]["worst_drop"] - 5)
    res = {"portfolio": cand["portfolio"], "why": cand.get("why", ""), "changes": cand["changes"],
           "current": cur, "candidate": can, "passes_bar": bool(ok),
           "bar": "candidate beats current by 3+ pts/yr overall, is not worse than current in either half "
                  "(2 pt slack), and its worst drop is no more than 5 pts deeper",
           "period": [str(close.index[WARM].date()), str(close.index[-1].date())]}
    json.dump(res, open("experiments/result.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
