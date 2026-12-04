# Board review: Execution and Cost Analyst (Seat 04, EXE)
*Persona:* measures execution quality for a broker's institutional desk and recomputes every charge by hand. *Reviewed:* 2026-12-04, commit 7417a8f (plus uncommitted work listed in `_context.md`). *Scope:* full.

## 1. Verdict
The charge arithmetic is careful and consistent: the three `charges()` copies are byte-identical and gave identical results on 120,000 random cases, and the max-loss cap already counts charges. But every number the owner gates on (Time Machine `avg_R_net`, the paper fill, the ₹500 loss cap) assumes **zero slippage**: entry at the breakout bar's close, stop filled exactly at the stop even through a gap, and paper fills at the plan or limit price with no charges taken from cash. One rate is also stale: Zerodha's page today lists NSE transaction charges at 0.00307 %, the code uses 0.00297 %. The single most important change: put a tick-based slippage term into the Time Machine and the sizing loss cap now (W7, with REQ-EDGE-01), not at W11.

## 2. Scorecard
| Criterion | Score /10 | Why (one line) |
| --- | --- | --- |
| Charges correct and current | 6 | Five of six components match Zerodha's page fetched 2026-12-04; NSE exchange rate stale (0.00297 % vs 0.00307 %); IPFT, DP charge and ₹50 square-off charge not modelled |
| Single source of cost truth | 5 | Three identical copies (verified), but no test keeps them identical and no dated, sourced table (REQ-CORE-01/02 open) |
| Slippage and spread realism | 2 | No slippage anywhere: replay, Monte Carlo, sizing and paper fills all fill at the exact price; gap through stop counted as -1R |
| Cost share of risk per trade | 5 | Charges are in the loss cap and `charges_R` is shown, but no skip rule; at the configured budget CIPLA's costs are 22.8 % of R while the Time Machine reports about 8 % |
| Paper vs real fill agreement | 2 | No paper or real fills exist; the current paper fill is a bookkeeping entry that ignores charges |
| Cost-reduction levers | 5 | LIMIT entry and SL-M stop exist and the roadmap lists the right levers (5.1, REQ-EDGE-03, REQ-EDGE-09), none measured or enforced |
| **Overall** | **4.0** | mean 4.17 rounded down: zero slippage in the gate metric is the kind of wrong number that matters most |

## 3. What works (keep)
- Charges are counted inside the max-loss limit, not beside it: `loss_at_stop()` and `max_loss_shares()` in `india-budget/size.py:466-483`, and the same check in `india-risk/check.py:984-993` (tests `test_budget.test_the_max_loss_limit_counts_the_charges`, `test_risk.test_37_shares_is_blocked_by_the_max_loss_with_charges`).
- Brokerage is modelled per executed order with the ₹20 cap (`size.py:337`), STT on the sell side only for MIS (`size.py:338`), stamp on the buy side only (`size.py:341`), GST on brokerage + exchange + SEBI (`size.py:342`): structurally right, and matches Zerodha's page.
- The Time Machine reports net R per trade and per replay (`timemachine.py:629-631`, `avg_R_net` at `:681` and `:776`) and the charges' share of R (`charges_R`, `:1094`); test `test_timemachine.test_net_of_charges`.
- Conservative intrabar rule: stop is checked before target when one bar touches both (`timemachine.py:657-660`, `:750-755`).
- `size_trade()` sizes a MARKET order at the higher of a fresh price and the plan's entry (`size.py:526-531`), which partly protects the cap against a run-up before the order.
- The plan for fills is already well specified (roadmap 7.3; REQ-PAPER-02, REQ-PAPER-03, REQ-EVAL-07, REQ-LIVE-06/07).

## 3a. Cost waterfall
Rates as coded (`size.py:329-346`). Slippage assumptions (mine, not in the code): MARKET entry 2 ticks above the plan (trigger seen on a closed 5-minute bar, then ticket, risk check and a typed "yes"), SL-M stop 1 tick below, LIMIT target 0 ticks. Tick ₹0.05 (price 250-1000, `timemachine.py:308-320`).

**Typical trade: KOTAKBANK plan of 2026-12-04**, entry 525.80, stop 518.95, target 539.50 (2R), MIS, NSE. `size_trade()` with the example config gives **67 shares** (₹35,229), risk R = 67 x 6.85 = **₹458.95**.

