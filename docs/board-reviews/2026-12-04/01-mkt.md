# Board review: NSE Market Practitioner (Seat 01, MKT)
*Persona:* fifteen years of NSE cash intraday from a Mumbai prop desk, now training retail traders. *Reviewed:* 2026-12-04, commit 7417a8f (plus uncommitted work of 2026-12-04). *Scope:* full.

## 1. Verdict
The pack's market mechanics are more careful than most retail tools: CAS-aware session times, flat-by ahead of the broker square-off, ticks rounded in the safe direction, circuit and trade-to-trade checks. The problems are the market changing under it, and fills that are too kind. NSE's closing-auction timing changes again on Monday 2026-12-07, and the hard-coded 15:15 rules do not know that. The Time Machine and the paper fill both buy at the exact trigger-bar close and sell at the exact stop. The most important change: make the Time Machine and paper fills pay for latency, slippage and gaps before any gate number is trusted.

## 2. Scorecard
| Criterion | Score /10 | Why (one line) |
| --- | --- | --- |
| Session and square-off timing | 6 | CAS 15:15 / 15:12 / 15:00 logic was well modelled for Aug-Dec 2026. It has no end date, so it goes stale on 2026-12-07, and the dashboard disagrees with entry.py on pre-open. |
| Bands, circuits and ticks | 7 | Stop rounds down, target rounds down, circuit and BE/BZ checks are present. The tick comes from the live price, not from the instrument's monthly assignment. |
| Order types and products | 6 | The MIS SL-M plus LIMIT legs are not linked and are placed after the fill. The entry defaults to MARKET. There is no MIS-eligibility check. |
| Opening-range and setup mechanics | 6 | The 15-minute OR from closed 5-minute bars is sound. The history replay ignores the entry window. There is no gap-day or auction-print handling. |
| Fill realism (paper vs real) | 3 | Entry at the trigger close with zero latency, stop at the stop price even through a gap, and paper falls back to the plan entry. |
| Universe and liquidity filters | 6 | EQ only, 5 crore minimum turnover and near-circuit flag are good. The turnover is one day, and ASM/GSM and the MIS list are not checked. |
| **Overall** | **5.5** | mean 5.67, rounded down to 5.5 because fill realism feeds every decision |

## 3. What works (keep)
- CAS awareness in one rule block, copied consistently: `india-entry/entry.py:380-406`, `india-exit/exit.py:258`, `india-risk/check.py:255-276`, `india-timemachine/timemachine.py:124-153`. When the CAS status is unknown, the stricter CAS rules apply (`entry.py:391`), which is the right default.
- Flat-by "auto" sits 12-15 minutes before the broker square-off, and anything later is clamped with a warning (`india-exit/exit.py:926-948`). Nobody should leave an MIS position for the Rs 50 + GST auto square-off.
- Tick rounding goes the right way: a long's stop rounds DOWN (away from entry) and the target rounds DOWN (so the order can fill), including a stop that crosses a band edge (`india-exit/exit.py:485-493`, `:619-647`). A broker `tick_size` overrides the table when given (`exit.py:578-587`, `check.py:434-437`).
- Circuit handling: a stop below the lower circuit is refused (`exit.py:630-633`). Entries within 1 % of the upper circuit are flagged by the scanner (`india-scanner/scan.py:113`, `:262-266`) and blocked by risk (`check.py:47`). BE/BZ (trade-to-trade) is dropped from the scan and blocked for MIS (`scan.py:119`, `:735-738`; `check.py:46`).
- Opening-range trigger on a CLOSED bar, with the trigger time as the bar's close time and a lag guard for Yahoo (`entry.py:850-869`, `:910-930`). The zero-volume 09:15 Yahoo bar is excluded from the volume average (`entry.py:883`).
- The risk check prices the entry at the HIGHER of the plan entry and a fresh quote (`check.py:57-58`), which is a conservative habit.

