"""
Reinforcement-learning stock agent (FAKE money, no broker). Same method the FinRL project uses:
a PPO agent (stable-baselines3) learns, by trial and error on past prices, how to split money
between 30 big US stocks and cash each day. This is our own small version rather than the
`finrl` package, because that package pulls in many extra dependencies that break easily.

    python finrl_agent.py train          (run by GitHub Actions; trains and saves the policy)
    python finrl_agent.py daily          (one paper-trading day with the saved policy; no torch needed)
    python finrl_agent.py train --demo   (made-up prices, checks the code runs)

Honest limits: agents like this often memorize the past and then do worse on new days. The
"holdout" test below shows how it did on the last year it was NOT trained on. The real test is
the live fake-money run.
"""
import argparse
import json
import os
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd

TICKERS = ["AAPL", "AMGN", "AMZN", "AXP", "BA", "CAT", "CRM", "CSCO", "CVX", "DIS", "GS", "HD",
           "HON", "IBM", "JNJ", "JPM", "KO", "MCD", "MMM", "MRK", "MSFT", "NKE", "NVDA", "PG",
           "SHW", "TRV", "UNH", "V", "VZ", "WMT"]
COST = 0.001
POLICY_FILE = "finrl_policy.npz"
EVAL_FILE = "finrl_eval.json"
STATE_FILE = "state_finrl.json"
HOLDOUT_DAYS = 252
TRADE_BAND = 0.02        # live bot ignores weight changes smaller than 2 points
WARM = 64


# ---------- data and features ----------
def get_prices(years, demo):
    if demo:
        rng = np.random.default_rng(1)
        idx = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=int(years * 252))
        data = {t: 100 * np.exp(np.cumsum(rng.normal(rng.uniform(0, 0.0006), rng.uniform(0.01, 0.025), len(idx))))
                for t in TICKERS}
        return pd.DataFrame(data, index=idx)
    import time

    import yfinance as yf
    df = pd.DataFrame()
    for attempt in range(4):
        # first try all together, then re-ask only for the stocks that failed
        want = [t for t in TICKERS if t not in df.columns or df[t].isna().iloc[-1]]
        if not want:
            break
        part = yf.download(want, period=f"{years}y", auto_adjust=True, progress=False, threads=False)["Close"]
        if isinstance(part, pd.Series):
            part = part.to_frame(want[0])
        part = part.ffill().dropna(how="all")
        df = part if df.empty else df.drop(columns=[c for c in part.columns if c in df.columns]).join(part, how="outer")
        time.sleep(5 * (attempt + 1))
    df = df.sort_index().ffill()
    missing = [t for t in TICKERS if t not in df.columns or df[t].isna().iloc[-1]]
    if missing:
        raise SystemExit(f"Missing prices for {missing}")
    return df[TICKERS]


def features(close):
    """(days, stocks, 6) array of simple past-only signals, scaled to roughly -1..1."""
    f = [close.pct_change(1) * 20, close.pct_change(5) * 8, close.pct_change(21) * 4,
         close.pct_change(63) * 2, (close / close.rolling(50).mean() - 1) * 4,
         close.pct_change().rolling(21).std() * 30]
    x = np.stack([d.values for d in f], axis=-1)
    return np.clip(np.nan_to_num(x), -3, 3).astype(np.float32)


def softmax(a):
    a = np.clip(a, -5, 5)
    e = np.exp(a - a.max())
    return e / e.sum()


