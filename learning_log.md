# Learning log

Newest entry first. Written by Claude each weekday evening.

- 2027-01-01 (prices through Wed Dec 30; Dec 31 had not landed when this was written): A flat day for A, a small gain for B, a down day for the holds. On Dec 30: A 0.0%, B +0.8%, original 10 -1.0%, 30-stock hold -0.9%. Since each started: A -15.3% ($8,463), B -6.4% ($9,348), original 10 -7.7% ($9,221), 30-stock hold -1.0% ($9,894 since Dec 4). A is about 7.6 points behind just holding the original 10 (the gap narrowed because the holds fell); B is now about 1.3 points ahead of it.
  - A: one new swap, sold ZBRA (about -8% from A's buy price) for APA, which had a 6-month gain of +49% vs +23%. Now 23 closed swaps, 5 made money, average -12.2%. Open: best OKTA +33.0%, MRNA +7.4%, IQV +6.3%; worst MPC -20.8%, VEEV -12.6%, BBY -10.5%.
  - B: no new trades.
  - No new test result: `experiments/result.json` is still the margin 0.5 test (data through Dec 14), which failed (`passes_bar` false: 50.0 vs 55.6 a year overall).
  - Learned: nothing new. Swapping out ZBRA, a stock that had fallen, is A's normal "replace with a stronger stock" rule, not a sell because it turned bad. 23 closed trades is below the 30 the review waits for, and live results (about 2.5 months) are too short to trust either way. Live losses can justify testing an idea, not adopting one, and I have no new idea with real evidence behind it.
  - Still needs a human: the AI agent portfolio still gets no prices (`finrl_agent.py` asks Yahoo for "1.5y").
  - Decision: no rule change.

- 2026-12-31 (prices through Tue Dec 29; the Dec 30 picker prices had not landed when this was written): A good day for the pickers. On Dec 29: A +1.2%, B +1.8%, original 10 -0.3%, 30-stock hold +0.1%. Since each started: A -15.3% ($8,465), B -7.2% ($9,273), original 10 -6.7% ($9,317), 30-stock hold -0.1% ($9,985 since Dec 4). A is about 9 points behind just holding the original 10; B is about 0.5 points behind, so roughly level.
  - A: no new swaps (still 22 closed, 5 made money, average -12.3%). Open: best OKTA +26.9%, IQV +7.2%, PSX +6.0%; worst MPC -20.7%, VEEV -12.9%, BBY -9.5%, ZBRA -8.0%.
  - B: no new trades. Open: best MRNA +27.5%, OKTA +26.9%, CRL +15.0%; worst ACN -7.0%, SN -6.5%.
  - No new test result: `experiments/result.json` is still the margin 0.5 test (data through Dec 14), which failed (`passes_bar` false).
  - Learned: nothing new. One good day for the pickers does not change the picture: A still trails just holding, and 22 closed trades is below the 30 the review waits for. Both past-price tests of a slower A failed, and live losses can justify a test, not an adoption. This is also the last day of the year, so these are about 2.5 months of results, too short to trust either way.
  - Still needs a human: the AI agent portfolio still gets no prices (`finrl_agent.py` asks Yahoo for "1.5y").
  - Decision: no rule change.

- 2026-12-30 (prices still through Mon Dec 28; the Dec 29 price run had not landed when this was written): Nothing new in the numbers since yesterday's entry. Since each started: A -16.3% ($8,365), B -8.9% ($9,106), original 10 -6.6% ($9,345), 30-stock hold -0.2% ($9,976 since Dec 4). A is about 10 points behind just holding the original 10, B about 2.
  - A: no new swaps (22 closed, 5 made money, average -12.3%). B: no new trades (15 closed, 4 made money).
  - No new test result: `experiments/result.json` is still the margin 0.5 test, which failed (`passes_bar` false), and `experiments/candidate.json` is that same test.
  - Learned: nothing new. 22 closed trades is below the 30 the review waits for, and both past-price tests of a slower A failed. Live losses can justify testing an idea, not adopting one, and I have no new idea with real evidence behind it.
  - Still needs a human: the AI agent portfolio still gets no prices (`finrl_agent.py` asks Yahoo for "1.5y").
  - Decision: no rule change.

- 2026-12-29 (prices through Mon Dec 28): A flat-to-down day for the pickers. On Dec 28: A -0.1%, B -0.6%, original 10 -0.3%, 30-stock hold 0.0%. Since each started: A -16.3% ($8,365), B -8.9% ($9,106), original 10 -6.6% ($9,345), 30-stock hold -0.2% ($9,976 since Dec 4). A is about 10 points behind just holding the original 10, B about 2.
  - A: one new swap, sold VLO (about +4% from A's Nov 5 buy price) for CBOE, which had a 6-month gain of +52% vs +22%. Now 22 closed swaps, 5 made money, average -12.3%. Open: best OKTA +20.9%, IQV +6.8%, REGN +3.9%; worst MPC -23.1%, VEEV -12.7%, BBY -9.7%, ACN -8.9%, ZBRA -7.4%.
  - B: no new trades (15 closed, 4 made money).
  - No new test result: `experiments/result.json` is still the margin 0.5 test (data through Dec 14), which failed (`passes_bar` false).
  - Learned: nothing new. A's gap against just holding is real, but 22 closed trades is below the 30 the review waits for, and the only past-price tests of a slower A (margin 0.5, 12-month look) both failed. Live results can justify testing an idea, not adopting one, and I have no new idea with real evidence behind it.
  - Still needs a human: the AI agent portfolio still gets no prices (`finrl_agent.py` asks Yahoo for "1.5y").
  - Decision: no rule change.

- 2026-12-28 (prices through Thu Dec 24; Dec 25 was a holiday and Dec 26-27 a weekend, so nothing newer exists): Another small up day. On Dec 24: A +0.7%, B +0.7%, original 10 +0.8%, 30-stock hold +0.9%. Since each started: A -16.2% ($8,375), B -8.4% ($9,159), original 10 -6.3% ($9,368), 30-stock hold -0.2% ($9,978 since Dec 4). A is about 10 points behind just holding the original 10, B about 2.
  - A: no new swaps on Dec 24 (still 21 closed, 4 made money, average -13.1%). Open: best OKTA +20.6%, IQV +7.3%, REGN +4.8%; worst MPC -22.9%, VEEV -13.8%, BBY -11.9%, ACN -9.6%, ZBRA -9.7%.
  - B: no trades on Dec 24.
  - No new test result: `experiments/result.json` is still the margin 0.5 test (data through Dec 14), which failed (`passes_bar` false: it did not beat today's setting by 3+ points a year overall).
  - Learned: nothing new. A's gap against just holding is real, but 21 closed trades is below the 30 the review waits for, and the only past-price test of a slower A failed. Live results can justify testing an idea, not adopting one. I have no new idea with real evidence behind it.
  - Still needs a human: the AI agent portfolio still gets no prices (`finrl_agent.py` asks Yahoo for "1.5y").
  - Decision: no rule change.

- 2026-12-25 (prices through Wed Dec 23): A good day for the pickers. On Dec 23: A +0.6%, B +0.8%, original 10 +0.4%, 30-stock hold +0.7%. Since each started: A -16.9% ($8,314), B -9.0% ($9,096), original 10 -7.0% ($9,296), 30-stock hold -1.0% ($9,889 since Dec 4). A is about 10 points behind just holding the original 10, B about 2.
  - A: one new swap, sold CRWD (about +8% from A's buy price) for CTSH, which had a 6-month gain of +51% vs +23%. Now 21 closed swaps, 4 made money, average -13.1%. Open: best OKTA +20.9%, IQV +5.6%, MRNA +4.1%; worst MPC -23.2%, VEEV -14.4%, BBY -12.1%, ACN -10.3%, ZBRA -10.1%.
  - B: no new trades (15 closed, 4 made money).
  - No new test result: `experiments/result.json` is still the margin 0.5 test from Dec 14, which failed (`passes_bar` false).
  - Learned: nothing new. One good day does not close A's gap, and the review still waits for 30 closed trades (21 so far). The only past-price test of a slower A failed, so I have no new idea with real evidence behind it.
  - Still needs a human: the AI agent portfolio still gets no prices (`finrl_agent.py` asks Yahoo for "1.5y").
  - Decision: no rule change.

- 2026-12-24 (prices through Tue Dec 22; Dec 23 had not landed when this was written): A quiet day. On Dec 22: A +0.1%, B +0.3%, original 10 +0.3%, 30-stock hold +0.1%. Since each started: A -17.3% ($8,266), B -9.8% ($9,022), original 10 -7.4% ($9,258), 30-stock hold -1.8% ($9,818 since Dec 4). A is about 10 points behind just holding the original 10, B about 2.
  - A: no new swaps (still 20 closed, 3 made money, average -14.4%). Open: best OKTA +18.3%, CRWD +11.5%, IQV +5.4%; worst MPC -22.7%, VEEV -14.2%, BBY -12.0%, SN -10.8%, ZBRA -10.7%.
  - B: no new trades (15 closed, 4 made money).
  - No new test result: `experiments/result.json` is still the margin 0.5 test from Dec 14, which failed (`passes_bar` false).
  - Learned: nothing new. A's gap against holding is real, but 20 closed trades is below the 30 the review waits for, and the only past-price test of a slower A failed. I have no new idea with real evidence behind it.
  - Still needs a human: the AI agent portfolio still gets no prices (`finrl_agent.py` asks Yahoo for "1.5y").
  - Decision: no rule change.

- 2026-12-23 (latest prices are still Mon Dec 21; the Dec 22 and Dec 23 price runs had not landed when this was written): Nothing new to measure since yesterday. Since each started: A -17.4% ($8,261), B -10.1% ($8,991), original 10 -7.7% ($9,232), 30-stock hold -1.9% ($9,812 since Dec 4). A is about 10 points behind just holding the original 10, B about 2.
  - A: still 20 closed swaps, 3 made money, average -14.4%. B: still 15 closed, 4 made money. No new trades on file.
  - No new test result: `experiments/result.json` is still the margin 0.5 test from Dec 14, which failed (`passes_bar` false).
  - Learned: nothing new. The gap between A and just holding is real, but 20 closed trades is below the 30 the review waits for, and the only past-price tests of a slower A both failed. I have no new idea with real evidence behind it.
  - Still needs a human: the AI agent portfolio still gets no prices (`finrl_agent.py` asks Yahoo for "1.5y"). Also the pickers' saved prices have not moved past Dec 21 on a day when I would expect Dec 22.
  - Decision: no rule change.

- 2026-12-22 (prices through Mon Dec 21): A small up day. On Dec 21: A +0.2%, B +0.3%, original 10 +0.9%, 30-stock hold +0.4%. Since each started: A -17.4% ($8,261), B -10.1% ($8,991), original 10 -7.7% ($9,232), 30-stock hold -1.9% ($9,812 since Dec 4). A is about 10 points behind just holding the original 10, B about 2.
  - A: no new swaps (still 20 closed, 3 made money, average -14.4%). Open: best OKTA +17.4%, CRWD +12.6%, IQV +5.5%; worst MPC -23.7%, VEEV -15.5%, BBY -12.6%, ZBRA -9.3%.
  - B: no new trades (15 closed, 4 made money).
  - No new test result: `experiments/result.json` is still the margin 0.5 test from Dec 14, which failed (`passes_bar` false).
  - Learned: little new. The gap between A and just holding is real and has widened slightly, but 20 closed trades is below the 30 the review waits for, and the only past-price test of a slower A failed. Live results alone cannot justify a change, and I have no new idea with real evidence behind it.
  - Still needs a human: the AI agent portfolio still gets no prices (`finrl_agent.py` asks Yahoo for "1.5y").
  - Decision: no rule change.

- 2026-12-21 (prices through Fri Dec 18; weekend, no new prices since): Another rebound day. On Dec 18: A +1.8%, B +2.0%, original 10 +1.9%, 30-stock hold +1.2%. Since each started: A -17.5% ($8,245), B -10.3% ($8,964), original 10 -8.4% ($9,149), 30-stock hold -2.2% ($9,770 since Dec 4). A is about 9 points behind just holding the original 10, B about 2.
  - A: no new swaps (still 20 closed, 3 made money, average -14.4%). Open: best OKTA +17.2%, CRWD +12.2%, IQV +4.3%; worst MPC -24.3%, VEEV -15.0%, ACN -11.0%.
  - B: no new trades (15 closed, 4 made money).
  - No new test result: `experiments/result.json` is still the margin 0.5 test from Dec 14, which failed (`passes_bar` false).
  - Learned: little new. Real price days are back (the Dec 15 copy-of-Dec-14 issue is unchanged and was not fixed). A's gap against just holding is real, but only 20 closed trades exist (the review waits for 30), and the one past-price test of a slower A failed. Results this short can't justify a change.
  - Still needs a human: the AI agent portfolio still gets no prices (`finrl_agent.py` asks Yahoo for "1.5y").
  - Decision: no rule change.

- 2026-12-18 (prices through Thu Dec 17): A rebound day, with real prices again. On Dec 17: A +3.3%, B +3.3%, original 10 +4.3%, 30-stock hold +2.1%. Since each started: A -19.0% ($8,098), B -12.2% ($8,785), original 10 -10.2% ($8,977), 30-stock hold -3.5% ($9,653 since Dec 4). A is about 9 points behind just holding the original 10, B about 2.
  - A: no new swaps (still 20 closed, 3 made money, average -14.4%). Open: best OKTA +11.4%, CRWD +6.0%, IQV +4.3%; worst MPC -25.7%, VEEV -16.6%, ACN -14.3%, BBY -11.1%, ZBRA -10.5%.
  - B: no new trades (15 closed, 4 made money).
  - Learned: little new. Holding rebounded more than the pickers, so the gap did not close. Still only 20 closed trades (the review waits for 30), and the only recent past-price test (margin 0.5) failed. A's results are poor and I will say so plainly, but I have no idea with real evidence behind it.
  - Still needs a human: the AI agent portfolio still gets no prices (`finrl_agent.py` asks Yahoo for "1.5y"), and the Dec 15 line is still a copy of Dec 14.
  - Decision: no rule change.

- 2026-12-17 (prices through Wed Dec 16): A real price day landed, covering two days of movement since Dec 15 is still a copy of Dec 14 (see the Dec 16 entry). Dec 14 to Dec 16: A -0.9%, B -0.6%, original 10 -1.6%, 30-stock hold -1.7%. Since each started: A -21.6% (value $7,838, a new low), B -14.9% ($8,506), original 10 -13.9% ($8,611), 30-stock hold -5.3% ($9,457 since Dec 4). So A is about 8 points behind just holding the original 10, and B is about 1 point behind.
  - A: no new swaps (still 20 closed, 3 made money, average -14.4%). Open: best OKTA +8.1%, CRWD +1.9%, REGN +0.9%; worst MPC -29.4%, VEEV -17.3%, ZBRA -16.4%, CRL -14.1%, BBY -13.5%.
  - B: no new trades (15 closed, 4 made money).
  - Still needs a human (bot code, not mine to edit): the Dec 15 price copy is still saved as a real day, and the AI agent portfolio still gets no prices (`finrl_agent.py` asks Yahoo for "1.5y", which it rejects).
  - Learned: little new. A's gap against just holding is real but only 20 closed trades exist (the review waits for 30), and the only recent test of a slower A (margin 0.5) failed on past prices. Holding fell more than the pickers over these two days, which says nothing about a rule.
  - Decision: no rule change.

- 2026-12-16 (today's price run had not landed when this was written): No new price information. The run this morning added a Dec 15 line, but every saved price is exactly the same as Dec 14, so all four portfolios show the same value as before: A $7,908 (-20.9% since start), B $8,556 (-14.4%), original 10 $8,748 (-12.5%), 30-stock hold $9,620 (-3.8%). Do not read this as a flat day.
  - Likely cause (an inference, not confirmed): Yahoo had no closing prices for Dec 15 yet, and the bots filled the gap with Dec 14 prices. No trades were made on those copied prices.
  - Needs a human (bot code, not mine to edit): a day with copied prices is saved as real. Because Dec 15 is now marked done, its true close will probably never be recorded. The bots should skip a day whose prices are missing.
  - Still needs a human: the AI agent portfolio still gets no prices (30 failed downloads; `finrl_agent.py` asks Yahoo for "1.5y", Yahoo accepts 1y or 2y).
  - A: still 20 closed swaps, 3 made money, average -14.4%. B: still 15 closed, 4 made money.
  - Learned: nothing about the strategies. With no new data and no new idea, there is nothing to test.
  - Decision: no rule change.

- 2026-12-15 (prices through Mon Dec 14, from today's run): Everything fell, and holding fell most. On Dec 14: A -1.0%, B -1.0%, original 10 -1.8%, 30-stock hold -0.9%. Since each started: A -20.9% (value $7,908, a new low), B -14.4%, original 10 -12.5%. Since Oct 20 (same window): A -20.8%, B -16.1%, original 10 -12.6%, so A is about 8 points behind just holding and B about 3.5. Since Dec 4: A -7.9%, B -8.8%, original 10 -4.5%, 30-stock hold -3.7% (six trading days, too short to judge).
  - A: no new swaps (still 20 closed, 3 made money, average -14.4%). Open: best REGN +3.3%, OKTA +2.8%; worst MPC -27.5%, VEEV -16.7%, ZBRA -15.8%, CRL -14.0%.
  - B: no new trades (15 closed, 4 made money). Open: best MRNA +15.4%, OKTA +2.8%; worst SN -9.5%.
  - Learned: little new. One day of losing less than the original 10 does not close the gap. Yesterday I changed no rule, and the only recent test (A swapping less) failed, so I have no new idea with real evidence behind it.
  - Still needs a human: the AI agent portfolio still gets no prices. Today's run shows green, but every download failed because `finrl_agent.py` asks Yahoo for a "1.5y" period (Yahoo accepts 1y or 2y).
  - Decision: no rule change.

- 2026-12-14 (prices through Fri Dec 11; today's price run had not landed when this was written): A small down day. On Dec 11: A -0.9%, B -0.9%, original 10 -0.2%, 30-stock hold -0.3%. Since each started: A -20.1% (value $7,990, a new low), B -13.5%, original 10 -10.9%. Since Oct 20 (same window): A -20.0%, B -15.2%, original 10 -11.0%, so A is about 9 points behind just holding and B about 4. Since Dec 4: A -6.9%, B -7.9%, original 10 -2.8%, 30-stock hold -2.9% (one week, too short to judge).
  - A: 20 closed swaps, 3 made money, average -14.4%. Open: best REGN +4.0%, OKTA +2.3%, CRWD +1.8%; worst MPC -26.8%, VEEV -16.8%, ZBRA -14.8%, CRL -12.6%.
  - Tested: A needing a much stronger replacement before it swaps (`margin` 0.5 instead of 0.25). FAILED: 50.0%/yr vs 55.6%/yr now, second half 65.0 vs 85.5, worst drop -49.7% vs -41.5%. It was better only in the first half (36.8 vs 30.9). Not adopted.
  - Learned: swapping less would not have helped on past prices. Also, A's "3 of 20 made money" overstates the problem, because A sells its weakest stocks and keeps the stronger ones, so sold trades lean toward losers. The gap in total value against just holding is the fairer measure, and it is real.
  - Caution: today's rules also lost 24.8% over the last 60 trading days of the past-price test, but made money over both halves of the 5 years. That fits a rough patch, though it does not prove it is only that. The test figures also move when the dates shift by a week (51.7%/yr on Dec 4, 55.6% today), so treat them as rough.
  - Still needs a human: the AI agent portfolio still fails each day (`finrl_agent.py` asks Yahoo for a "1.5y" period, which Yahoo rejects).
  - Decision: no rule change.

- 2026-12-11 (prices through Thu Dec 10; today's price run had not landed when this was written): A bad day for everything. On Dec 10: A -3.2%, B -2.7%, original 10 -2.6%, 30-stock hold -2.8%. Since each started: A -19.4% (value $8,059), B -12.8%, original 10 -10.7%. Since Oct 20 (same window): A -19.3%, B -14.5%, original 10 -10.8%, so A is about 8.5 points behind just holding and B about 4.
  - A: one new swap, sold ILMN -24.8% for PTC. Now 20 closed swaps, 3 made money, average -14.4%. Open: best REGN +3.4%, CRWD +3.2%, OKTA +2.7%; worst MPC -24.6%, ZBRA -15.3%, VEEV -15.0%, CRL -12.4%.
  - B: no new trades (15 closed, 4 made money). Open: best MRNA +21.3%, CRL +4.2%; worst SN -6.6%.
  - Since Dec 4, when the 30-stock hold started: A -6.1%, B -7.0%, original 10 -2.6%, 30-stock hold -2.6%. Only four trading days, too short to judge.
  - Still needs a human: the AI agent portfolio is still not running. In the Dec 11 morning run `finrl_agent.py` failed on the same Yahoo "1.5y" period error (Yahoo accepts 1y or 2y). The run shows green anyway.
  - Learned: little new. Holding everything also fell about as much on Dec 10, so that day looks like a market-wide drop more than a picking mistake. The pickers' longer gap is real, but 20 closed trades and one failed test are not evidence for a rule.
  - Decision: no rule change.

- 2026-12-10 (prices through Wed Dec 9): Another bad day for the pickers. On Dec 9: A -1.6%, B -1.6%, original 10 -0.4%, 30-stock hold 0.0%. Since each started: A -16.8% (a new low), B -10.3%, original 10 -8.3%. Since Oct 20 (same window): A -16.7%, B -12.1%, original 10 -8.4%, so A is now about 8 points behind just holding and B about 4.
  - A: no new swaps (still 19 closed, 3 made money, average -13.9%). Open, measured from A's buy price: best OKTA +9.2%, CRWD +8.4%, REGN +5.1%; worst MPC -23.0%, ILMN -20.9%, VEEV -13.2%, ZBRA -10.4%. (Earlier entries quoted some open gains from a different starting price, so OKTA's "+17%" yesterday is not comparable.)
  - B: no new trades (15 closed, 4 made money). Open: best MRNA +27.2%, OKTA +9.2%, CRL +8.6%; worst SN -5.8%.
  - The 30-stock hold is +0.1% since Dec 4. Still too short to compare.
  - Still needs a human: the AI agent's saved results have not been updated since Dec 4; it looks like the same "1.5y" Yahoo error in `finrl_agent.py` is still there.
  - Learned: both pickers fell the same amount on the same day, which fits the earlier note that they mostly hold the same stocks. A's losses keep growing, but with 19 closed trades and one failed test, I still have no change with real evidence behind it.
  - Decision: no rule change.

- 2026-12-09 (prices through Tue Dec 8): A quiet day. On Dec 8: A +0.5%, B -0.1%, original 10 +0.6%, 30-stock hold +0.8%. Since each started: A -15.4%, B -8.8%, original 10 -7.9%. Since Oct 20 (same window): A -15.3%, B -10.6%, original 10 -8.0%, so both pickers are still behind just holding, A by about 7 points.
  - A: no new swaps (still 19 closed, 3 made money, average -13.9%). Open: best OKTA +17.0%, CRWD +13.1%; worst MPC -23.8%, ILMN -19.6%, VEEV -12.2%.
  - B: no new trades (15 closed, 4 made money). Open: best MRNA +30.4%, OKTA +17.0%, CRL +8.7%; worst SN -3.5% (bought Dec 7).
  - The 30-stock hold is +0.1% since Dec 4. Still too short to compare.
  - Still needs a human: the AI agent step failed again in the Dec 9 run (`finrl_agent.py` asks Yahoo for a "1.5y" period, which Yahoo rejects). The run still shows green because that step is allowed to fail.
  - Learned: nothing new. One flat day after a bad one tells us nothing, and A still has only 19 closed trades (the review waits for 30). I have no idea with real evidence behind it to test.
  - Decision: no rule change.

- 2026-12-08 (prices through Mon Dec 7; today's price run had not landed when this was written): A bad day for the pickers. On Dec 7: A -1.9%, B -2.7%, original 10 0.0%, 30-stock hold -0.6%. Since each started: A -15.8%, B -8.7%, original 10 -8.4%. Since Oct 20 (same window): A -15.7%, B -10.5%, original 10 -8.5%, so both pickers are now behind just holding.
  - A: 19 closed swaps, 3 made money. New: sold P -22.0% for SN. Open: best OKTA +9.3%, CRWD +8.0%, MRNA +6.7%; worst MPC -22.0%, ILMN -20.8%, VEEV -11.7%.
  - B: 15 closed trades, 4 made money. New: sold P +15.8%, CRWD +8.0%, ILMN -6.3% (all fell out of the top 40), bought SN, ACN, GDDY. Open: best MRNA +31.3%; nothing down more than 0.1%.
  - Learned: 9 of B's 10 stocks are also in A, so the two tend to rise and fall together and are not really two separate bets.
  - The 30-stock hold is -0.7% since Dec 4. Too short to compare.
  - Still needs a human: the AI agent portfolio crashed again in the latest run (same "1.5y" period error in `finrl_agent.py`), and still has no saved results.
  - No rule changed yesterday. The only test so far (12-month ranking for A) failed, and one weak day is not a reason for a new one.
  - Decision: no rule change.
- 2026-12-07 (prices through Fri Dec 4; today's price run had not landed when this was written): Since each started, picker A is -14.2%, picker B -6.2%, original 10 -8.4%. Over the same window (since Oct 20): A -14.1%, B -8.0%, original 10 -8.5%, so B is about level with just holding and A is well behind. On Dec 4 alone: A +0.3%, B -0.5%, original 10 -1.5%. One day means nothing.
  - A: no new closed swaps (still 18, 3 made money). Open: best OKTA +19.6%, CRWD +17.6%; worst ILMN -21.3%, MPC -20.8%, P -19.0%.
  - B: no new closed trades (12, 2 made money). Open: best MRNA +28.7%, P +20.3%; worst ILMN -7.0%.
  - The 30-stock buy-and-hold portfolio started Dec 4 ($9,990 after costs). Nothing to compare yet.
  - Needs a human (bot code, not mine to edit): the AI agent portfolio has no saved results. In the Dec 4 evening run its step crashed because `finrl_agent.py` asks Yahoo for a "1.5y" period, which Yahoo rejects. The run still shows as successful because that step is allowed to fail.
  - No rule changed yesterday, and the one test so far (12-month ranking for A) failed. Nothing new to justify another test.
  - Decision: no rule change.
- 2026-12-04 (evening, prices through Dec 3): Since each started, picker A is -14.4%, picker B -5.7%, original 10 -7.0%. Since Oct 20 (same window): A -14.3%, B -7.5%, original 10 -7.1%, so both pickers are behind or level with just holding. Both have bounced since Nov 20 (A +10.7%, B +16.5%, original 10 +4.4%), too short to trust.
  - A: 18 closed swaps, only 3 made money (worst DDOG -31.9%, DELL -31.3%, MRVL -29.8%). Open: best OKTA +21.5%, CRWD +19.5%; worst MPC -20.9%, ILMN -18.8%.
  - B: 12 closed trades, 2 made money; 8 were 25% stop sales. Best PANW +18.1% closed, P +27.7% and MRNA +25.0% open.
  - Tested: A ranking on a 12-month gain instead of 6-month (`look` 252). FAILED: 36.8%/yr vs 51.7%/yr now, second half 35.2 vs 75.1, worst drop -52.7% vs -38.2%. Not adopted. Lesson: the recent losses are not a good reason to slow A down.
  - Noticed (bot code, not mine to edit): on Dec 3 A sold TECH because it had no 6-month figure (the "-900%" in the reason is a placeholder for missing data), not because REGN was clearly stronger. Worth a human look. The pickers' value records also have no Dec 1-2 entries.
  - Decision: no rule change.
- 2026-12-04: Self-learning started. Picker A (active rotation) is -14.4% after 30 days, picker B -5.7%, original 10 -7.0%. Too early to change rules; waiting for 30 closed trades and past-price evidence. Pipeline test: an identical candidate showed no difference, as it should.