| Item (₹) | At target | At stop |
| --- | --- | --- |
| Gross P&L | +917.90 | -458.95 |
| Brokerage (0.03 % per order, under the ₹20 cap) | 21.41 | 21.00 |
| STT (0.025 % of sell) | 9.04 | 8.69 |
| Exchange (NSE 0.00297 % as coded) | 2.12 | 2.08 |
| SEBI (₹10 a crore) | 0.07 | 0.07 |
| Stamp (0.003 % of buy) | 1.06 | 1.06 |
| GST (18 % of brokerage + exchange + SEBI) | 4.25 | 4.17 |
| **Charges total** | **37.95** (0.083 R) | **37.06** (0.081 R) |
| Net, no slippage (what the code reports) | +879.95 = **+1.917 R** | -496.01 = **-1.081 R** |
| Slippage (2 ticks in, 0 / 1 tick out) | 6.70 | 10.05 |
| **Net with slippage** | **+873.25 = +1.903 R** | **-506.07 = -1.103 R** |

At the stop the realistic loss, **₹506.07, is over the ₹500 written limit** with only three ticks of normal slippage (BRQ-EXE-03). The NSE rate on Zerodha's page today (0.00307 %) adds about ₹0.08 per round trip at this size (BRQ-EXE-05).

Size sensitivity (same plan, same assumptions):

| Qty | R (₹) | Charges at stop | Net R at target | Net R at stop |
| --- | --- | --- | --- | --- |
| 33 (half) | 226.05 | 18.26 | +1.903 | -1.103 |
| 67 (as sized) | 458.95 | 37.06 | +1.903 | -1.103 |
| 134 (double, refused by the ₹500 cap) | 917.90 | 71.77 | +1.906 | -1.100 |

Below ₹66,667 per order the brokerage is proportional, so **position size barely changes the cost share; the stop width does**. Round-trip charges are about 0.106 % of position value (0.06 brokerage + 0.025 STT + 0.006 exchange + 0.003 stamp + 0.012 GST), so cost share of R = 0.106 % / (stop distance as % of price). To keep charges under 10 % of R the stop must be at least about **1.06 % of price**; KOTAKBANK's is 1.30 % (8.1 %), CIPLA's 0.46 %.

The bad case, **CIPLA** (entry 1468.90, stop 1462.10, target 1482.50): the ₹37,500 position cap binds at **25 shares**, R = ₹170. Charges at stop ₹38.83 = **0.228 R**; net R +1.77 at target and -1.228 at stop before slippage; 3 ticks of ₹0.10 slippage add another 0.044 R. The Time Machine priced the same plan at its default ₹500 risk (73 shares, charges about 0.08 R), so its net R understated CIPLA's cost by about 0.15 R (BRQ-EXE-02).

Break-even win rate at a 2R target: 33.3 % gross, 36.1 % after charges, **36.7 % after charges and slippage** (KOTAKBANK numbers).

## 4. Findings summary
| ID | Pri | Type | Title | Area | Effort |
| --- | --- | --- | --- | --- | --- |
| BRQ-EXE-01 | P0 | Fix | Time Machine net R, the gate metric, assumes zero slippage and fills gaps at the stop | india-timemachine | M |
| BRQ-EXE-02 | P1 | Fix | Time Machine default quantity ignores the budget and position caps, so charges per R are understated | india-timemachine | S |
| BRQ-EXE-03 | P1 | Fix | Max loss per trade has no slippage allowance: a normal fill breaches the ₹500 limit | india-budget, india-risk | S |
| BRQ-EXE-04 | P1 | Fix | Paper fills ignore charges in cash and fill at the plan or limit price unconditionally | india-broker | S |
| BRQ-EXE-05 | P1 | Fix | NSE transaction charge is stale (0.00297 % coded, 0.00307 % published) and rates carry no source | india-budget, india-risk, india-timemachine | S |
| BRQ-EXE-06 | P1 | Fix | Cost-share skip rule not enforced; sharpen REQ-EDGE-03 with the stop-width formula | india-budget, india-risk | S |
| BRQ-EXE-07 | P2 | New | No test keeps the three `charges()` copies identical | tests | S |
| BRQ-EXE-08 | P2 | New | Missing cost items: IPFT, DP charge on CNC sells, ₹50 dealer square-off | india-budget, india-timemachine | S |
| BRQ-EXE-09 | P2 | New | Entry latency and slippage are not recorded per trade | india-broker, operations | S |
| BRQ-EXE-10 | P2 | New | MARKET entries through the Kite API: market protection and a capped SL-limit alternative | india-budget, india-broker | M |

