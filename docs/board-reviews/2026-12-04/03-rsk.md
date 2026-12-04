# Board review: Risk Manager (Seat 03, RSK)
*Persona:* ran intraday risk for a broking firm's proprietary book; assumes everything fails on the worst day and reads the ledger, not the intention. *Reviewed:* 2026-12-04, commit 7417a8f (plus uncommitted work listed in `_context.md`). *Scope:* full.

## 1. Verdict
The per-order gate is good: one config, a fingerprinted PASS that the ticket honours, a stop, a per-trade cap that includes charges, and exits that are never blocked by entry limits. But the daily limits are counted from planned risk on records with `status == "placed"` only, so they fail open when a fill is logged any other way, they ignore realised losses beyond the stop, and there is no weekly or monthly cap, no kill switch and no ledger to prove anything. The single most important change: make the daily counters fail closed and count realised loss (BRQ-RSK-01, 02) before any paper ledger is treated as evidence.

## 2. Scorecard
| Criterion | Score /10 | Why (one line) |
| --- | --- | --- |
| Limits defined and single-sourced | 6 | One config file and sensible defaults, but defaults are copied in `check.py:80` and `size.py:57`, no working `trader-in/config.json`, no weekly/monthly limits |
| Pre-trade enforcement | 6 | Fingerprint gate works (`ticket.py:545-570`), but the PASS never expires during the day and the day counters miss `filled`/`approved` records |
| Worst-case loss (gaps, circuits, slippage) | 4 | Stop below the lower circuit is only a warning (`check.py:978`); CNC entries pass with no overnight-gap bound; slippage outside the cap |
| Portfolio and correlation risk | 4 | Daily at-risk sum is the only aggregate; no open-risk across days, no sector cap (REQ-RISK-03 is W6) |
| Kill switch and failure handling | 3 | No STOP file, no flatten-all; a flatten is blocked as a "short" when `portfolio.json` disagrees with the broker |
| Evidence that limits were respected | 2 | No `journal.csv`, no `state/broker.json`, no `state/risk.json`: zero trades, nothing to audit |
| **Overall** | **4.5** | mean 4.17 rounded up to 4.5: the gate code is better than the evidence, and no money is at risk while paper is the only lane |

## 3. What works (keep)
- Every entry needs a stop and the per-trade loss includes round-trip charges: `india-risk/check.py:966-991` (`max_loss = shares x risk + charges`, BLOCK over `max_loss_per_trade_inr`).
- The ticket only treats an order as ready if THIS exact order (entry plus exit legs) passed today: `fingerprint()` at `check.py:559` and `ticket.py:374`, used by `status_of()` at `ticket.py:556-570`; a second yes on the same fingerprint is refused.
- Entry rules never block an exit: `check.py:1048-1052` turns entry-only reasons into warnings when `kind == "exit"`; the order cap does not trap you in a position.
- The daily loss counts each entry's full max loss "win or lose" (`check.py:59`, `1005-1011`), so a winning trade does not buy room for a bigger next one: conservative by design.
- The risk reference price is the HIGHER of the plan entry and a fresh price (`check.py:779-788`), and prices older than 15 minutes are not used (`FRESH_MINUTES = 15`, `check.py:105`).
- `tests/test_risk.py` covers daily loss and trade counts including within one batch (`test_daily_loss_and_trades_per_day`, `test_the_batch_counts_toward_the_daily_limits`); 75 risk/broker/budget tests pass today.

## 3a. Stress table
Current config = example defaults (budget 50,000, max loss 500/trade, 1,500/day, 3 trades, max order 40,000, max position 75 %). Reference trade: KOTAKBANK plan from `trader-in/eval/` (entry 525.80, stop 518.95, risk 6.85/share), about 70 shares, value about 36,800, planned loss about 500 incl. charges.

