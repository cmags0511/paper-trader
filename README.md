# paper-trader

Practice stock trading with **fake money**. Nothing here connects to a broker or can place a real trade.

## What's in here

| File | What it does |
| --- | --- |
| `paper_trader.py` | A practice trading bot. Starts with $10,000 of pretend cash, buys and sells by a simple rule, and shows how it did compared with just holding the stocks. |
| `sp500_picker.py` | Scans the S&P 500 daily and holds the 10 best-ranked stocks. |
| `backtest_sma.py` | Tests one trading idea (moving averages) on past prices and compares it with just holding. |

## Set up (one time)

1. Install Python from https://www.python.org/downloads (on Windows, tick "Add Python to PATH").
2. Open a terminal (Windows: Start, type `cmd`. Mac: Cmd+Space, type `Terminal`).
3. Go to this folder, for example `cd Documents/paper-trader`.
4. Run: `pip install -r requirements.txt`

## Try it

Practice run with made-up prices (no internet needed):

    python paper_trader.py replay --demo

Replay real history day by day:

    python paper_trader.py replay --tickers AAPL MSFT NVDA JPM --years 3 --strategy voltarget

Try the S&P 500 picker on made-up prices:

    python sp500_picker.py replay --demo

Keep a live practice portfolio (run once after each market close):

    python paper_trader.py daily --tickers AAPL MSFT NVDA JPM --strategy voltarget

Test the moving-average idea on past prices:

    python backtest_sma.py

On a Mac you may need `python3` instead of `python`.

## The strategies

- `hold`: own everything equally and never sell. This is the benchmark to beat.
- `voltarget`: own less of a stock when its price is swinging a lot.
- `sma`: own a stock only while its 50-day average is above its 200-day average.
- `trend200`: own a stock only while its price is above its 200-day average.

## What the research found

In tests on 484 S&P 500 stocks over about 3 years, none of these rules beat simply holding on a risk-adjusted basis. `voltarget` had smaller drops but lower gains. Treat this as a tool for learning and practice, not a way to make money.

## Limits

Prices come from Yahoo Finance through the `yfinance` package, so they can be delayed or occasionally wrong. Results ignore taxes. Past results do not predict future results. This is not financial advice.

## Running automatically every day (real prices)

The file `.github/workflows/daily.yml` tells GitHub to run two practice portfolios every weekday after the market closes. Each starts with $10,000 of fake cash:

1. **Original 10 (buy and hold)**: buys Apple, Microsoft, Nvidia, Amazon, Google, Meta, JPMorgan, Goldman Sachs, Exxon and Costco once and never sells. Saved in `state_hold.json`.
2. **Picker A (active rotation)** (`sp500_picker.py --rotate`): holds 20 stocks and never sells because a stock fell. It swaps a holding for a stock whose 6-month gain is at least 25 points higher. (The old version, which held 10 and sold on weakness, is saved in `state_picker_v1.json`.) Older description of the first version:
   **S&P 500 picker**: looks at all ~500 S&P 500 stocks every day and holds only 10 at a time. It only considers stocks over $10 that trade at least $20 million a day and sit above their 100-day average, and ranks them by 6-month gain divided by bumpiness. It sells a stock if it falls 15% from its high, drops below its 100-day average, or falls out of the top 40. Empty slots are filled from the top 20. Saved in `state_picker.json`.

The picker's rules are a simple experiment, not a proven winner. Earlier tests found simple rules rarely beat holding. The stock list is today's S&P 500, so the picker cannot be fairly back-tested on old data.

To start it: open the repo on github.com, click the **Actions** tab, pick **Daily paper trade and website**, and click **Run workflow**.

## The dashboard website

`index.html` shows both portfolios with charts, the picker's top-ranked stocks, and every trade with the reason. It refreshes itself every few minutes.

One-time setup on github.com:
1. Settings, then **Pages**, then under "Build and deployment" set **Source** to **GitHub Actions**.
2. GitHub Pages is free for **public** repos only. The portfolios are fake money, so public is harmless. Settings, **General**, bottom, **Change visibility**.
3. Run **Daily paper trade and website** once. The link to your site appears at the end of the run.

## Daily review and research