## 5. Findings

### BRQ-EXE-01 Time Machine net R, the gate metric, assumes zero slippage and fills gaps at the stop
- **Priority / Type / Effort:** P0 / Fix / M
- **Problem (evidence):** `simulate()` exits at exactly `stop` when `lo <= stop`, even when the bar opens below it (`india-timemachine/timemachine.py:657-660`, exits list at `:674`); `history_replay()` enters at the trigger bar's close (`:738`) and exits at exactly `s` or `t` (`:750-758`); `net_R()` subtracts charges only (`:629-631`). The docstring admits "A gap through the stop still counts -1R here; a real fill can be worse" (`:42-43`). The owner's gate ("skip if replay net avg R < 0", `_context.md` section 5) and REQ-EDGE-01 use this number. REQ-EVAL-07 (slippage in replays) is P2, W11, after REQ-EDGE-01 (W7).
- **Why it matters:** the number that decides whether a setup is traded overstates net expectancy by about 0.02-0.05 R per trade at normal slippage, and by a full gap on a gap day: "overstate the edge" is a promotion blocker.
- **Requirement:** The Time Machine shall apply configurable slippage (`entry_slip_ticks` default 2, `stop_slip_ticks` default 1, `flat_slip_ticks` default 1) and fill a stop at `min(stop, bar open)` when a bar opens through it, in both the Monte Carlo and the history replay, and report `avg_R_net` with these applied.
- **Acceptance:**
  1. Given the KOTAKBANK plan (525.80 / 518.95 / 539.50, 67 shares) and a bar that opens at 517.00, when the replay hits the stop, then the exit is 517.00 minus 1 tick and R_net is below -1.103.
  2. Given `test_timemachine.test_net_of_charges`'s plan with default slippage, then `avg_R_net` is lower than with `--slip-ticks 0`, and `--slip-ticks 0` reproduces today's numbers exactly.
- **Links:** REQ-EVAL-07 (raise to P1, move to W7 with REQ-EDGE-01; this tick-based version does not need REQ-PAPER-02 first), REQ-EDGE-01, roadmap 7.3. -> QNT for the replay method.

### BRQ-EXE-02 Time Machine default quantity ignores the budget and position caps
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** `resolve_qty()` defaults to ₹500 of risk at the stop (`timemachine.py:921-938`, `DEFAULT_RISK_INR = 500` at `:102`) and never applies `max_order_inr` or `max_position_pct`. For CIPLA it prices 73 shares (charges about 0.08 R) while `size_trade()` with the example config gives 25 shares bound by the position cap (charges 0.228 R). The history replay sizes each past trade the same way (`:1101-1104`).
- **Why it matters:** for high-priced stocks with tight stops the gate under-charges the trade the owner can actually place by about 0.15 R.
- **Requirement:** When no `--qty` is given, the Time Machine shall size with the same rule and config as `india-budget` (loss cap with charges, order cap, position cap, cash buffer) and print which cap bound.
- **Acceptance:**
  1. Given the CIPLA plan of 2026-12-04 and the example config, then the run reports qty 25, bound by position, and `charges_R` 0.228 (plus or minus 0.001).
- **Links:** REQ-CORE-01 (shared sizing helper), REQ-EDGE-01.