| Scenario | Loss in rupees (current config) | What stops it today | Pass / fail |
| --- | --- | --- | --- |
| Index -3 % gap down overnight | MIS: 0 (flat by 15:00/15:10). CNC: check.py accepts CNC (`PRODUCTS`, `check.py:733-738`) even though config says MIS: 36,800 x ~3.6 % (beta 1.2) = ~1,325 on a 500-cap trade, GTT fills at the gapped open | Nothing for CNC; next day's daily loss does not see carried positions | Fail (CNC) |
| Stock hits lower circuit after entry (non-F&O, 5 % band, entry at +3 %) | Up to 8 % x 36,800 = ~2,950, and the stop cannot fill while locked | Only a warning "stop below the lower circuit" (`check.py:977-979`); no check of distance to the lower band | Fail |
| Broker down at 15:00 | With an exchange stop leg: ~500 plus Zerodha auto square-off charge (Rs 50 + GST, check current). Without the stop leg (placed only after the entry fills, `ticket.py:631`): open until Zerodha's 15:12/15:25 square-off, unbounded in between | The stop leg if it was placed; Zerodha's RMS | Pass only if the stop leg exists |
| Data feed frozen 20 minutes | Live: the exchange stop bounds it (~500 + slippage). Paper: stops are alerts (`ticket.py:819`); no ring means no paper exit, and the paper exit price is whatever is typed into `ticket.py fill` | Live: stop leg. Paper: nothing | Live pass / paper fail (ledger integrity) |
| Three correlated stops in one bar | 3 x 500 = 1,500 planned + SL-M slippage (~0.1 % x 36,800 x 3 = ~110) = ~1,610, 7 % over the daily cap | Daily at-risk sum caps the planned part | Pass with a known overrun |
| Double order | Same fingerprint twice: refused (`status_of`). But a live order left at `approved` (no `ticket.py result`) or a fill logged with `ticket.py fill` (`status: "filled"`, `ticket.py:710-720`) is not counted by `placed_today()` (`check.py:612`): a re-sized re-proposal passes duplicate, trade-count and daily-loss checks | Owner's memory | Fail |
| Worst day, all together | Planned: 1,500. Realistic: one circuit loss 2,950 + two more trades 1,000 = ~3,950 (8 % of budget), because the daily cap counts planned, not realised, loss | Nothing | Fail |
| Worst week / month | 5 x 1,500 = 7,500 (15 %) / ~22 x 1,500 = 33,000 (66 % of budget), planned basis only | Nothing coded (REQ-RISK-01, W5); REQ-OPS-06 manual weekly stop not yet in a runbook | Fail |

## 4. Findings summary
| ID | Pri | Type | Title | Area | Effort |
| --- | --- | --- | --- | --- | --- |
| BRQ-RSK-01 | P0 | Fix | Daily counters fail open: only `status == "placed"` records count | india-risk | S |
| BRQ-RSK-02 | P1 | Fix | Daily loss counts planned risk, never realised loss | india-risk | S |
| BRQ-RSK-03 | P1 | Fix | A PASS verdict never expires within the day | india-broker | S |
| BRQ-RSK-04 | P1 | Fix | Circuit and gap risk not bounded: stop below lower circuit only warns, CNC passes under an MIS config | india-risk | S |
| BRQ-RSK-05 | P1 | New | Kill switch and one-step flatten that does not depend on `portfolio.json` | india-risk | M |
| BRQ-RSK-06 | P1 | New | Weekly and monthly limits on realised loss before any ledger counts as evidence | india-risk | S |
| BRQ-RSK-07 | P1 | New | No entry is "placed" until its stop leg is recorded | india-broker | M |
| BRQ-RSK-08 | P2 | New | Open-risk across days and sector/index-heavyweight caps | india-risk | M |
| BRQ-RSK-09 | P2 | Fix | One source for limit defaults | india-budget | S |
| BRQ-RSK-10 | P2 | Fix | Working config and manual loss rules not in place (REQ-OPS-06) | owner | S |

## 5. Findings