## 3a. Session timeline check
Sources: NSE CAS launch 2026-08-03 per news coverage (Groww, 5paisa, Angel One, goodreturns, August 2026). The CAS revision from 2026-12-07 is per Kotak Neo (posted 2026-11-09), NewsBytes, Multibagg and IANS via Motilal Oswal (November 2026). These cite two NSE circulars of 2026-11-06 and a SEBI circular of 2026-10-15. I did not read the circulars themselves: **check current on nseindia.com before Monday 09:15.** I could not verify the Zerodha square-off times (no Zerodha page was read), so they are CHECK.

| Time used | Value in code (path:line) | Current exchange / broker value, source, date | Status |
| --- | --- | --- | --- |
| Pre-open order entry | 09:00-09:10 from 2026-09-07, 09:00-09:08 before (`india-entry/entry.py:381`, `:401`). The dashboard shows 09:00 entry and 09:08 matching (`india-dashboard/serve.py:78`). | Not verified this review; the pack's own note is undated beyond the constant | CHECK; the pack is internally inconsistent (WRONG in one of the two places) |
| Market open | 09:15 (`entry.py:126`) | 09:15, NSE, unchanged | OK |
| Opening range end | 09:30 (15 minutes default, `entry.py:1390`) | Pack choice | OK |
| Entries from | 09:30 (`entry.py:92`, `check.py:84`) | Pack choice: after the range, avoids the auction print | OK |
| Entries until | 14:45 (`entry.py:92`, `check.py:84`) | Pack choice: 15-25 min before flat-by | OK, but see BRQ-MKT-04 (the history ignores it) |
| End of continuous trading, CAS (F&O) stocks | 15:15 from 2026-08-03, no end date (`entry.py:380`, `:396`; `timemachine.py:577-594` cuts 15:15-15:30 bars as "auction") | 15:15 from 2026-08-03 to 2026-12-04. **From 2026-12-07: continuous trading to 15:30, CAS 15:30-15:40** (10 minutes; limit-only from 15:36; no SL orders in CAS), per the November 2026 secondary sources above | OK until Fri 2026-12-04; **WRONG from Mon 2026-12-07** (BRQ-MKT-01) |
| End of continuous trading, other stocks | 15:30 (`entry.py:127`) | 15:30 | OK |
| Flat-by | auto: 15:00 CAS, 15:10 others (`entry.py:398`, `exit.py:75`) | Pack rule, 12-15 min before square-off | OK. Conservative after 2026-12-07, so re-derive it from the new square-off |
| Zerodha MIS auto square-off | 15:12 CAS, 15:25 others ("support.zerodha.com, read 2026-10-23", `entry.py:392`, `:397`) | Not verified by me. Likely to move with the 2026-12-07 CAS change | CHECK |
| Close | 15:30 (`entry.py:127`) | 15:30 continuous end. From 2026-12-07 the official close price comes from the 15:30-15:40 CAS | OK (for the pack's purpose) |
| Post-close | Not modelled | 15:50-16:00 per one secondary source | n/a (not used) |
| Holidays | 2026 list (`entry.py:103-125`, `check.py:110-134`), `CALENDAR_YEARS = {2026}` | 2027 list: NSE usually publishes it in December | OK for 2026; CHECK for 2027 (REQ-MAINT-03) |

## 4. Findings summary
| ID | Pri | Type | Title | Area | Effort |
| --- | --- | --- | --- | --- | --- |
| BRQ-MKT-01 | P0 | Fix | Time Machine fills at the trigger close and the stop price: no latency, slippage or gap | india-timemachine | M |
| BRQ-MKT-02 | P1 | Fix | Session rules have no end date: the 2026-12-07 CAS revision is not modelled | india-entry, india-exit, india-risk, india-timemachine, india-dashboard | S |
| BRQ-MKT-03 | P1 | Fix | Paper fill falls back to the limit or plan entry price | india-broker | S |
| BRQ-MKT-04 | P2 | Fix | History replay ignores the entry window (14:45 cut-off, 09:30 start) | india-timemachine | S |
| BRQ-MKT-05 | P2 | Fix | Tick size from the live price, not the instrument's assigned tick | india-exit, india-risk, india-scanner | S |
| BRQ-MKT-06 | P2 | Fix | MIS exit legs are unlinked and placed after the fill; SL-M rules not dated | india-budget, india-broker | M |
| BRQ-MKT-07 | P2 | Fix | Entry defaults to a MARKET order on a breakout | india-budget | S |
| BRQ-MKT-08 | P2 | New | Universe ignores the MIS-allowed list, ASM/GSM stages and average turnover | india-scanner, india-risk | M |
| BRQ-MKT-09 | P2 | Fix | Dashboard timeline and risk help text are hard-coded and disagree with the rules | india-dashboard, india-risk | S |
| BRQ-MKT-10 | P3 | New | Opening range has no gap-day or 09:15 auction-print context | india-entry | S |
| BRQ-MKT-11 | P3 | New | Special sessions (Muhurat, weekend budget sessions) cannot be represented | india-entry, india-risk | S |

## 5. Findings

### BRQ-MKT-01 Time Machine fills at the trigger close and the stop price: no latency, slippage or gap
- **Priority / Type / Effort:** P0 / Fix / M
- **Problem (evidence):** The history replay enters at `round_to_tick(D[kk]["c"])`, the close of the very bar that confirms the breakout (`india-timemachine/timemachine.py:736-738`). It exits at exactly `s` on a stop and exactly `t` on a target (`:744-751`). A bar that opens below the stop still books -1R, which the docstring admits (`:42-43`). The Monte Carlo does the same (`:650-669`). There is no entry delay, so in practice the owner's pop-up plus the "yes" on the ticket takes 30 s to several minutes after the 5-minute close. There is also no spread or slippage on either leg. Charges are included, but slippage is a cost too. Example: CIPLA's plan risk is Rs 6.80 (0.46 % of 1468.90, `trader-in/eval/tm-CIPLA.json`). Two ticks of slippage on each side (0.40) is about 0.06R. A one-minute entry delay after a breakout bar often costs 1-3 rupees, another 0.15-0.45R (estimate, unverified on this stock). That would move the replay net average R of -0.014 well below zero, and HCLTECH's further.
- **Why it matters:** The owner's only gate today is "replay net avg R >= 0 and >= 20 firings". A replay that buys at a price nobody can get overstates the edge, which is a P0 by the board's definition. Today all four candidates fail anyway, so no money is at risk yet. The first one that "passes" would pass on fills it cannot get.
- **Requirement:** The Time Machine shall enter at the OPEN of the bar after the trigger bar plus a configurable entry slippage in ticks (default 2). It shall exit a stop at min(stop, bar open) minus exit slippage (default 2 ticks), and a target only when a bar trades through it by at least one tick. It shall print the fill assumptions in every report.
- **Acceptance:**
  1. Given a fixture session where the trigger bar closes at 100.00 and the next bar opens at 100.30, when the history replay runs with slippage 2 ticks (tick 0.01), then the entry is 100.32.
  2. Given a bar opening at 97.50 below a stop of 98.00, then the exit is 97.48 and R is worse than -1.
  3. Given a bar whose high equals the target exactly, then the target is not filled.
  4. Re-running `tm-CIPLA` with the defaults gives a net average R lower than -0.014, and the report states "entry next bar open + 2 ticks".
- **Links:** REQ-EVAL-07 (W-later) and REQ-PAPER-02 (W5, 2027-01-10). This is more urgent than both ETAs because the gate is used daily now. Use the same `fillmodel.json` once REQ-PAPER-02 lands. -> QNT (evidence), EXE (cost model).

### BRQ-MKT-02 Session rules have no end date: the 2026-12-07 CAS revision is not modelled
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** `session_rules()` makes every CAS stock "strict" for every day on or after `CAS_START = 2026-08-03`, with no end date (`india-entry/entry.py:380`, `:389-406`). The block is copied in `india-exit/exit.py:~250-262`, `india-risk/check.py:255-276` and `india-timemachine/timemachine.py:124-153`. Per November 2026 coverage of NSE's 2026-11-06 circulars, from **Mon 2026-12-07** eligible stocks trade continuously to 15:30. A 10-minute CAS follows (15:30-15:40, market and limit orders 15:31-15:36, limit only to 15:40, no SL orders), and stock derivatives trade to 15:45. From that day the pack will:
  - call CAS stocks "closed" at 15:15 (`entry.py:396`);
  - cut the real 15:15-15:30 continuous bars as "auction" in the Time Machine (`timemachine.py:591-594`);
  - keep the 15:12 square-off and 15:00 flat-by, which may be stale.

  The effect is conservative for money: it exits earlier than needed. It is wrong for replays and for the dashboard, and the 2026-08 to 2026-12 sessions in the 60-day history will mix two regimes. Monday's CIPLA and KOTAKBANK watches end at 11:00, so they are not affected.
- **Why it matters:** Positive expectancy after charges is measured on sessions. Treating a 75-bar session as 72 bars, or a live stock as closed, breaks both the replay and the flat-by logic. The next rule change will break it again unless rules are dated.
- **Requirement:** The pack shall read session times (continuous end, CAS window, square-off, flat-by default, pre-open) from one dated table with `effective_from`, `effective_to`, `source` and `checked_on`, and pick the row by the trading date.
- **Acceptance:**
  1. Given CIPLA (CAS) on 2026-12-04, then the close is 15:15 and bars_5m is 72; on 2026-12-07 (once the circular is confirmed), the close is 15:30 and bars_5m is 75.
  2. A Time Machine run on 2026-12-15 treats 2026-12-07 onward sessions as 75-bar sessions and earlier CAS-era sessions as 72-bar sessions, and says so in the report.
  3. The owner records the NSE circular numbers and the Zerodha square-off page with the date read in the table before 2026-12-07 09:15.
- **Links:** REQ-CORE-01 (W2), REQ-CORE-02 (W3, 2026-12-27) and REQ-MAINT-03. This is more urgent than their ETAs: the rule changes on 2026-12-07, before W2. A one-line hotfix with an end date is acceptable until REQ-CORE-02. -> ENG.

### BRQ-MKT-03 Paper fill falls back to the limit or plan entry price
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** On approve in paper mode, the price is chosen in this order: a typed `--fill-price`, then the LIMIT price, then a Kite LTP if available, then the plan's entry (`india-broker/ticket.py:794-806`). A LIMIT paper order is filled at its limit even if the price never came back to it. A MARKET paper order is filled at the trigger close when no live quote is at hand. The fill is recorded with the `paper_fill` flag but without the source of the price in the ledger (`ticket.py:807-816`, `log_fill` `:710-716`).
- **Why it matters:** Paper starts on Monday. Paper fills that are better than real fills make the paper record unusable as promotion evidence (roadmap section 10), which is worse than having no record.
- **Requirement:** A paper fill shall use only a price observed after the approval time (typed with its time, or a broker quote). It shall record `fill_source` and `quote_time`. A LIMIT buy shall fill only if a later quote is at or below the limit. Otherwise the order stays open or is cancelled at the cancel time.
- **Acceptance:**
  1. Given a paper MARKET order with no `--fill-price` and no live quote, when approved, then no fill is recorded and the tool asks for a quote.
  2. Given a paper LIMIT buy at 525.80 and a later quote of 526.40, then no fill.
  3. Every paper fill row in `trader-in/state` carries `fill_source` and `quote_time`.
- **Links:** REQ-PAPER-02 (W5). This minimal guard is needed now, before Monday. -> EXE, QNT.

### BRQ-MKT-04 History replay ignores the entry window (14:45 cut-off, 09:30 start)
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** `history_replay` looks for the first close above the range in bars `n..L`, where L is the `--until` (flat-by) bar (`india-timemachine/timemachine.py:736-737`). It never applies `no_entries_before` or `no_entries_after`. `trader-in/eval/tm-KOTAKBANK.json` counts a firing at 14:50 (R -0.53), after the 14:45 cut-off that entry.py and check.py enforce (`entry.py:92`, `check.py:84`). Late firings with 10-20 minutes to flat-by mostly end as "close" trades near 0R minus charges. They inflate the "firings" count used by the owner's >= 20 rule and dilute the average.
- **Why it matters:** The replay must test the same rule that will be traded, or the gate measures something else.
- **Requirement:** The history replay shall only take entries whose trigger bar closes within [no_entries_before, no_entries_after] from the plan or config.
- **Acceptance:**
  1. Re-running `tm-KOTAKBANK` gives 38 firings, not 39, and no trade time after 14:45.
  2. A unit test with a trigger at 14:50 shows "no trade" for that session.
- **Links:** REQ-EVAL-07. -> QNT.

### BRQ-MKT-05 Tick size from the live price, not the instrument's assigned tick
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** `tick_size(price)` picks the tick from the price being rounded (`india-exit/exit.py:469-482`; the same in `check.py:419`, `scan.py:215`). When the result crosses a band edge, `round_to_tick` even switches to the finer grid (`exit.py:491-492`). Since the April 2025 revision, NSE assigns a tick per stock and reviews it periodically from a reference closing price (the code itself says "NSE reviews it monthly"; check the current circular). The tick is fixed for the period whatever the intraday price is. A stock assigned 0.10 that trades at 995 gets prices on the 0.05 grid from the pack, and the exchange would reject them. The broker `tick_size` override exists (`exit.py:578-587`), but it is optional.
- **Why it matters:** A rejected stop leg is an unprotected position. It is rare (only near 250, 1000, 5000, 10000 and 20000), but it is exactly the kind of failure that happens on a fast day.
- **Requirement:** For any order price, the pack shall use the instrument's tick from a broker instrument lookup or NSE's published list for that day. It shall fall back to the price table only with a warning, and never switch grids mid-rounding.
- **Acceptance:**
  1. Given an instrument tick of 0.10 and a stop computed at 995.07, then the stop is 995.00, not 995.05.
  2. Without an instrument tick, the plan shows "tick from price table (check)".
- **Links:** REQ-DATA-02 ("today's circuit limits and tick from the broker"), REQ-CORE-01.

### BRQ-MKT-06 MIS exit legs are unlinked and placed after the fill; SL-M rules not dated
- **Priority / Type / Effort:** P2 / Fix / M
- **Problem (evidence):** For MIS, the exit is an SL-M SELL plus a LIMIT SELL placed as two separate `place_order` calls after the entry fills (`india-budget/size.py:638-656`, `india-broker/ticket.py:631-637`, `:856-858`). The owner must cancel the other leg by hand. Two market facts follow. First, between the fill and the stop being accepted, the position is naked: on a 09:35 breakout, a minute is enough to lose more than 1R. Second, if the target LIMIT fills and the SL-M is not cancelled, a later trigger sells shares you no longer hold, giving an intraday short in MIS. SL-M availability and any mandatory "market protection" on market and SL-M orders for API clients change with exchange and broker rules. Nothing in the pack dates them (check current with Zerodha).
- **Why it matters:** Losses bounded by written limits depend on the stop actually being there.
- **Requirement:** The ticket shall place the stop leg within a stated time of the entry fill (target: same minute) and shall verify both legs are open. A dated rules table shall state which stop order types the broker accepts for NSE cash.
- **Acceptance:**
  1. The ticket shows "stop not yet placed" in red until the SL-M order id is recorded.
  2. When one exit leg's fill is recorded, the tool prints the cancel call for the other leg before anything else.
- **Links:** REQ-SAFE-03; -> EXE (order handling), RSK (naked window), SEC.

### BRQ-MKT-07 Entry defaults to a MARKET order on a breakout
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** `order_type` is "LIMIT" only if `--limit` is given, else "MARKET" (`india-budget/size.py:633`). A market buy on a breakout bar's close, minutes after the close, pays whatever the book offers. A marketable limit (LTP plus a small buffer, for example 0.1 % or N ticks) caps that and stays inside the risk check's max-loss math (`ticket.py:432-440` already re-prices a LIMIT above the plan entry).
- **Why it matters:** It caps slippage and keeps the actual risk per trade at or under the plan's max loss.
- **Requirement:** The default entry shall be a LIMIT at min(plan entry + buffer, the price that keeps max loss within `max_loss_per_trade_inr`), with the buffer in ticks in config.
- **Acceptance:**
  1. Given entry 525.80, a 4-tick buffer and tick 0.05, then the ticket is LIMIT 526.00, and its max loss including charges is at or under 500.
- **Links:** REQ-PAPER-02 (LIMIT fill rule). -> EXE.

### BRQ-MKT-08 Universe ignores the MIS-allowed list, ASM/GSM stages and average turnover
- **Priority / Type / Effort:** P2 / New / M
- **Problem (evidence):** The scanner's liquidity test is one day's price x volume >= 5 crore (`india-scanner/scan.py:20-24`, `:936-937`). Nothing in the pack reads ASM/GSM surveillance stages or the broker's MIS-allowed list: `grep ASM|GSM` finds nothing in any tool. Stocks under ASM/GSM, or off Zerodha's MIS list, cannot be traded MIS, or only with 100 % margin. A one-day turnover spike (results, block deal) lets an illiquid name through.
- **Why it matters:** An order that the broker rejects, or that gets an unexpected margin call, wastes the trade. A thin name makes every paper fill fiction.
- **Requirement:** The scanner shall use the 20-session median traded value and drop symbols in ASM/GSM stages and symbols not MIS-eligible with the configured broker (from a dated cached list), counting each drop reason.
- **Acceptance:**
  1. Given a fixture where a symbol has a 20-day median turnover of 2 crore and a last-day turnover of 9 crore, then it is dropped as "illiquid (median)".
  2. Given a symbol in a cached ASM list, then it is dropped with the reason "ASM stage N".
- **Links:** REQ-DATA-02 (corporate events), -> RSK, CMP.

### BRQ-MKT-09 Dashboard timeline and risk help text are hard-coded and disagree with the rules
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** `india-dashboard/serve.py:78-82` hard-codes 09:08 "pre-open matching", 15:12 and 15:15 for CAS, and 15:25. `entry.py:381` says pre-open order entry runs to 09:10 from 2026-09-07, so the two disagree today. The dashboard will also be wrong from 2026-12-07 (BRQ-MKT-02). The help text of `india-risk/check.py:25` says "Zerodha's 15:25 MIS square-off only" and `:63` says "outside 09:15 to 15:30", while the code uses 15:12 and 15:15 for CAS stocks.
- **Why it matters:** The owner reads the dashboard at 09:00. A wrong clock on the screen he trusts is how you miss a square-off.
- **Requirement:** The dashboard timeline and every help text shall come from the same dated session table as the tools (BRQ-MKT-02).
- **Acceptance:**
  1. `test_dashboard` asserts that the timeline for a CAS date equals `session_rules(True, date)`.
  2. A grep for literal "15:25" or "09:08" outside the rules table finds none.
- **Links:** REQ-CORE-01, REQ-UI-*. -> ENG.

### BRQ-MKT-10 Opening range has no gap-day or 09:15 auction-print context
- **Priority / Type / Effort:** P3 / New / S
- **Problem (evidence):** The OR is the max high and min low of the first three 5-minute bars (`india-entry/entry.py:882-890`). The 09:15 bar opens at the pre-open equilibrium price, and Yahoo books zero volume on it (`entry.py:883`). There is no gap measure (open vs previous close, which is available as `prev_close`, `entry.py:815`) and no OR width as a % of price or of ATR. A 3 % gap-up ORB behaves differently from a flat-open ORB, and a very wide range makes or-mid stops oversized.
- **Why it matters:** This is setup context for the evidence. Splitting results by gap and range width is how you find where the edge, if any, lives.
- **Requirement:** entry.json and the Time Machine history shall record the gap % and the OR width % for each firing.
- **Acceptance:**
  1. `entry-*.json` has `gap_pct` and `or_width_pct`; the Time Machine prints its history split into gap above 1 % and the rest.
- **Links:** REQ-EVAL-03. -> QNT.

### BRQ-MKT-11 Special sessions (Muhurat, weekend budget sessions) cannot be represented
- **Priority / Type / Effort:** P3 / New / S
- **Problem (evidence):** `trading_day()` returns closed for every Saturday and Sunday (`entry.py:301-308`, `check.py:201-207`). There is no list of special sessions with their own times. NSE has opened on weekends for Union Budget days and runs Muhurat trading in the evening (the pack notes "not covered", `entry.py:43`). The 2027 holiday list is not built in (`CALENDAR_YEARS = {2026}`, `entry.py:124`). The tools warn about this (`entry.py:1064-1066`, `check.py:228-234`).
- **Why it matters:** It is low risk: the pack simply refuses to trade on those days. But a special session with different times must never be treated as a normal 09:15-15:30 day.
- **Requirement:** The calendar shall support dated special sessions with their own open and close, and default to "no entries" on them unless the config allows them.
- **Acceptance:**
  1. Given a special session on a Sunday from 09:15 to 15:30 in the table, `trading_day` returns open; with `allow_special_sessions` false, risk blocks entries with the reason "special session".
- **Links:** REQ-MAINT-03 (2027 holidays, P0 by 2027-01-03: keep that ETA).

## 6. Votes
| Setup or change | Vote | Score /10 | Reason |
| --- | --- | --- | --- |
| ORB intraday setup (entry + exit + Time Machine gate) | revise | 4 | Continue paper only. Nothing more until the replay pays realistic fills (BRQ-MKT-01, -04) and paper fills are honest (BRQ-MKT-03). Today all four replays are net negative even on kind fills. |
| Mon 2026-12-07 paper entry watches, CIPLA and KOTAKBANK | approve | 5 | Approve as paper-only practice with no ticket. Tag any trigger "practice, gate failed" so it never enters the setup's statistics. Both end by 11:00, before the new CAS window. Note that Monday is the first day of the revised CAS. |
| Local dashboard and daily archive | revise | 6 | Fine to commit as a read-only tool, but its session timeline is hard-coded and already disagrees with entry.py. Drive it from the session rules (BRQ-MKT-09) before relying on it at 09:00. |
| Roadmap sequencing | revise | 6 | Pull a minimal dated session-rules table (REQ-CORE-02 subset) into W1, because the rule changes on 2026-12-07. Pull the replay fill assumptions (REQ-EVAL-07 / PAPER-02 rules) ahead of new setup work. The rest of the order is sound. |

## 7. Guidance and questions for the owner
Morning market checklist (before 09:00, every trading day):
- **Calendar:** today is not an NSE holiday or special session, and the 2027 list is cached once NSE publishes it. Read any NSE circular on timings from the last week. This Monday, confirm the 2026-12-07 CAS revision and Zerodha's new MIS square-off time.
- **Your stocks today:** results or board meeting today or after yesterday's close, ex-dividend/ex-split dates, F&O ban list, ASM/GSM stage, today's price band and circuit limits from Kite (not yesterday's `sec_list.csv`).
- **Index events:** weekly or monthly expiry day, NIFTY rebalancing effective date, large block deals pre-market, MSCI/FTSE review dates. On those days the last hour and the 09:15 print behave differently.
- **Global cues:** GIFT Nifty vs yesterday's NIFTY close (gap size), US close, crude, USD/INR, any overnight event. Skip ORB when the expected gap is larger than a normal opening range.
- **Habit:** if the trigger bar closed more than one bar ago, it is a different trade (the pack already says so: `entry.py:1033-1036`). Do not chase it.
- **Habit:** place the stop leg in the same minute as the entry fill, every time, even in paper, to build the reflex.

Questions:
1. Do you have Zerodha's current MIS square-off times for CAS and non-CAS stocks after 2026-12-07 (support page and date)?
2. Will you take entries by hand from the pop-up, or does the ticket flow add another step? Your real median delay from bar close to fill is the number BRQ-MKT-01 needs.
3. Are your MIS trades limited to Zerodha's MIS-allowed list, and do you want ASM/GSM stocks excluded outright?

## 8. Follow-up on earlier actions
First review.

## 9. Recommended order
1. BRQ-MKT-02: the rule changes on Monday; date the session table now, or at least hotfix with an end date.
2. BRQ-MKT-03: before the first paper trade is recorded.
3. BRQ-MKT-01: before the gate is used to select any stock again.
4. BRQ-MKT-04: small, and it makes the firing counts match the traded rule.
5. BRQ-MKT-09: the dashboard reads from the same table as item 1.
6. BRQ-MKT-06 and BRQ-MKT-07: before any live step; they protect the stop and cap slippage.
7. BRQ-MKT-05, BRQ-MKT-08: correctness and universe hygiene.
8. BRQ-MKT-10, BRQ-MKT-11: evidence quality and calendar polish.