# ---------- trading environment ----------
def make_env(X, R, episode_len=None, seed=0):
    import gymnasium as gym
    from gymnasium import spaces

    n = R.shape[1]

    class TradeEnv(gym.Env):
        def __init__(self):
            self.observation_space = spaces.Box(-10, 10, shape=(n * X.shape[2] + n + 1,), dtype=np.float32)
            self.action_space = spaces.Box(-5, 5, shape=(n + 1,), dtype=np.float32)
            self.rng = np.random.default_rng(seed)
            self.T = len(R)

        def _obs(self):
            return np.concatenate([X[self.t].ravel(), self.w]).astype(np.float32)

        def reset(self, seed=None, options=None):
            L = episode_len or self.T - 1
            self.t = 0 if not episode_len else int(self.rng.integers(0, max(self.T - L - 1, 1)))
            self.end = min(self.t + L, self.T - 1)
            self.w = np.zeros(n + 1, dtype=np.float32)
            self.w[-1] = 1.0
            self.equity = 1.0
            self.curve = [1.0]
            return self._obs(), {}

        def step(self, action):
            w_new = softmax(np.asarray(action, dtype=np.float64))
            cost = COST * np.abs(w_new - self.w).sum()
            r = np.concatenate([R[self.t], [0.0]])          # tomorrow's move for each stock; cash flat
            port = float((w_new * r).sum()) - cost
            self.w = (w_new * (1 + r) / (1 + (w_new * r).sum())).astype(np.float32)
            self.equity *= 1 + port
            self.curve.append(self.equity)
            self.t += 1
            done = self.t >= self.end
            return self._obs(), float(np.log(max(1 + port, 1e-6)) * 100), done, False, {}

    return TradeEnv()


def curve_stats(curve):
    c = pd.Series(curve)
    r = c.pct_change().dropna()
    return {"return_pct": round((c.iloc[-1] / c.iloc[0] - 1) * 100, 1),
            "worst_drop_pct": round(float((c / c.cummax() - 1).min()) * 100, 1),
            "sharpe": round(float(r.mean() / r.std() * np.sqrt(252)), 2) if r.std() > 0 else 0.0}


def run_policy(env, model):
    obs, _ = env.reset()
    done = False
    while not done:
        act, _ = model.predict(obs, deterministic=True)
        obs, _, done, _, _ = env.step(act)
    return env.curve


def train_model(X, R, steps):
    from stable_baselines3 import PPO
    env = make_env(X, R, episode_len=252)
    model = PPO("MlpPolicy", env, seed=0, n_steps=1024, batch_size=128, learning_rate=3e-4,
                ent_coef=0.01, verbose=0, device="cpu")
    model.learn(total_timesteps=steps)
    return model


def export_policy(model, path, extra):
    sd = {k: v.detach().cpu().numpy() for k, v in model.policy.state_dict().items()}
    np.savez(path, W0=sd["mlp_extractor.policy_net.0.weight"], b0=sd["mlp_extractor.policy_net.0.bias"],
             W1=sd["mlp_extractor.policy_net.2.weight"], b1=sd["mlp_extractor.policy_net.2.bias"],
             Wa=sd["action_net.weight"], ba=sd["action_net.bias"], tickers=np.array(TICKERS), **extra)


def np_action(pol, obs):
    h = np.tanh(pol["W0"] @ obs + pol["b0"])
    h = np.tanh(pol["W1"] @ h + pol["b1"])
    return pol["Wa"] @ h + pol["ba"]


def train(demo, steps):
    close = get_prices(6, demo)
    X = features(close)[WARM:]
    R = (close.shift(-1) / close - 1).fillna(0).values[WARM:]
    days = len(R)
    print(f"{close.shape[1]} stocks, {days} usable days, {close.index[WARM].date()} to {close.index[-1].date()}")
    # 1) honest check: train on everything except the last year, then test on that last year
    cut = days - HOLDOUT_DAYS
    m1 = train_model(X[:cut], R[:cut], steps)
    test = curve_stats(run_policy(make_env(X[cut:], R[cut:]), m1))
    ew = curve_stats(list((1 + pd.DataFrame(R[cut:]).mean(axis=1)).cumprod()))
    print("Holdout (last year, never seen in training):", test, "| equal-weight 30 stocks:", ew)
    # 2) the model used for live fake trading: trained on all days
    m2 = train_model(X, R, steps)
    export_policy(m2, POLICY_FILE, {"trained_through": str(close.index[-1].date()), "steps": steps})
    # sanity check: the numpy copy of the policy must agree with the real model
    pol = np.load(POLICY_FILE)
    env = make_env(X[-300:], R[-300:])
    obs, _ = env.reset()
    for _ in range(20):
        a_np = np_action(pol, obs)
        a_sb, _ = m2.predict(obs, deterministic=True)
        assert np.allclose(np.clip(a_np, -5, 5), a_sb, atol=1e-4), "numpy policy differs from model"
        obs, _, _, _, _ = env.step(a_sb)
    print("numpy policy matches the trained model")
    if not demo:
        json.dump({"trained_through": str(close.index[-1].date()), "steps": steps,
                   "holdout_period": [str(close.index[WARM + cut].date()), str(close.index[-1].date())],
                   "holdout": test, "equal_weight_same_period": ew}, open(EVAL_FILE, "w"), indent=1)