### BRQ-EXE-03 Max loss per trade has no slippage allowance
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** `loss_at_stop()` assumes "the stop fills exactly at the stop" (`india-budget/size.py:466-472`); `max_loss_shares()` fills the cap to the rupee (`:475-483`); `india-risk/check.py:984-993` does the same. KOTAKBANK at 67 shares: ₹496.01 coded, ₹506.07 with 2 ticks in and 1 tick out (section 3a).
- **Why it matters:** the written ₹500 limit is breached by ordinary fills, before any gap; in live trading that is a loss beyond the written limit (becomes P0 at the promotion gate). -> RSK for gap risk.
- **Requirement:** Sizing and the risk check shall add `entry_slip_ticks` and `stop_slip_ticks` (config, defaults 2 and 1) to the loss at the stop before comparing it with `max_loss_per_trade_inr`, and show the slippage in rupees on the ticket.
- **Acceptance:**
  1. Given the KOTAKBANK plan and the example config, then `size_trade()` returns at most 66 shares and its `max_loss` including slippage is at or below ₹500.00.
  2. Given slippage set to 0 in config, then today's results (67 shares) are reproduced.
- **Links:** REQ-EDGE-03, REQ-PAPER-02 (same tick defaults), RSK.

### BRQ-EXE-04 Paper fills ignore charges in cash and fill at the plan or limit price unconditionally
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** `cmd_approve()` paper path fills a LIMIT at its limit price without checking that price traded, else at the plan's entry (`india-broker/ticket.py:794-805`); `apply_fill()` moves cash by `qty x price` only, no charges (`ticket.py:674-705`). Roadmap gap G1 names the fill price issue; the missing charges in paper cash are not named. REQ-PAPER-02/05 fix this only in the future engine (W5).
- **Why it matters:** any paper P&L recorded before W5 is gross and optimistic, and the paper cash drifts above what a real account would hold.
- **Requirement:** Until `/india-paper` replaces it, the paper path in `ticket.py` shall deduct `charges()` from cash on each round trip and record `fill_source` (typed, limit, live, plan) on every paper fill, warning when the source is "plan" or "limit".
- **Acceptance:**
  1. Given a paper buy and sell of 30 RELIANCE at 1227.80 / 1215.30 MIS, then cash ends ₹38.82 lower than the gross P&L implies (matches `test_budget.test_charges`).
  2. Given a paper approve with no `--fill-price` on a LIMIT order, then the log line contains "fill_source: limit (not verified)".
- **Links:** REQ-PAPER-02, REQ-PAPER-03, REQ-PAPER-05, roadmap G1.

### BRQ-EXE-05 NSE transaction charge is stale and rates carry no source
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** all three copies use NSE 0.00297 % (`size.py:339`, `check.py:458`, `timemachine.py:339`, docstrings "Zerodha's list as of 2026-10"). Zerodha's charges page (https://zerodha.com/charges, fetched 2026-12-04, no "last updated" date shown) lists **NSE 0.00307 %**, BSE 0.00375 %. The other components match that page: brokerage 0.03 % or ₹20, STT 0.025 % sell (intraday) and 0.1 % both sides (delivery), SEBI ₹10 a crore, stamp 0.003 % / 0.015 % buy, GST 18 % on brokerage + SEBI + transaction. The effective date of the NSE change is unverified: check current with the NSE circular.
- **Why it matters:** small in rupees (about ₹0.08 a trade here) but a wrong number in the cost of every trade, and there is no record of where or when a rate was checked.
- **Requirement:** The pack shall use the published NSE rate and record each rate with `effective_from`, `source` and `checked_on`.
- **Acceptance:**
  1. Given `charges(35229.0, 34769.65, "MIS", "NSE")`, then `exchange` equals round(0.0000307 x 69998.65, 2) = 2.15.
  2. Every report that prints charges prints the table's `checked_on` date.
- **Links:** REQ-CORE-02 (do this rate fix now, before W3), CMP.

### BRQ-EXE-06 Cost-share skip rule not enforced
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** no cost-share check exists in `size.py` or `check.py` (grep: no `max_cost_share`). At the example config CIPLA's charges are 22.8 % of R, TECHM's 10.3 %, HCLTECH's 8.5 %, KOTAKBANK's 8.1 % (section 3a). REQ-EDGE-03 is planned for W7 but its acceptance has no numbers.
- **Why it matters:** below the brokerage cap costs are about 0.106 % of value, so any stop under about 1.06 % of price spends over 10 % of R on charges alone: the ORB's tight opening-range stops are exactly where the edge dies.
- **Requirement:** Budget and risk shall block when (charges + expected slippage) / R exceeds `max_cost_share_pct` (default 10), and `india-exit` shall print the minimum stop width that passes.
- **Acceptance:**
  1. Given the CIPLA plan of 2026-12-04 and the example config, then `india-risk` returns BLOCK with "cost share 27.2 %" (charges 22.8 % + slippage 4.4 %).
  2. Given the KOTAKBANK plan, then cost share 10.3 % (charges 8.1 % + slippage 2.2 %) is shown; it passes at `max_cost_share_pct` 11 and blocks at the default 10.
