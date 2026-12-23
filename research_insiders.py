"""
Insider-buying research (fake money, past prices only).

Question: after company insiders (officers, directors) buy their own stock on the open market,
does the stock beat the S&P 500 over the next 20-40 trading days?

Data: SEC "Insider Transactions Data Sets" (free quarterly files built from Form 4 filings) and
Alpaca daily prices. Only open-market purchases (transaction code P) count. Entry is at the close of
the first trading day AFTER the filing became public. Costs 0.05% per side. Result is the stock's
return minus the S&P 500's over the same days. A stock can only re-enter 20 trading days after its
last signal, so overlapping signals are not double counted.

Honest limits: today's S&P 500 list (survivors), many variants tried, results shown by year.

    python research_insiders.py
"""
import io
import json
import time
import zipfile

import numpy as np
import pandas as pd
import requests

import alpaca_data as ad
import sp500_picker as sp

UA = {"User-Agent": "Mozilla/5.0 (paper-trader research project) research@example.com"}
START = "2018-12-01"
COST = 0.0005
HOLDS = (20, 40)
BASE = "https://www.sec.gov/files/structureddata/data/insider-transactions-data-sets/{y}q{q}_form345.zip"


def load_quarter(y, q):
    r = None
    for attempt in range(3):
        r = requests.get(BASE.format(y=y, q=q), headers=UA, timeout=120)
        if r.status_code == 200:
            break
        if r.status_code == 404:
            return None
        time.sleep(5)
    if r is None or r.status_code != 200:
        print("quarter", y, q, "status", getattr(r, "status_code", None), flush=True)
        return None
    z = zipfile.ZipFile(io.BytesIO(r.content))
    rd = lambda n, cols: pd.read_csv(z.open(n), sep="\t", dtype=str, usecols=lambda c: c in cols, low_memory=False)
    sub = rd("SUBMISSION.tsv", {"ACCESSION_NUMBER", "FILING_DATE", "ISSUERTRADINGSYMBOL", "DOCUMENT_TYPE"})
    own = rd("REPORTINGOWNER.tsv", {"ACCESSION_NUMBER", "RPTOWNERCIK", "RPTOWNER_RELATIONSHIP", "RPTOWNER_TITLE"})
    tr = rd("NONDERIV_TRANS.tsv", {"ACCESSION_NUMBER", "TRANS_CODE", "TRANS_SHARES", "TRANS_PRICEPERSHARE", "TRANS_ACQUIRED_DISP_CD"})
    tr = tr[(tr["TRANS_CODE"] == "P")]
    tr = tr.assign(value=pd.to_numeric(tr["TRANS_SHARES"], errors="coerce") * pd.to_numeric(tr["TRANS_PRICEPERSHARE"], errors="coerce"))
    tr = tr.groupby("ACCESSION_NUMBER", as_index=False)["value"].sum()
    own = own.drop_duplicates("ACCESSION_NUMBER")
    m = tr.merge(sub, on="ACCESSION_NUMBER").merge(own, on="ACCESSION_NUMBER", how="left")
    m["filed"] = pd.to_datetime(m["FILING_DATE"], format="%d-%b-%Y", errors="coerce")
    return m


def main():
    if not ad.have_keys():
        raise SystemExit("No Alpaca keys in the environment.")
    tickers = sp.get_sp500()
    tset = {t.upper() for t in tickers}
    parts = []
    for y in range(2019, 2027):
        for q in range(1, 5):
            m = load_quarter(y, q)
            if m is not None:
                parts.append(m)
                print(f"{y}q{q}: {len(m)} purchase filings", flush=True)
    ev = pd.concat(parts)
    ev["t"] = ev["ISSUERTRADINGSYMBOL"].str.upper().str.replace(".", "-", regex=False)
    ev = ev[ev["t"].isin(tset) & ev["filed"].notna() & (ev["value"] > 0)]
    rel = ev["RPTOWNER_RELATIONSHIP"].fillna("").str.lower()
    title = ev["RPTOWNER_TITLE"].fillna("").str.lower()
    ev["exec"] = rel.str.contains("officer") | rel.str.contains("director")
    ev["ceocfo"] = title.str.contains("chief exec|ceo|chief fin|cfo|president")
    print(f"{len(ev)} open-market purchase filings by S&P 500 insiders")

    px = {}
    for i in range(0, len(tickers), 50):
        grp = tickers[i:i + 50] + (["SPY"] if i == 0 else [])
        for t, d in ad.get_bars(grp, "1Day", START + "T00:00:00Z", rth_only=False).items():
            d.index = pd.to_datetime(d.index.date)
            px[t] = d
    spy = px["SPY"]["Close"]
    days = spy.index

    def run(sel, name, rows):
        sig = sel.sort_values("filed")
        last = {}
        out = []
        for _, r in sig.iterrows():
            t = r["t"]
            if t not in px:
                continue
            i = int(days.searchsorted(r["filed"], side="right"))       # first session after the filing date
            if i >= len(days) - max(HOLDS) - 1 or i < 1:
                continue
            if t in last and i - last[t] < 20:
                continue
            c = px[t]["Close"].reindex(days).values
            if np.isnan(c[i]):
                continue
            last[t] = i
            row = {"y": days[i].year}
            for h in HOLDS:
                if not np.isnan(c[i + h]):
                    row[h] = (c[i + h] / c[i] - 1) - (spy.values[i + h] / spy.values[i] - 1) - 2 * COST
            out.append(row)
        for h in HOLDS:
            s = pd.Series([o[h] for o in out if h in o], dtype=float)
            ys = pd.Series([o["y"] for o in out if h in o])
            if len(s) < 30:
                continue
            yrs = {str(y): round(float(g.mean()) * 1e4) for y, g in s.groupby(ys.values)}
            v = {"trades": int(len(s)), "avg_net_bps": round(float(s.mean()) * 1e4, 1),
                 "t_stat": round(float(s.mean() / s.std() * np.sqrt(len(s))), 2), "hit": round(float((s > 0).mean()), 2), "by_year_bps": yrs}
            rows[f"{name} hold {h}d"] = v
            print(f"{name:40s} hold {h:2d}d n={v['trades']:5d} avg {v['avg_net_bps']:7.1f}bps t={v['t_stat']:5.2f} hit {v['hit']:.0%} years {yrs}", flush=True)

    res = {}
    run(ev[ev["exec"]], "any officer/director purchase", res)
    run(ev[ev["exec"] & (ev["value"] >= 100_000)], "purchase of $100k or more", res)
    run(ev[ev["exec"] & (ev["value"] >= 500_000)], "purchase of $500k or more", res)
    run(ev[ev["ceocfo"] & (ev["value"] >= 100_000)], "CEO/CFO/president buys $100k or more", res)
    # cluster: a second different insider buys the same stock within 30 days
    e = ev[ev["exec"]].sort_values("filed")
    first = []
    for t, g in e.groupby("t"):
        g = g.drop_duplicates("RPTOWNERCIK") if "RPTOWNERCIK" in g else g
        dates = g["filed"].tolist()
        for k in range(1, len(dates)):
            if (dates[k] - dates[k - 1]).days <= 30 and (dates[k] - dates[0]).days >= 0:
                first.append(g.iloc[k])
    if first:
        run(pd.DataFrame(first), "cluster: 2+ insiders within 30 days", res)
    json.dump(res, open("research_insiders.json", "w"), indent=1)


if __name__ == "__main__":
    main()