### BRQ-RSK-01 Daily counters fail open: only `status == "placed"` records count
- **Priority / Type / Effort:** P0 / Fix / S
- **Problem (evidence):** `placed_today()` (`india-risk/check.py:612-614`) keeps only records with `status == "placed"`. `ticket.py fill` writes `status: "filled"` with no `kind` or `max_loss` (`india-broker/ticket.py:710-720`, `cmd_fill` at `909-919`); a live order stays `approved` until the owner runs `ticket.py result` (`ticket.py:861-893`). Either way the entry is invisible to the trade count, the order count, the daily loss and the duplicate check. An entry with no `max_loss` is only warned about (`check.py:656-660`). A missing or misnamed `state/broker.json` is read with `required=False` and resets everything to zero.
- **Why it matters:** The written daily limits (3 trades, 1,500) can be exceeded without any override, the exact P0 definition. On paper it corrupts the evidence for the promotion gate; on live it loses real money beyond the limit.
- **Requirement:** The pack shall count every entry recorded today in `state/broker.json` whatever its status (`approved`, `placed`, `filled`), shall treat an entry with no `max_loss` as having used `max_loss_per_trade_inr`, and shall BLOCK new entries when the state file is missing after an entry was logged today or is unreadable.
- **Acceptance:**
  1. Given a state file with one `approved` live entry and two `filled` buys today, when check.py runs a fourth buy, then it is BLOCKED with "trades: 3 entries today".
  2. Given one `filled` entry with no `max_loss` and a 1,200 at-risk new order, then it is BLOCKED by daily loss (500 + 1,200 > 1,500).
  3. Given an unreadable `state/broker.json`, every entry is BLOCKED and exits still PASS.
- **Links:** extends REQ-SAFE-03 (idempotency) and REQ-REC-01 (unconfirmed orders); -> ENG for the state schema.

### BRQ-RSK-02 Daily loss counts planned risk, never realised loss
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** `loss_today` sums `max_loss` of today's entries (`check.py:654-660`); exits and their fill prices are never read. A trade that gaps through its stop for 2,950 still uses only 500 of the 1,500 budget, so two more entries pass.
- **Why it matters:** The cap is a risk budget, not a loss cap. The worst realistic day is ~3,950 against a written 1,500.
- **Requirement:** The pack shall compute today's used loss as, per entry, the larger of its planned `max_loss` and its realised loss (fills plus charges) once exited, and shall block entries when that sum plus the new order's max loss exceeds `max_daily_loss_inr`.
- **Acceptance:**
  1. Given an entry with max_loss 500 that exited at a loss of 1,300, when a new order with max_loss 400 is checked, then BLOCK (1,300 + 400 > 1,500).
  2. Given the same entry exited at a profit, the used figure stays 500 (no credit for wins).
- **Links:** prerequisite for REQ-RISK-01; -> EXE for the realised P&L calculation.

### BRQ-RSK-03 A PASS verdict never expires within the day
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** `risk_verdict()` (`ticket.py:545-553`) checks only that `risk.json` has today's date and the fingerprint. `cmd_approve` (`ticket.py:782-790`) does not re-check the entry window, the price or the day's counters. A MARKET order passed at 10:00 can be approved at 14:59 after the window, after other trades, and after the price ran away: on KOTAKBANK a 1 % move adds ~5.3 to a 6.85 risk per share, nearly doubling the real loss at the stop.
- **Why it matters:** Time-of-check vs time-of-use: the limit was checked against a world that no longer exists.
- **Requirement:** The pack shall refuse a yes when the PASS is older than 5 minutes (config `risk_verdict_ttl_min`), or when another entry was recorded after the check, and ask for a fresh check.py run.
- **Acceptance:**
  1. Given a PASS at 10:00 and `approve` at 10:06, then "not ready: the risk check is 6 minutes old".
  2. Given PASS for orders A and B in separate runs, A placed, then B's approve is refused until check.py re-runs.
- **Links:** new; touches REQ-TOG-06 arming checks; -> ENG.

### BRQ-RSK-04 Circuit and gap risk not bounded
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** A stop below the lower circuit only warns (`check.py:977-979`); only the upper circuit blocks (`NEAR_CIRCUIT_PCT`, `check.py:849-866`). `PRODUCTS` accepts CNC whatever `config.product` says (`check.py:733-738`), so a delivery trade with a GTT carries overnight gap risk that no daily or open-risk check sees.
- **Why it matters:** A locked lower circuit or a results-day gap turns a 500 trade into 2,950 to 7,500 (20 % band on 37,500).
- **Requirement:** The pack shall BLOCK an entry whose stop is at or below today's lower circuit or whose position value x (distance from entry to the lower circuit) exceeds 3 x `max_loss_per_trade_inr`, and shall BLOCK a product other than `config.product` unless `allow_delivery: true`.
- **Acceptance:**
  1. Given a 5 % band stock with previous close 100, entry 103, stop 94.90, then BLOCK "stop below lower circuit 95.00".
  2. Given config product MIS and an order with product CNC, then BLOCK "product".