- **Links:** REQ-EDGE-03 (sharpened acceptance), REQ-OPS-05, roadmap 5.1. -> MKT for whether wider ORB stops still fit the setup.

### BRQ-EXE-07 No test keeps the three `charges()` copies identical
- **Priority / Type / Effort:** P2 / New / S
- **Problem (evidence):** `charges()` at `size.py:329`, `check.py:448`, `timemachine.py:332`. My check: loaded all three modules, compared 120,000 cases (20,000 random buy and sell values from 0 to ₹5 lakh x MIS, CNC, "mis" x NSE, BSE): 0 mismatches, and `inspect.getsource` identical. Only `test_budget.test_charges` tests one copy.
- **Why it matters:** BRQ-EXE-05 edits three files; a missed copy would make sizing and the gate disagree silently.
- **Requirement:** A test shall assert the three copies return identical results on a fixed grid until REQ-CORE-01 removes them.
- **Acceptance:**
  1. `tests/test_repo.py` (or a new test) compares the three on at least 1,000 cases including the ₹66,667 brokerage-cap boundary, and fails if one copy changes.
- **Links:** REQ-CORE-01, REQ-PAPER-03.

### BRQ-EXE-08 Missing cost items: IPFT, DP charge, dealer square-off
- **Priority / Type / Effort:** P2 / New / S
- **Problem (evidence):** `charges()` has six components (`size.py:343`). Zerodha's page (fetched 2026-12-04) also lists IPFT on NSE equity (about ₹10 a crore, check current), DP charges of ₹15.34 per scrip per sell day incl. GST on delivery sells, and ₹50 per order for dealer orders "including auto square off orders" (+ GST). The ₹50 appears in prose only (`india-alerts/SKILL.md:176-177`, `india-broker/SKILL.md:184`), not in any number.
- **Why it matters:** DP is a fixed ₹15.34 on every CNC exit (large on a small swing position, -> SWG); an auto square-off turns a ₹38 trade cost into about ₹97.
- **Requirement:** `charges()` shall include IPFT, a CNC-sell DP charge, and an optional `auto_square_off=True` flag adding ₹50 + 18 % GST; the Time Machine shall apply that flag to replays whose `--until` is after the square-off time.
- **Acceptance:**
  1. `charges(10000, 10000, "CNC")["dp"] == 15.34`.
  2. `charges(..., auto_square_off=True)["total"]` is ₹59.00 higher than without.
- **Links:** REQ-CORE-02, SWG, CMP.

### BRQ-EXE-09 Entry latency and slippage are not recorded per trade
- **Priority / Type / Effort:** P2 / New / S
- **Problem (evidence):** the entry trigger is the close of a completed 5-minute Yahoo bar (`india-entry/entry.py:20-32`), seen up to `--every 30` seconds later, then ticket, risk check and a typed "yes" before a MARKET order. The journal columns (REQ-OPS-04, `docs/requirements.md:196-198`) hold `entry_plan` and `entry_fill` but no decision time, order type or stop fill vs stop.
- **Why it matters:** without these the fill model (REQ-PAPER-02) and its calibration (REQ-LIVE-07) start from guesses; human-approval latency may dominate slippage for an ORB.
- **Requirement:** Each journal row shall record `trigger_time`, `decision_time`, `order_type`, `entry_slip_ticks` and `exit_slip_ticks`.
- **Acceptance:**
  1. After Monday's paper watches, each trigger row has `trigger_time` and `decision_time`, and the weekly review shows median trigger-to-decision seconds.
- **Links:** REQ-OPS-04, REQ-PAPER-04, REQ-LIVE-07.

