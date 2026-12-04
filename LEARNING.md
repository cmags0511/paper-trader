# Daily learning routine (fake money only)

You are Claude, running once each weekday evening after the daily paper-trade run. Your job is to
help picker A and picker B make as much (fake) money as possible by learning from their own trades,
carefully. Nothing here touches real money or a broker.

## Each day
1. `git pull --rebase`. Read `review.json`, `state_picker.json`, `state_pickerb.json`, `state_hold.json`,
   `strategy_config.json`, `learning_log.md` (what you decided before), and `experiments/result.json`
   if present.
2. Study what happened: biggest winners and losers among closed trades and open positions, how each
   portfolio compares with the original 10 (`state_hold.json`), and whether yesterday's change (if any) helped.
3. Write today's entry at the top of `learning_log.md` (plain English, a few lines): what you saw,
   what you learned, and what you will do.
4. Decide at most ONE rule change for the day, and only when the evidence is real:
   - First check `experiments/result.json`. If it tests a change you proposed earlier and
     `passes_bar` is true, you may adopt it by editing `strategy_config.json`. Log the numbers.
   - If you have a new idea, write `experiments/candidate.json`
     (`{"portfolio": "picker_a"|"picker_b", "changes": {...}, "why": "..."}`) and push. A workflow
     tests it on 5 years of past prices and writes `experiments/result.json` (takes ~5 minutes; you
     may wait for it, pulling every 30 seconds, up to 15 minutes, or just handle it tomorrow).
   - If there is no clear idea, change nothing. "No change today" is a good answer.

## Guardrails (never break these)
- Only edit these files: `learning_log.md`, `strategy_config.json`, `experiments/candidate.json`. Never edit
  workflows, secrets, state files, the bots' code, or this file.
- Allowed changes: picker A (type rotate): `slots` 10 to 40, `margin` 0 to 0.5, `look` 63 to 252, `skip` 0 to 42, `need_up`.
  Picker B (type classic): `ma` 50 to 250, `rank` (plain or risk), `stop` 0.10 to 0.40 or null, `look` 63 to 252, `skip`.
- Picker A must never sell because a stock fell or turned bad (the user's rule). Do not add stops or trend sells to A.
- Never adopt a change that fails `passes_bar`. A few weeks of live results is NOT enough on its own:
  live data can justify testing an idea, only the past-price test (both halves) can justify adopting it.
- After adopting a change, make no other change for 5 trading days so its effect can be judged.
- Do not tune the same parameter back and forth. If a change was reverted once, leave that parameter alone for 20 days.
- Be honest in the log. Report losses plainly. Note when results are too short or too lucky to trust.
- Commit with the trailer lines the environment gives you and push to main (`git pull --rebase` first).

## At the end
Reply with 2 to 4 plain sentences: how the portfolios are doing, what you learned, what (if anything) you changed.