# ---------- live paper trading ----------
def daily(demo):
    if not os.path.exists(POLICY_FILE):
        print("No trained policy yet; skipping.")
        return
    pol = np.load(POLICY_FILE)
    tickers = [str(t) for t in pol["tickers"]]
    close = get_prices(2, demo)[tickers]
    while not demo and len(close) > 1 and (close.iloc[-1] == close.iloc[-2]).mean() > 0.9:
        print(f"Dropping {close.index[-1].date()}: prices are a copy of the day before.")
        close = close.iloc[:-1]
    if not demo:
        now = datetime.now(ZoneInfo("America/New_York"))
        if str(close.index[-1].date()) == str(now.date()) and (now.hour, now.minute) < (16, 30):
            print("Market not closed yet; using yesterday's close instead.")
            close = close.iloc[:-1]
    date, px = close.index[-1], close.iloc[-1]
    state = json.load(open(STATE_FILE)) if os.path.exists(STATE_FILE) else \
        {"cash": 10000.0, "shares": {}, "last_date": None, "trades": [], "equity": []}
    if state["last_date"] == str(date.date()):
        print(f"Already ran for {date.date()}.")
        return
    eq = state["cash"] + sum(sh * px[t] for t, sh in state["shares"].items())
    w_cur = np.array([state["shares"].get(t, 0.0) * px[t] / eq for t in tickers] + [state["cash"] / eq])
    obs = np.concatenate([features(close)[-1].ravel(), w_cur]).astype(np.float32)
    w_tgt = softmax(np_action(pol, obs))
    orders = [(t, (w_tgt[i] - w_cur[i]) * eq) for i, t in enumerate(tickers)
              if abs(w_tgt[i] - w_cur[i]) > TRADE_BAND]
    for t, dollars in sorted(orders, key=lambda o: o[1]):          # sells first
        i = tickers.index(t)
        if dollars < 0:
            qty = min(-dollars / px[t], state["shares"].get(t, 0.0))
            state["shares"][t] = state["shares"].get(t, 0.0) - qty
            state["cash"] += qty * px[t] * (1 - COST)
            side = "SELL"
        else:
            spend = min(dollars, state["cash"] / (1 + COST))
            if spend < 1:
                continue
            qty = spend / px[t]
            state["shares"][t] = state["shares"].get(t, 0.0) + qty
            state["cash"] -= spend * (1 + COST)
            side = "BUY"
        if state["shares"][t] < 1e-9:
            state["shares"].pop(t)
        state["trades"].append({"date": str(date.date()), "side": side, "ticker": t, "shares": round(qty, 4),
                                "price": round(float(px[t]), 2),
                                "why": f"model target {w_tgt[i]:.1%} of the portfolio (was {w_cur[i]:.1%})"})
    state["prices"] = {t: float(px[t]) for t in tickers}
    state["target"] = {t: round(float(w_tgt[i]), 4) for i, t in enumerate(tickers)} | {"CASH": round(float(w_tgt[-1]), 4)}
    state["last_date"] = str(date.date())
    state["equity"].append([str(date.date()), round(float(state["cash"] + sum(sh * px[t] for t, sh in state["shares"].items())), 2)])
    json.dump(state, open(demo and "/tmp/state_finrl_demo.json" or STATE_FILE, "w"), indent=1)
    print(f"Value ${state['equity'][-1][1]:,.2f}; {len(orders)} orders; cash target {w_tgt[-1]:.1%}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=["train", "daily"])
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--steps", type=int, default=150_000)
    a = ap.parse_args()
    if a.mode == "train":
        train(a.demo, 3000 if a.demo else a.steps)
    else:
        daily(a.demo)


if __name__ == "__main__":
    main()