- **Links:** new; REQ-RISK-03 for the overnight part; -> MKT for band data, SWG for the swing lane's own gap rule.

### BRQ-RSK-05 Kill switch and one-step flatten that does not depend on `portfolio.json`
- **Priority / Type / Effort:** P1 / New / M
- **Problem (evidence):** No STOP file or halt anywhere (`grep` of all tools). Emergency exit today is `ticket.py flatten` (one symbol, `ticket.py:922-981`) then check.py, show, yes, cancel each leg with its own approval, then place. check.py decides exit vs entry from `portfolio.json` shares (`check.py:803-810`); if that file is missing or behind the broker, the flatten SELL is an "entry" and is BLOCKED as a short (`check.py:894-899`).
- **Why it matters:** The one action that must always work can be blocked by the pack's own bookkeeping, and takes several minutes.
- **Requirement:** The pack shall provide `trader-in/STOP` (REQ-RISK-04) that blocks every entry path, and a `flatten --all` ticket built from the broker's positions that check.py always treats as an exit when tagged `indiaflatten` and the qty matches the broker positions file.
- **Acceptance:**
  1. Given STOP exists, the next entry is BLOCKED "kill switch" and an exit PASSes.
  2. Given no `portfolio.json` and a broker positions file with 70 KOTAKBANK, `flatten --all` produces one SELL 70 that PASSes.
  3. A timed drill from "decide" to "ticket ready" under 60 seconds, recorded in the runbook.
- **Links:** sharpens REQ-RISK-04 (ETA W5): pull to W2, it is 0.5 d; REQ-REC-02.

### BRQ-RSK-06 Weekly and monthly limits on realised loss before any ledger counts as evidence
- **Priority / Type / Effort:** P1 / New / S
- **Problem (evidence):** No weekly or monthly key in `india-budget/config.example.json` or `check.py` DEFAULTS (`check.py:80-87`). Worst planned week 7,500 (15 %), month 33,000 (66 % of budget).
- **Why it matters:** Daily limits alone let a bad week compound; paper results from a book with no weekly stop do not represent the live rules.
- **Requirement:** As REQ-RISK-01, counted on realised loss per BRQ-RSK-02, with defaults 3,000/week and 5,000/month (6 % / 10 % of a 50,000 budget), plus "three losing days in a week" as a stop.
- **Acceptance:**
  1. Given realised losses 1,200 + 1,000 + 900 this week, the next entry is BLOCKED "weekly loss"; exits pass.
- **Links:** REQ-RISK-01 (W5), REQ-RISK-02; land before the paper engine produces promotion evidence (REQ-PAPER).

### BRQ-RSK-07 No entry is "placed" until its stop leg is recorded
- **Priority / Type / Effort:** P1 / New / M
- **Problem (evidence):** For MIS the stop and target legs are placed "after the entry fills ... each its own Allow once card" (`ticket.py:631`); nothing records whether the stop leg was placed, and check.py does not look for open positions without a stop.
- **Why it matters:** Between the entry fill and the stop leg the position is naked; a stalled chat, a denied card or an expired session leaves it open until the 15:12/15:25 square-off.
- **Requirement:** The pack shall record the stop leg's broker id against the entry and BLOCK new entries while any open position has no recorded live stop.
- **Acceptance:**
  1. Given an entry `placed` with no stop leg recorded after 60 seconds, the next check.py BLOCKS all entries "naked position KOTAKBANK" and the dashboard shows it.
- **Links:** new; REQ-REC-01, REQ-TOG-08 disarm triggers; -> EXE (SL-M slippage), ENG.

### BRQ-RSK-08 Open-risk across days and sector/index-heavyweight caps
- **Priority / Type / Effort:** P2 / New / M
- **Problem (evidence):** The only aggregate is today's planned at-risk (`check.py:1005-1011`). Carried CNC positions and same-sector entries (e.g. HCLTECH and TECHM in today's evals) are not combined.
- **Why it matters:** One bad index or sector bar hits every position; acceptable at 3 MIS trades of 500, not once swing or larger sizes arrive.
- **Requirement:** As REQ-RISK-03, with open risk = sum over all open positions (any day, any product) of qty x (price - stop), and at most 1 position per NSE sector index and 2 NIFTY 50 heavyweights at once.
- **Acceptance:** Tests where each cap is the binding one, including a carried CNC position from yesterday.
- **Links:** REQ-RISK-03 (W6); -> SWG.