### BRQ-EXE-10 MARKET entries through the Kite API: market protection and a capped alternative
- **Priority / Type / Effort:** P2 / New / M
- **Problem (evidence):** sizing defaults to MARKET (`size.py:633`), flatten is MARKET (`ticket.py:948`), the stop leg is SL-M (`ticket.py:9`, `:462`). `india-broker/SKILL.md:146-148` notes Kite may require market protection on API MARKET orders; nothing sets it. Whether SL-M and unprotected MARKET orders are still accepted on the API under SEBI's retail algo framework is unverified: check current with Zerodha.
- **Why it matters:** a rejected stop leg leaves an open MIS position without a stop; an unprotected market entry has unbounded slippage in a fast breakout. -> SEC/ENG for the order path.
- **Requirement:** The entry shall offer an SL-limit (or LIMIT) at trigger + N ticks (default 3) as the default for ORB, and the stop leg's order type shall be confirmed against Kite's current rules before L1.
- **Acceptance:**
  1. Given the KOTAKBANK plan, `india-budget` proposes LIMIT 525.95 (entry + 3 ticks) and sizes the loss cap at that price.
  2. A dated note in `india-broker/SKILL.md` records Kite's accepted order types for MIS entry and stop, with source.
- **Links:** REQ-EDGE-09, roadmap 5.1, REQ-LIVE-02.

## 6. Votes
| Setup or change | Vote | Score /10 | Reason |
| --- | --- | --- | --- |
| 1. ORB intraday setup | revise | 3 | Stay in paper only. History net R is negative in 3 of 4 replays before any slippage; add slippage (BRQ-EXE-01) and the cost-share rule (BRQ-EXE-06) before its numbers mean anything. |
| 2. Monday 2026-12-07 paper watches on CIPLA and KOTAKBANK | approve | 5 | As paper-only practice they are useful for measuring trigger-to-decision latency and would-be slippage (BRQ-EXE-09); CIPLA would also be blocked by cost share (22.8 % of R). No real order. |
| 3. Local dashboard and daily archive | approve | 7 | Performance tab reads `net_inr` (`india-dashboard/serve.py:186-197`), the right number; add cost share and slippage columns once the journal has them. |
| 4. Roadmap sequencing | revise | 6 | Good plan, but REQ-EVAL-07 (replay slippage) must move from P2/W11 to P1/W7 with REQ-EDGE-01, and the NSE rate fix should not wait for REQ-CORE-02 (W3). |

## 7. Guidance and questions for the owner
- Before taking any ORB trade, check the stop width: under about 1.1 % of price, charges alone take more than 10 % of your risk.
- Think in net R: at a 2R target you need about 37 % winners just to break even after charges and normal slippage, not 33 %.
- Fewer, wider trades beat more, tighter ones: brokerage is proportional under ₹66,667 an order, so a bigger position does not dilute the cost; a wider stop with fewer shares does.
- Never let a trade reach Zerodha's auto square-off: it adds ₹50 + GST, more than the whole round trip's other charges.
- Record the price you saw at the trigger and the price you got: that difference is the slippage the replay does not know.

Questions:
1. Has your Zerodha contract note for any recent trade shown NSE transaction charges at 0.00307 %? One real contract note would settle BRQ-EXE-05.
2. Will you accept a LIMIT entry that sometimes misses the breakout (REQ-EDGE-09), in exchange for a capped price?
3. Are you on Kite Connect (paid API) or only Kite MCP? Order-type rules and market protection differ; check current with Zerodha.

## 8. Follow-up on earlier actions
First review.

## 9. Recommended order
1. BRQ-EXE-05: a one-line rate fix in three files, removes a wrong number today.
2. BRQ-EXE-07: lock the three copies together before and after that edit.
3. BRQ-EXE-03: slippage allowance in the loss cap, so the written limit holds.
4. BRQ-EXE-01 and BRQ-EXE-02: make the gate metric honest before REQ-EDGE-01 starts using it (W7).
5. BRQ-EXE-06: cost-share block, reuses the same slippage config.
6. BRQ-EXE-04: paper cash net of charges until `/india-paper` exists.
7. BRQ-EXE-09: start recording latency and slippage from the first paper trigger.
8. BRQ-EXE-08 and BRQ-EXE-10: complete the cost table and the order types before swing and before L1.