- `review.py` runs after each daily trade and writes `review.json`: which closed trades made or lost money, which sell rule is helping, and stocks bought back right after being sold. It only reports. It waits for 30 closed trades before suggesting any rule change.
- `research.py` tests many rule versions on about 5 years of past prices, scored on two separate halves of the period (`research_results.json`, `research_log.txt`). Picker B (`state_pickerb.json`) is the leading idea from that test, running as a separate portfolio so it is proven on new days, not just old ones. The past-price test uses today's S&P 500 list, which flatters stock pickers.

`research_rotation.py` tested the active-rotation idea on past prices (`research_rotation.json`). Fewer stocks scored higher in the past test, but that is partly luck and today's-members bias, so picker A holds 20.

## The AI agent (reinforcement learning)

`finrl_agent.py` is a fourth fake-money portfolio. A reinforcement-learning program (PPO, the method the FinRL project uses, built with stable-baselines3) learns on past prices how to split money between 30 big US stocks and cash. GitHub trains it (`finrl_train.yml`, monthly or when the file changes) and saves `finrl_policy.npz`; the daily run then uses it without needing heavy software. `finrl_eval.json` shows how it did on the last year it was not trained on. In the first test it made about 0.5% against 14.2% for simply holding all 30 stocks, so treat it as an experiment.

If a daily run happens before the market closes, the bots use the previous day's close instead of skipping the day.

## Day-trading research

`research_daytrade.py` tested 25 intraday strategies (opening-range breakouts, gap trades, end-of-day momentum, dip buying; long and short; flat every night) on about 2 years of 1-hour prices for 50 liquid stocks (`research_daytrade.json`, `research_daytrade_log.txt`). After trading costs almost all of them lost money, and the best were about break-even (+1% a year at 0.03% cost per trade, negative at 0.10%). The 5-minute test covers only about 10 usable days, so it proves nothing either way. No day-trading portfolio was added because nothing tested had an edge.

## Long-history day-trading test (Alpaca data)

`research_sip_long.py` repeated the stocks-in-play test on 3 years of real 5-minute prices (full-market data from Alpaca's free plan, keys stored as GitHub secrets) for the 100 most-traded S&P 500 stocks: about 14,800 trades per variant. After a 0.03% cost per trade the unusual-volume filter was about break-even (-0.8 to -1.8 basis points per trade) and slightly better than random stock picks (-2.4 to -2.7). It lost money in 2024 and 2025 and made money in 2026, and it was clearly negative at a 0.10% cost. No durable edge was found. The Alpaca helper (`alpaca_data.py`) can feed future tests.

## Earnings-jump portfolio (fake money)

`earnings_bot.py` buys an S&P 500 stock that jumps 6% or more at the open on its earnings report and closes up that day, holds it 20 trading days, then sells. 5% of the account per position, up to 20 at once, 0.05% cost each way. Earnings times come from SEC EDGAR; prices from Alpaca. Past-price tests (`research_events.py`) showed a small edge, but many variations were tried, so this live run is the real test. It starts empty and only trades new jumps from Dec 22, 2026 on.

## Crypto tab (fake money)

`crypto_bot.py` runs seven fake-money crypto portfolios on Alpaca daily prices (10 big coins): hold Bitcoin, hold Solana, hold 10 coins equally, and a trend follower that owns a coin only while its price is above its 50-day average. 0.25% cost per trade. They started Dec 23, 2026. Past-price results are in `research_crypto.py`: trend rules on all 10 coins did worse than holding them, but Bitcoin held only above its 200-day average beat holding Bitcoin with a smaller drop (one asset, one cycle, so treat it as a test). That rule is the fifth portfolio.

Higher-risk past-price tests (`research_crypto2.py`): a breakout rule on 10 coins (about +32%/yr, worst drop 40%) was the best; leverage lost money; all-in on the 30-day winner made about +49%/yr but with a 96% worst drop. The breakout and all-in portfolios were added as live fake-money tests.

## Copy Congress portfolio and S&P 500 benchmark (fake money)

`congress_bot.py` buys a stock at the close after a House member's filing shows a purchase of $50,000 or more, holds it 60 trading days, 3% per position. Past-price tests (`research_congress.py`, `research_congress2.py`: 13,000+ purchases, 2019 to 2026) found this does not reliably beat the S&P 500, so it is expected to lag; it is here as a live check. `state_spy.json` is a plain buy-and-hold S&P 500 index fund, the fair yardstick for every other portfolio. House only (Senate filings need a click-through).