### BRQ-RSK-09 One source for limit defaults
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** The limit defaults are written three times: `india-budget/config.example.json`, `india-budget/size.py:57`, `india-risk/check.py:80`; `charges()` three times (`_context.md` section 3).
- **Why it matters:** A limit changed in one place and not another makes sizing and the check disagree silently.
- **Requirement:** The pack shall load limit defaults from one module (india_core) and a test shall assert size.py and check.py see identical limits.
- **Acceptance:** `tests/test_repo` fails if any tool defines its own `max_loss_per_trade_inr` default.
- **Links:** REQ-CORE-01; -> ENG.

### BRQ-RSK-10 Working config and manual loss rules not in place
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** No `trader-in/config.json` (`_context.md` section 4), so `max_trades_per_day` is 3, not the 2 that REQ-OPS-06 asks for; the manual weekly stop is not written in any runbook.
- **Why it matters:** The first paper weeks run on looser rules than the plan says.
- **Requirement:** As REQ-OPS-06, before Monday 2026-12-07 09:15.
- **Acceptance:** `trader-in/config.json` exists with `max_trades_per_day: 2`, `paper: true`; runbook lists the day/week/month stops in section 7.
- **Links:** REQ-OPS-06 (W1).

## 6. Votes
| Setup or change | Vote | Score /10 | Reason |
| --- | --- | --- | --- |
| ORB intraday setup (entry + exit + Time Machine gate) | revise | 4 | Stay in paper; all four replays fail the owner's own gate and the paper ledger cannot yet be trusted (BRQ-RSK-01, 02); not eligible for anything more |
| Monday 2026-12-07 paper watches on CIPLA and KOTAKBANK | approve | 6 | Pop-up only, no order path; tag them "practice, failed gate", exclude from evidence, and set the working config first (BRQ-RSK-10) |
| Local dashboard and daily archive | approve | 7 | Read-only, and a hashed daily archive is the audit trail this seat needs; add limits-used and naked-position panels later |
| Roadmap sequencing | revise | 6 | Pull BRQ-RSK-01, REQ-RISK-04 kill switch and REQ-RISK-01 (realised basis) to W1-W3, ahead of the paper engine whose ledgers they are meant to police |

## 7. Guidance and questions for the owner
- Your loss rules, in plain words (suggested, adjust to your means; not advice):
  - **Day:** stop for the day after 1,500 lost or after 2 losing trades, whichever comes first, and do not re-enter a stock you were stopped out of.
  - **Week:** stop for the week after 3,000 lost or 3 losing days.
  - **Month:** stop for the month after 5,000 lost (10 % of the budget) and bring the journal to the board before trading again.
- Run check.py again just before every yes; a PASS from earlier in the day is not a PASS now.
- Log every fill through the ticket flow, never by hand only; until BRQ-RSK-01 is fixed a hand-logged fill does not count toward your limits.
- In live trading, do not leave the screen between the entry fill and the stop leg being confirmed in Kite.
- Keep Kite's web or app positions page open as the manual kill switch until REQ-RISK-04 exists.
- Questions: (1) What is the most you are willing to lose in a month before stopping for good, in rupees? (2) Will you ever hold CNC from the day-trade lane, or should CNC be blocked there? (3) For a stock locked at the lower circuit at 15:25, do you know what Zerodha does with the MIS position (check current Zerodha terms)?

## 8. Follow-up on earlier actions
First review.

## 9. Recommended order
1. BRQ-RSK-01: counters must fail closed before any paper day is counted.
2. BRQ-RSK-10: the working config, five minutes, before Monday.
3. BRQ-RSK-03: re-check at the yes, small and closes a real gap.
4. BRQ-RSK-02 then BRQ-RSK-06: realised-loss basis, then week/month on top of it.
5. BRQ-RSK-05: kill switch and robust flatten.
6. BRQ-RSK-04: circuit and product rules.
7. BRQ-RSK-07: stop-leg tracking, required before live L1.
8. BRQ-RSK-08, BRQ-RSK-09: portfolio caps and single-sourced defaults with india_core.
