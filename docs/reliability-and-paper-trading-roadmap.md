# Reliability, Paper Trading, Swing Trading and Review Board Roadmap

> Status: proposal, revised 2026-12-04. Nothing in this document is built yet
> unless it says "today". It is an engineering and testing roadmap, not
> investment advice and not a promise of profit.

## Contents

1. [Purpose and ground rules](#1-purpose-and-ground-rules)
2. [Where the pack stands today](#2-where-the-pack-stands-today)
3. [Use the skills better, starting now](#3-use-the-skills-better-starting-now)
4. [Make it reliable: engineering changes](#4-make-it-reliable-engineering-changes)
5. [Better expected profit: the levers](#5-better-expected-profit-the-levers)
6. [Goal-driven trading and confidence-based allocation](#6-goal-driven-trading-and-confidence-based-allocation)
7. [Real-time dummy (paper) trading](#7-real-time-dummy-paper-trading)
8. [Swing trading](#8-swing-trading)
9. [The review board](#9-the-review-board)
10. [From paper to real money](#10-from-paper-to-real-money)
11. [Delivery plan and acceptance checks](#11-delivery-plan-and-acceptance-checks)
12. [User interface and dashboard: local and cloud](#12-user-interface-and-dashboard-local-and-cloud)
13. [Automation: the autopilot with little human in the loop](#13-automation-the-autopilot-with-little-human-in-the-loop)
14. [Appendix: metrics, files and commands](#14-appendix-metrics-files-and-commands)

---

## 1. Purpose and ground rules

The goal is a pack you can trust to do three things, in this order:

1. **Never lose money by accident**: no stale data, no duplicate order, no
   missed stop, no rule bypassed.
2. **Measure honestly**: every result net of charges and slippage, out of
   sample, with enough trades to mean something.
3. **Find and keep only the setups that earn**: trade the ones whose measured
   net expectancy is positive, drop the rest, and size them sensibly.

Ground rules that apply to every section:

- No software or review can guarantee profit. SEBI's own study found that about
  7 in 10 intraday cash-segment traders lost money in FY 2022-23. A positive
  expectancy is a hypothesis to test, never an acceptance criterion.
- Paper first. Real money only after the promotion gate in section 10, and
  then small.
- Keep the user's explicit "yes" and Claude's "Allow once / Deny" card on
  every live order. Automation may suggest; it does not place orders by itself.
- Market rules, broker charges and tax rules change. Treat every number here
  (session times, charges, tick sizes) as dated input to verify against NSE,
  SEBI and the broker before use.

## 2. Where the pack stands today

### Strengths

- Eleven skills cover the whole intraday chain: scanner → news → entry → exit
  → time machine → budget → risk → broker, plus alerts, results analyst and
  insider tracker.
- Plain standard-library Python, offline unit tests on real fixtures
  (`python -m unittest discover -s tests -v`, about 5,500 lines of tests).
- Safe defaults in [india-budget/config.example.json](../india-budget/config.example.json):
  `paper: true`, stop required, ₹500 max loss a trade, ₹1,500 a day, 3 trades
  a day, no margin, no shorting, no options.
- India-specific care: IST, NSE holidays, closing-auction (CAS) stocks and the
  15:12 / 15:25 MIS square-off, tick sizes, circuit bands, BE/BZ trade-to-trade.
- Charges are counted in every max loss and every replay.
- Broker data is preferred over Yahoo for the trade itself (`--broker-bars`,
  `--broker-ltp`, `--broker-instrument`).

### Gaps that matter for reliability and profit

| # | Gap | Why it matters |
| --- | --- | --- |
| G1 | Paper "fill" is a bookkeeping entry at the plan or limit price unless `--fill-price` is given ([ticket.py](../india-broker/ticket.py) `cmd_approve`). | Paper P&L is too optimistic: no slippage, no missed fills, no gap through the stop. |
| G2 | Alerts and entry watching run only when someone calls `check`. | A sleeping laptop or a missed poll misses the stop. The paper stop is "watched" only as often as you ask. |
| G3 | No data-freshness gate. Yahoo bars can be delayed, missing the 09:15 volume, or a tick off. | A trade can be decided on stale or wrong data. |
| G4 | The Time Machine samples 5-minute moves from ~60 sessions. | Good for "what could happen", not proof of an edge. Small sample, one regime, bar-level execution. |
| G5 | No trade journal or performance report across days. | You cannot tell which setup earns and which loses. |
| G6 | No market-regime or index filter (NIFTY trend, India VIX, breadth). | Breakouts behave very differently in trending and choppy markets. |
| G7 | Long-only, intraday only. CNC exists as an order shape but there is no swing workflow. | Swing needs its own rules, data and overnight risk model. |
| G8 | No restart reconciliation with the broker's positions and orders. | After a crash the local ledger and the broker can disagree. |
| G9 | No independent review of changes or of results. | The author grades their own work. |

The README's own worked example shows the core problem clearly: RELIANCE's
opening-range breakout had an average **+0.047 R before charges and −0.058 R
after them**. A thin edge is wiped out by costs. Most of the profit work is
about that gap.

## 3. Use the skills better, starting now

These need no code changes.

### 3.1 A daily runbook

| Time (IST) | Step | Skills |
| --- | --- | --- |
| Evening before | Pre-market daily scan of NIFTY 50 / NIFTY 500, results calendar, insider and bulk deals. Write a short watchlist (5-10 names) with a reason for each. | `/india-scanner`, `/india-analyst`, `/india-insiders` |
| 08:45-09:10 | News on the watchlist; drop any name with results, a board meeting or a regulatory order today. Log in to Kite. | `/india-news`, `/india-broker` (login) |
| 09:15-09:30 | Do nothing. Let the opening range form. | - |
| 09:30-10:30 | ORB scan, entry watch on 2-3 names only, once per closed 5-minute candle (see 3.6). For every trigger: exit plan → time machine → budget → risk → ticket. | `/india-scanner`, `/india-entry`, `/india-exit`, `/india-timemachine`, `/india-budget`, `/india-risk`, `/india-broker` |
| While open | Alerts on stop, target and flat-by, checked by a loop, not by memory (`/loop 2m` on `alerts.py check`). | `/india-alerts` |
| 15:00 / 15:10 | Flat by. Flatten tickets for anything still open. | `/india-broker flatten` |
| After close | Journal every trade and every skipped trigger (section 3.3). | - |
| Weekly | Per-setup review: trades, win rate, net R, slippage. Retire a setup that is negative after enough trades. | - |

### 3.2 Habits that raise the quality of each trade

- **Use broker data for the trade.** Pass Kite's `get_historical_data`,
  `get_ltp` and `search_instruments` answers with the `--broker-*` flags.
  Yahoo is fine for the scan, not for the entry, stop and fill.
- **Make the Time Machine a gate, not a report.** Skip a trade when its net
  average R is negative, or when the history shows fewer than about 20 past
  firings. The README example (net −0.058 R) is a trade to skip.
- **Trade fewer, more liquid names.** Start with the NIFTY 50. Wider spreads
  and thin books on small caps turn a planned stop into a worse fill.
- **Prefer targets of 1.5R-2R over 1R** when the replay supports them. With
  round-trip charges fixed in rupees, a bigger winning move pays the same costs.
- **Avoid tiny positions.** Charges are a larger share of a small trade. Check
  that charges are well under, say, 10 % of the planned risk; if not, skip.
- **Respect the entry window.** The defaults (no entries before 09:30 or after
  14:45) exist for good reasons: the open is noisy and late entries have little
  time left before flat-by.
- **Never move a stop down.** Moving it up to break-even after +1R is fine and
  can be a rule.
- **Write one line of "why" before every ticket.** It makes the journal and
  the review possible.

### 3.3 Keep a trade journal from day one

Even before any code exists, keep `trader-in/journal.csv` with one row per
trigger (taken or skipped):

```
date,symbol,setup,signal_time,entry_plan,entry_fill,stop,target,qty,exit_time,exit_price,exit_reason,gross_inr,charges_inr,net_inr,r_multiple,tm_net_avg_r,nifty_trend,vix,taken,why,lesson
```

The skipped rows matter: they tell you whether your filters help or hurt.

### 3.4 Configuration to start with

Keep the defaults while paper trading. Two changes are worth considering:

- `max_trades_per_day: 2` while learning; fewer trades, more attention each.
- Add a weekly loss limit (needs code, see 4.4); until then, stop for the
  week by hand after three losing days.

### 3.5 How often to run each skill

Signals are not frequent by design. The setups (opening-range breakout,
20-day high, bull flag) fire at most once per stock per day, the default
config allows 3 trades a day, and entries are allowed only from 09:30 to
14:45. Only the **watching** (entry triggers, and stop/target once in a
position) needs to run continuously; the full chain runs once per trade.

| Skill | Frequency | When (IST) |
| --- | --- | --- |
| `/india-scanner` daily scan | Once | Evening before, or about 08:30 |
| `/india-insiders`, `/india-analyst` | Once a day or weekly | Evening |
| `/india-news` | 2-3 times | About 08:45, about 12:00, and before every trade |
| `/india-scanner orb` | Once, maybe twice | About 09:35 (after the range forms), optionally 10:15 |
| `/india-entry watch` | Once per closed candle, on 2-3 shortlisted stocks only | 09:30 until a trigger, the trade limit, or about 10:30-11:00 |
| `/india-exit` → `/india-timemachine` → `/india-budget` → `/india-risk` → `/india-broker` | Only when an entry triggers, once per trade | 1-2 minutes |
| `/india-alerts check` | Every 1-2 minutes while a position is open | From the fill until flat-by (15:00 / 15:10) |
| `/india-broker flatten` | Once, if anything is still open | At flat-by |

A typical day is 10-15 tool runs plus two watch loops:

```
08:45  /india-news on the watchlist
09:35  /india-scanner orb               → shortlist 2-3 stocks
09:35  india-entry watch on the shortlist (see 3.6)
       → on a trigger: exit → timemachine → budget → risk → broker (one pass)
       → stop watching once the trade limit is reached
fill   /loop 2m /india-alerts check
15:00  flatten anything still open, write the journal
```

For swing trading (section 8) it is even less: once in the evening (scan,
plans, GTTs) and once in the morning (gap check, GTT update). No intraday
watching is needed because the broker's GTT holds the stop and target.

### 3.6 Entry timing: once per candle, just after it closes

The entry fires only when a **completed** bar closes above the level, so
checking inside a candle adds nothing. With 5-minute bars, candles close at
09:35, 09:40, 09:45 and so on; check a few seconds after each close
(09:35:05, 09:40:05, ...), not at a random point within the five minutes.

**Option 1: `entry.py watch` (recommended, aligned to the candle close)**

```bash
python3 india-entry/entry.py watch RELIANCE --every 30 --until 11:00
python3 india-entry/entry.py watchlist      # every hit in trader-in/watchlist.json
```

- Sleeps until about 2 seconds after each bar closes, then fetches it.
- If Yahoo has not posted the new bar yet (often late), re-polls every
  `--every` seconds until it appears.
- Prints one line per closed bar; stops on a trigger or at `--until`.
- Runs in a terminal without Claude.

**Option 2: a Claude loop (`/loop 5m` on `entry.py check`)**

Works, but `/loop 5m` counts from when it starts, not from the candle close.
Started at 09:37, every check lands 2 minutes after a close and you act 2
minutes late. Start it just after a close (for example 09:35:10), or prefer
option 1.

**Points to remember**

- **Data delay:** Yahoo's free bars can appear 30-60 seconds or more after
  the close; the broker's candles arrive within seconds. Confirm the trigger
  on the broker's candle before the real order.
- **Stops and targets need faster checks** than entries, because price can
  touch them inside a bar: every 1-2 minutes on paper. With real money,
  place the SL-M stop and LIMIT target at the broker right after the fill (as
  `/india-budget` already plans), so the exchange enforces them and the
  alerts are only a backup.
- **Do not poll Yahoo faster** than this; the data is not fresher and you may
  be rate-limited.
- **1-minute bars** (`--interval 1m`) mean a check every minute and an
  earlier trigger, but more false breakouts. Stay on 5-minute bars unless the
  journal shows 1-minute does better.
- **Stop watching** after the trade limit or about 11:00; late opening-range
  breakouts tend to be weaker, and the risk check blocks entries after 14:45.
- **Keep the machine awake** during market hours: today the watching depends
  on a running terminal or Claude loop (gap G2). The standalone
  `/india-paper run` in section 7 and a broker streaming feed would remove
  that dependency.
- **Slash commands need the skills installed.** If `/india-entry` is not
  available in a session, copy the `india-*` folders into your skills folder
  (see the README's Install section) or run the Python scripts directly as
  shown above.

## 4. Make it reliable: engineering changes

### 4.1 Data quality as a trade gate (P0)

For every quote, candle and instrument record keep: source, exchange, symbol
and token, exchange timestamp, retrieval timestamp, interval and adjustment
status. Add a `preflight` step (a shared module used by entry, risk and broker)
that returns PASS or BLOCK with reasons:

- market session open, not a holiday, not in the closing auction;
- last quote younger than N seconds (configurable, for example 10 s with a
  broker feed, 90 s otherwise); bars in order, none missing, none duplicated;
- instrument identity matches (symbol, token, exchange, series EQ);
- today's circuit limits and tick from the broker, not yesterday's file;
- no corporate event today (results, board meeting, ex-date) unless allowed;
- Yahoo and broker agree within a tick or two when both are present.

A BLOCK stops new entries but never blocks an exit.

### 4.2 One shared core library (P1)

Today each script carries its own copy of tick sizes, IST conversion, holiday
loading, CAS status and charges (for example `tick_size` and `to_ist` appear
in both `ticket.py` and `alerts.py`). Move them into one `india_core/` module
with its own tests, so a rule change (a new tick table, a new square-off time,
new charges) is made once. Keep the "no pip install" promise: still standard
library only.

### 4.3 Paper-only boundary enforced in code (P0)

- Paper mode must be unable to produce a live order call. Test it: with
  `paper: true`, no code path returns a `place_order` / `modify_order` /
  `cancel_order` / `place_gtt_order` instruction marked executable.
- Separate config files for paper and live (`config.paper.json`,
  `config.live.json`), and a startup check that fails closed when they are
  mixed up.
- Idempotency: every order intent has an ID; replaying the same event never
  creates a second fill.

### 4.4 Risk controls at portfolio level (P1)

Add to [india-risk/check.py](../india-risk/check.py):

- weekly and monthly loss limits, not only daily;
- a cool-down after N consecutive losses (for example 2) for the rest of the
  day;
- maximum open risk across all positions, and maximum positions per sector;
- a kill switch file (`trader-in/STOP`) that blocks all new entries at once;
- an override log: who, when, which rule, why. Every override is reviewed by
  the board (section 9).

### 4.5 Operations and recovery (P1)

Explicit states and tests for: feed disconnect and reconnect, stale data,
duplicate signals, process restart, partial fills, unconfirmed orders,
cancel/replace races, and a local ledger that differs from the broker. On
restart, read the broker's positions and orders (read-only) and reconcile
before allowing any new entry.

### 4.6 Tests that prove the whole chain (P1)

Add end-to-end tests that run one recorded day through scanner → entry → exit
→ budget → risk → paper fill → alerts → flatten, and assert the final ledger.
Add a "golden day" for each of: clean target hit, stop hit, gap through the
stop, circuit freeze, data outage mid-trade, CAS stock flatten at 15:00.

## 5. Better expected profit: the levers

Expected profit per trade is:

```
net expectancy = (win rate × average win) − (loss rate × average loss) − charges − slippage
```

Every lever below works on one term of that line. None is proven for this pack
yet; each must pass the walk-forward test in 5.6 before it is used with money.

### 5.1 Cut the cost drag (biggest, most certain lever)

- Fewer, better trades: the fixed part of the charges is paid on every round
  trip.
- Larger R targets where the replay supports them (see 3.2).
- Limit orders for entry where the setup allows, to reduce slippage; measure
  fill rate versus missed trades.
- Skip trades where charges + expected slippage exceed a set share of the
  planned risk.
- Compare MIS intraday with a short swing (CNC) for the same signal: holding
  longer can make the move larger relative to costs, but adds overnight gap
  risk and different charges (section 8).

### 5.2 Filter for the right market

Add a regime check and record it on every trade, then let the data decide
whether it helps:

- NIFTY 50 above or below its 20-day and 50-day averages; NIFTY's own opening
  range direction.
- India VIX level and change.
- Breadth: share of NIFTY 500 stocks above their 20-day average.
- Sector index trend for the stock's sector.

A common finding in breakout systems is that they work better when the index
trends the same way, but this must be measured on this pack's own trades.

### 5.3 Filter for the right stock

- Relative strength versus NIFTY over 20 and 60 days.
- Relative volume in the opening range (today's volume vs the same 15 minutes
  on recent days).
- Opening gap size: very large gaps often fade; record and test.
- Liquidity floor: average daily turnover and spread.
- News and events: avoid result days unless that is the setup.

### 5.4 Better exits

Test, one at a time and out of sample:

- break-even stop after +1R;
- partial exit at 1R, trail the rest (ATR or previous bar low);
- time stop: exit if the trade has not moved 0.5R in N bars;
- end-of-day exit versus fixed target.

### 5.5 Sizing

Keep fixed rupee risk per trade (the pack's current rule) until the
confidence model in section 6 is calibrated; section 6 then varies the risk
per trade with measured confidence, inside hard caps. Never increase size
after a losing streak to "win it back". Full Kelly sizing is too sensitive to
estimation error and should not be used; a small fraction of it is an option
only after a large sample (6.4).

### 5.6 How to prove a lever works

- Chronological splits: build on older data, validate on newer, keep a final
  untouched holdout.
- Walk-forward: re-fit on a rolling window, test on the next unseen window.
- Report trade count, net expectancy with a confidence interval, profit
  factor, max drawdown, worst losing streak, exposure.
- Compare against simple baselines: no trade, random entry with the same
  stops, buy-and-hold NIFTY.
- Record code version, config, data version and random seed so any result can
  be reproduced.
- Change one thing at a time. Count how many variants were tried; the more
  you try, the more one will look good by luck.

Longer history is needed than Yahoo's 60 days of 5-minute bars. Options: save
the broker's candles every day from now on (see 7.4 "tape recorder"), or a
paid historical data source.

## 6. Goal-driven trading and confidence-based allocation

### 6.1 What this adds

Today the pack sizes each trade on its own, with the same max loss for every
trade (`max_loss_per_trade_inr`), and knows nothing about the user's goals.
This section adds two capabilities:

1. **Understand the user**: capital, profit expectation, loss tolerance,
   style and time, and turn them into trading parameters, with an honest
   check of whether the expectation is realistic.
2. **Split the money by confidence**: when several candidates are available,
   the agents decide on their own how much to put into each, more into the
   ones with higher measured confidence of a net profit, less or nothing into
   the rest. Amounts are deliberately **not** equal.

Two rules keep this safe:

- **Confidence is earned from data, not guessed.** It comes from measured
  net results (paper ledger, walk-forward tests, Time Machine history). An
  AI's opinion can lower it, never raise it.
- **Autonomy works inside a fence.** The agents decide the ranking and the
  split within the user's limits. They can always reduce risk on their own;
  increasing it, or sending a live order, follows the user's limits and the
  toggle rules (10.4).

### 6.2 New skill: `/india-profile` (the user's goals and parameters)

A short guided interview, repeated whenever circumstances change, that writes
`trader-in/profile.json`:

| Question | Field | Used for |
| --- | --- | --- |
| Total money you could invest | `capital_total_inr` | Upper bound |
| Money set aside for trading (losable without hurting your life) | `capital_trading_inr` | The only money the system may use |
| Profit you expect (per month or year, ₹ or %) | `target_return` | Realism check and progress reports |
| Largest fall you can accept before stopping (₹ or %) | `max_drawdown` | Hard stop for the whole account |
| Max loss per day / week / month | `loss_limits` | Fed to `/india-risk` |
| Style: intraday, swing or both, and split between them | `style`, `style_split` | Which skills and budgets run |
| Time available during market hours | `attention` | Number of watched stocks and trades a day |
| Experience | `experience` | Starting risk level (beginners start lowest) |
| Stocks or sectors to avoid, and why | `exclusions` | Scanner and risk filters |
| Autonomy level wanted (6.5) | `autonomy` | What the agents may decide alone |

**Realism check.** The skill turns the target into what it would require
and says plainly whether that fits the measured numbers:

```
expected monthly profit ≈ trades per month × average risk per trade (₹) × net expectancy (R)
```

Example: 40 trades a month × ₹400 average risk × +0.10 R net = about **₹1,600
a month** (1.6 % on ₹1,00,000). A target of 10 % a month (₹10,000) would need
six times the risk on every trade; at that size the monthly loss limit
would be broken by an ordinary losing streak. The skill would answer: "Your
target is not supported by the evidence. Here is what is: ₹X to ₹Y a month
(10th to 90th percentile), with a Z % chance of a losing month." It never
raises risk to reach a target.

The range comes from resampling the user's own journal or paper results
(bootstrap of the net R per trade), not from a formula with one number. With
fewer than about 30 trades the skill says "not enough data to estimate" and
shows only the risk side.

**Output:** `profile.json` plus a generated config (`config.json` limits and
`live_limits` in `mode.json`) that the user reviews before it is saved. The
profile never sets a limit looser than the current hard caps without the
user's explicit confirmation.

### 6.3 Confidence score per candidate

For every candidate trade (a triggered intraday entry, or a swing plan), a
new step computes:

- **expected net R**: the expected result per trade after charges and
  slippage, in units of planned risk;
- **uncertainty**: a range around it (for example the 80 % interval);
- **confidence tier**: none / low / medium / high, from the **lower end** of
  that range, not the middle.

Evidence used, each with a weight that is itself tested:

| Evidence | Source |
| --- | --- |
| The setup's measured net expectancy and trade count | Paper ledger, walk-forward report (5.6) |
| This stock's history for this setup: past firings, net avg R | `/india-timemachine` |
| Regime match: does today's market resemble the regime where the setup earned? | Filters in 5.2 |
| Stock quality: relative strength, relative volume, liquidity, spread | Filters in 5.3 |
| Cost share: charges + slippage as % of planned risk | `/india-budget` |
| Event risk: results, board meeting, regulatory news | `/india-news`, `/india-analyst` |
| Data quality | Preflight (4.1) |

**Shrinkage for small samples.** A result measured on few trades is pulled
toward zero:

```
adjusted expectancy = measured × n / (n + k)      (for example k = 50)
```

With 10 trades at +0.40 R the adjusted value is +0.07 R; with 200 trades at
+0.20 R it is +0.16 R. This stops a lucky streak on a handful of trades from
getting a large allocation.

**AI judgement.** An agent may read the news, the filings and the chart and
**lower** the tier by one step with a written reason ("results tomorrow",
"promoter pledge filed today"). It may not raise the tier. Every adjustment
is logged and later checked: if the agent's downgrades do not improve
results, the board removes that power.

**Calibration is required before use.** Each trade records its predicted
tier and expected R. Once there are at least about 30 trades per tier, a
weekly check compares predicted with realised net R per tier. Confidence-
based sizing is switched on only if high-tier trades really did better than
medium, and medium better than low. Otherwise sizing stays at equal risk and
the model is reworked. The check repeats every week; a model that stops
being calibrated switches itself off.

### 6.4 New skill: `/india-allocate` (splitting the money)

Runs after the candidates are scored, before `/india-budget` and
`/india-risk`. It allocates **risk first, then rupees**:

1. **Drop** candidates with tier none or low (expected net R not clearly
   above zero).
2. **Risk per trade** = base risk × tier multiplier, for example:

   | Tier | Multiplier | With base risk ₹500 |
   | --- | --- | --- |
   | none / low | 0 (skip) | ₹0 |
   | medium | 0.6 | ₹300 |
   | high | 1.2 | ₹600 |

   Optionally, after a large calibrated sample (several hundred trades), a
   **quarter-Kelly** fraction from the adjusted expectancy and win rate,
   capped by the same maximum multiplier.
3. **Shares** = risk ÷ stop distance (whole shares, charges included as
   `/india-budget` does today).
4. **Caps**, applied in order, each one able only to reduce:
   - maximum per stock (for example 40 % of trading capital);
   - maximum per sector and for highly correlated stocks (treated as one);
   - total open risk at once and the daily risk budget;
   - cash buffer;
   - minimum sensible order (charges under the set share of risk, 3.2);
   - live lane limits when live (10.4).
5. **Rank** by expected net ₹ after caps, and fill the day's risk budget from
   the top. Leftover money stays in cash; there is no rule to use it all.

**Worked example** (illustrative numbers, not a recommendation). Trading
capital ₹1,00,000, cash buffer 10 %, per-stock cap 40 % (₹40,000), daily risk
budget ₹1,500, base risk ₹500:

| Stock | Price | Stop distance | Adjusted net R | Tier | Risk before caps | Shares | Amount | Note |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | ₹1,000 | ₹10 | +0.30 | high | ₹600 | 40 | ₹40,000 | Per-stock cap cut 60 shares to 40; risk ₹400 |
| B | ₹500 | ₹6 | +0.15 | medium | ₹300 | 50 | ₹25,000 | |
| D | ₹250 | ₹4 | +0.12 | medium | ₹300 | 75 | ₹18,750 | |
| C | ₹2,000 | ₹25 | −0.02 | none | ₹0 | 0 | ₹0 | Skipped: no measured edge |

Result: ₹83,750 invested in unequal amounts, ₹1,000 total risk (within the
₹1,500 budget), C not traded. Expected net result about ₹120 + ₹45 + ₹36 ≈
₹200 for these three trades, with a wide range around it: most single days
will be a loss or a gain far from ₹200. Charges are left out of this table
for clarity; the real calculation includes them.

**Output:** `trader-in/allocation.json`: each candidate's evidence, tier,
expected R and range, multiplier, every cap that bit, final quantity and
amount, and the reason for any skip. `/india-budget` then writes the orders
from it, and `/india-risk` checks each as today.

### 6.5 Autonomy levels

Set in `profile.json → autonomy`; the default is level 1.

| Level | The agents decide alone | The user decides |
| --- | --- | --- |
| 0 Advise | Nothing; they show ranking and suggested split | Everything |
| 1 Allocate on paper (default) | Ranking, split, skip, paper orders | Every live order (typed yes), profile and limits |
| 2 Allocate live, confirm orders | Ranking, split, skip, preparing live tickets | A yes per live order, as today |
| 3 Full auto (not planned now) | Everything inside the fence | Only the fence | 

At every level the agents may on their own: skip a trade, reduce size, stop
for the day, and disarm live (10.4). They may never on their own: raise a
limit, raise the base risk, re-enable a disabled setup, or arm live. Level 3
is out of scope for the same reasons as `live-auto` in 10.4.

### 6.6 Feedback loop

- After every trade: update the setup's and stock's statistics and the
  per-tier calibration.
- Weekly: re-check calibration (6.3); report realised vs expected profit and
  the range; flag setups whose adjusted expectancy fell below zero (they drop
  to tier none automatically).
- Monthly: `/india-profile` progress report: profit vs target, drawdown vs
  limit, and whether the target is still realistic. If behind target, the
  answer is never more risk; it is fewer, better trades or a lower target.
- The board (section 9) reviews the confidence model and allocator like any
  other strategy change: QNT for calibration and overfitting, RSK for caps
  and concentration, PSY for whether the user overrides the allocator.

### 6.7 Swing trading

The same allocator works for swing (section 8) at portfolio level, with
three differences: risk per position is sized for a gap past the stop
(8.2), correlation and sector caps matter more because positions are held
together for days, and the intraday and swing lanes get separate risk
budgets from `profile.json → style_split`, so one cannot borrow from the
other.

### 6.8 Requirements

| ID | Requirement | Acceptance check |
| --- | --- | --- |
| REQ-GOAL-01 | `/india-profile` captures the fields in 6.2 and writes `profile.json`. | Re-running with the same answers produces the same file; missing answers fall back to the safest default. |
| REQ-GOAL-02 | Realism check of the target against measured results. | Prints required risk, the expected range (10th-90th percentile) and the chance of a losing month; says "not enough data" under ~30 trades. |
| REQ-GOAL-03 | Generated limits never looser than current caps without explicit confirmation. | Test: a profile asking for higher risk produces a confirmation prompt, not a silent change. |
| REQ-CONF-01 | Confidence score with expected net R, range and tier per candidate. | Every candidate in `allocation.json` has all evidence fields and a tier from the lower end of its range. |
| REQ-CONF-02 | Small-sample shrinkage. | Test: 10 trades at +0.40 R yields a lower tier than 200 trades at +0.20 R. |
| REQ-CONF-03 | AI judgement can only downgrade, with a logged reason. | Test: an upgrade attempt is rejected; downgrades appear in the log. |
| REQ-CONF-04 | Calibration gate. | Confidence sizing stays off until ≥ ~30 trades per tier and tiers rank correctly; turns itself off if they stop ranking correctly. |
| REQ-ALLOC-01 | Risk-first allocation with tier multipliers. | Worked example in 6.4 reproduced exactly by a unit test. |
| REQ-ALLOC-02 | Caps per stock, sector, correlation, open risk, daily budget, cash buffer, minimum order, live limits. | Each cap has a test where it is the binding one and is named in the output. |
| REQ-ALLOC-03 | Unequal amounts by confidence; skipping is allowed; leftover cash stays in cash. | Test: three candidates of different tiers give three different amounts; a tier-none candidate gives zero. |
| REQ-AUTO-01 | Autonomy levels 0-2 enforced in code. | At level 1, no live ticket is produced; at every level, agents cannot raise limits or arm live. |
| REQ-AUTO-02 | No risk increase to chase a target. | Test: being behind target never raises base risk or multipliers. |
| REQ-FEED-01 | Weekly calibration and monthly progress reports. | Reports written to `trader-in/reports/`; setups below zero adjusted expectancy drop to tier none. |

## 7. Real-time dummy (paper) trading

### 7.1 What "real-time paper trading" should mean

Same signals, same rules, same risk check, same tickets as live; only the
final step differs: the order goes to a local simulator that fills it the way
the market most likely would have, using live prices that arrive after the
decision. Zerodha has no paper account, so the simulator is ours.

### 7.2 Proposed new skill: `/india-paper`

```
india-paper/
  SKILL.md
  paper.py            # simulator, ledger, reports
  fillmodel.json      # slippage, latency, fill rules (dated, versioned)
```

Commands:

```bash
python3 india-paper/paper.py submit   --from-orders        # take READY tickets from trader-in/orders.json
python3 india-paper/paper.py tick     --ltp trader-in/broker/ltp.json   # feed a price snapshot
python3 india-paper/paper.py tick     --bars trader-in/broker/bars-RELIANCE.json
python3 india-paper/paper.py run      --source yahoo --every 30s       # standalone loop
python3 india-paper/paper.py status                               # open orders, positions, P&L
python3 india-paper/paper.py report   --day 2026-12-04            # daily report
python3 india-paper/paper.py report   --week                       # per-setup stats
```

### 7.3 The fill model

| Order | Simulated fill |
| --- | --- |
| MARKET entry | next price snapshot **after** the decision time + latency (for example 2 s), plus slippage (start with 1-2 ticks, then calibrate from real fills later). |
| LIMIT entry | fills only if a later price trades **through** the limit (not just touches it); optional partial fill. Unfilled at the cancel time → cancelled. |
| SL-M stop | triggers when a later price is at or below the trigger; fills at the next price minus slippage. A gap below the stop fills at the gapped price, not at the stop. |
| LIMIT target | fills only when a later price trades through the target. |
| Both stop and target inside one bar | stop first (the pack's existing conservative rule). |
| Circuit freeze / halt | no fill; position marked "stuck"; alert. |
| Flat-by | market exit at the next snapshot after flat-by. |

Charges come from the same dated table the budget and time machine use.
Every event is appended to `trader-in/paper/ledger.jsonl`:

```json
{"ts":"2026-12-04T09:50:03+05:30","event":"fill","order_id":"P-20261204-1","symbol":"RELIANCE","side":"BUY","qty":30,"price":1228.10,"ref_price":1227.80,"slippage_ticks":3,"source":"kite_ltp","quote_age_s":1.4}
```

Append-only, one ID per order, safe to replay.

### 7.4 Where live prices come from: three options

| Option | How | Good for | Limits |
| --- | --- | --- | --- |
| A. Claude loop + Kite MCP | `/loop 1m`: Claude calls Kite `get_ltp` for open symbols, saves the answer, runs `paper.py tick --ltp`. | No extra cost, real exchange prices, uses the existing broker flow. | Minute-level, needs Claude running and logged in for the day. |
| B. Standalone Python + Yahoo | `paper.py run --source yahoo --every 30s` in a terminal or Windows Task Scheduler. | Runs without Claude; good for overnight swing checks and long tests. | Yahoo quotes can be delayed and are unofficial; label every result "indicative". |
| C. Broker streaming API | A broker's market-data websocket (for example Kite Connect's ticker) feeding `paper.py`. | Tick-level, most realistic, best for slippage studies. | Needs an API subscription and keys kept out of the repo; check current pricing and terms. |

Start with A for day trading and B for swing. Move to C only once the rest is
stable.

**Tape recorder:** whichever source is used, save every snapshot and candle to
`trader-in/tape/<date>/`. Each recorded day becomes a fixture for replay tests
and lengthens your own history beyond Yahoo's 60 days.

### 7.5 Pilot phases

1. **Offline replay.** Run recorded days through the full chain into the
   simulator. Assert the ledger. (Uses the "golden days" from 4.6.)
2. **Shadow mode, 2 weeks.** Live prices, signals and tickets, but no fills:
   measure data age, signal time and decision latency.
3. **Simulated fills, at least 8-12 weeks.** Fill model on, journal every
   trade, daily and weekly reports.
4. **Review and calibrate.** Compare simulated fills with what the market did
   after; adjust the fill model only forward, never rewrite past results.
5. **Promotion gate.** Section 10.

### 7.6 Daily paper report

`trader-in/paper/reports/<date>.md`, written after the close:

- data: source, uptime, maximum quote age, gaps;
- signals: generated, taken, skipped (and why), blocked by risk;
- trades: entry, exit, reason, slippage, gross, charges, net, R;
- day: net P&L, max intraday drawdown, open risk peak, rules hit;
- incidents: anything that did not behave as designed.

The weekly report adds per-setup statistics (section 14.1) and the equity
curve.

### 7.7 Ready-made paper trading portals (use alongside, not instead)

Third-party virtual trading portals are useful to **practise the manual
routine** (placing orders, watching stops, the feel of the open) while
`/india-paper` is being built. They cannot replace it: they do not run this
pack's rules, risk checks or allocation, and their records do not feed the
journal or the promotion gate.

**Important limitation, checked December 2026:** NSE's market data policy
restricts using real-time exchange data for simulated trading, and SEBI
issued an advisory in November 2024 warning about unauthorised virtual
trading and gaming platforms that use real-time prices. As a result many
portals now show **delayed** NSE prices, or block Indian symbols in paper
mode (TradingView's paper trading is reported to treat Indian symbols as
non-tradable). Check each portal's current terms and whether its prices are
live or delayed before trusting results from it.

| Portal | Type | Notes (verify on the portal's own site) |
| --- | --- | --- |
| NSE Paathshala | NSE's own learning simulator | Free, virtual capital; run by the exchange, so data use is within NSE's own rules. Sources differ on whether prices are real-time or simulated. |
| Neostox | Virtual trading for stocks, futures, options | Popular in India; advertises live-market simulation with virtual funds. |
| Sensibull (virtual trading) | Options-focused | Free with a broker login; options, not this pack's cash-equity setups. |
| Zerodha Streak (virtual deployment) | Rule-based strategy paper trading | Useful to paper-run a simple ORB rule with a Zerodha account; pricing and plan contents have changed over time. |
| Tradetron (paper trading execution) | Algo strategy paper trading | Paid per deployment per day according to its own page; strategy-builder, not Python. |
| TradingView paper trading | Charting with a paper account | Good charts; Indian symbols reportedly non-tradable in paper mode, and free NSE data is delayed. |

**Recommended use:** practise on NSE Paathshala or Neostox in the first
weeks while the simulator is built; from shadow mode (7.5, phase 2) onward,
rely on `/india-paper` fed by your own broker login's data (option A in 7.4),
whose numbers are the ones the board and the promotion gate use. Using your
own logged-in broker data for your own simulation is different from a
third-party platform redistributing it, but check the broker's terms for
market data use.

## 8. Swing trading

### 8.1 Why consider it

The pack's own example shows charges turning a thin intraday edge negative.
Holding for days to weeks targets larger moves, so costs are a smaller share
of each trade, and it needs less screen time. It also brings new risks:
overnight and weekend gaps, results surprises, and capital locked for longer.
Treat it as a separate product with its own rules, tests and review, not as a
later `flat_by`.

### 8.2 Proposed skill: `/india-swing`

Reuse what exists, add what is missing:

| Part | Reuse | Add |
| --- | --- | --- |
| Setups | Scanner's daily scans: 20-day closing-high breakout, bull flag, reclaimed 20-day average, oversold bounce. | Relative strength vs NIFTY, weekly trend filter, distance from 50-day and 200-day averages, volume contraction before breakout. |
| Events | `/india-analyst` results dates, `/india-news`, `/india-insiders` promoter buying and bulk deals as context. | Block entries a few sessions before results unless the plan says otherwise; ex-dividend and split dates. |
| Stops and targets | `/india-exit` tick and circuit logic. | Stops on daily ATR or swing low; trailing stop on daily close; time stop (exit if no progress in N sessions). |
| Sizing | `/india-budget`. | Size for a **gap** past the stop, not only the stop distance (for example assume a 1.5x stop distance loss). |
| Orders | CNC and the two-leg GTT shape in `/india-broker`. | GTT state tracking across days; reconciliation each morning. |
| Risk | `/india-risk`. | Maximum positions (for example 5), maximum per sector, total open risk cap, no averaging down. |
| Paper | `/india-paper` (option B, end-of-day and morning checks). | Overnight gap simulation at the next open. |
| Backtest | Time Machine logic. | Daily bars over years, corporate-action-adjusted, survivorship-free universe, walk-forward. |

### 8.3 Swing routine

- **Evening (after 18:00):** daily scan, results calendar, insider and bulk
  deals; pick candidates; write plans with entry, stop, target, thesis and
  invalidation.
- **Morning (09:00-09:30):** news check, gap check on open positions, update
  GTTs. Do not enter in the first 15 minutes.
- **Weekly:** review every open position against its thesis; trim or exit
  anything that has stopped working.

### 8.4 Swing-specific cautions

- A stop cannot guarantee an overnight exit price; a gap can skip it.
- Delivery charges and taxes differ from intraday (STT on both legs for
  delivery; short-term capital gains rules apply). Verify current rates.
- Use adjusted history; an unadjusted split looks like a crash.
- Do not reuse intraday statistics, fill assumptions or thresholds.

## 9. The review board

### 9.1 Why

The person who writes a strategy is the worst judge of it. A board reviews
both the **software** (is it correct and safe?) and the **results** (is the
edge real, net of costs, out of sample?), and its decision is recorded.

### 9.2 Two layers

> **Formed 2026-12-04.** Skills in `board/` (install with
> `board/install.ps1`), members, roles, human reviewers and how findings
> become requirements in [board-reviews/MEMBERS.md](board-reviews/MEMBERS.md).

1. **An AI review board as Claude skills** (`/india-board`), run on every
   significant change and every month of paper results. It follows the same
   pattern as the existing `/mmr-board` and `/yt-board` skills: each member
   reviews through their own lens, writes a scored report with evidence, and a
   chair merges them into one plan and an action tracker.
2. **Human reviewers** for the decisions that matter: before real money,
   before raising risk, and before a new strategy (for example swing) goes
   live. At least one should be independent of the strategy's author. Tax and
   regulatory questions go to a qualified CA or a SEBI-registered adviser.

### 9.3 The seats

| Seat | Code | Member | Lens | Key questions |
| --- | --- | --- | --- | --- |
| 01 | MKT | Market practitioner (NSE cash) | Mechanics and execution | Are session times, CAS, circuits, ticks, order types and square-off right today? Is the fill model realistic for these stocks? |
| 02 | QNT | Quantitative analyst | Evidence | Enough trades? Out of sample? Look-ahead or survivorship bias? How many variants were tried? Confidence interval on expectancy? |
| 03 | RSK | Risk manager | Losses | Worst day, worst week, gap and circuit scenarios, correlation, open risk, kill switch. Are limits respected in the ledger? |
| 04 | EXE | Execution and cost analyst | Costs | Are charges current? Simulated vs real slippage? Cost share of planned risk per trade? |
| 05 | ENG | Software and reliability engineer | Correctness | Tests, idempotency, restart, data freshness, paper/live separation, code duplication. |
| 06 | SEC | Security officer | Safety | Broker tokens and keys out of the repo, order tools on "Needs approval", no order without a yes, logs free of secrets. |
| 07 | SWG | Swing trader | Holding overnight | Swing rules, event calendar, gap sizing, GTT handling, weekly review. |
| 08 | PSY | Trading coach (behaviour) | Discipline | Rules followed? Overrides? Revenge trades? Trading after the daily limit? Journal kept? |
| 09 | CMP | Compliance and tax (human, qualified) | Rules and records | Current SEBI and exchange rules, broker terms for automation and APIs, tax treatment, record keeping. |
| 10 | CHR | Chair | Decision | Merges the reports: scorecard, conflicts, Now/Next/Later, decision. |

### 9.4 What the board reviews (the evidence pack)

`docs/board-reviews/<date>/_context.md`, prepared first so members share facts:

- git SHA, diff since the last review, test results;
- config in use (paper and live);
- strategy specification for each setup;
- paper ledger and weekly reports since the last review;
- walk-forward and holdout results;
- fill model and charges table versions;
- incident register and override log;
- open actions from the previous review.

### 9.5 What the board produces

```
docs/board-reviews/<date>/
  _context.md
  01-mkt.md ... 09-cmp.md     # each: score 0-10, findings with evidence, requirements with acceptance tests
  BOARD-REPORT.md             # scorecard, consensus, conflicts, decision
  ACTION-TRACKER.md           # running list across reviews, owner and due date
```

Decision per setup and per change: **approve**, **revise** or **reject**,
with reasons. A setup needs every member at 7/10 or more and no open blocker
to be promoted.

### 9.6 Cadence

| When | Who | Scope |
| --- | --- | --- |
| Every merged change to risk, broker or fill code | ENG, SEC, RSK | Code and tests |
| Weekly during the paper pilot | QNT, EXE, PSY | Results and discipline (short review) |
| Monthly | Full AI board | Everything |
| Before real money, before raising risk, before swing goes live | Full AI board + human reviewers | Promotion gate |
| After any incident or a loss beyond plan | RSK, ENG, MKT | Root cause and fix |

## 10. From paper to real money

### 10.1 Promotion gate (set the numbers before the pilot starts)

Write these into `docs/promotion-gate.md` **before** collecting results, and
do not change them after seeing the data. Example values to adjust:

- at least 100 paper trades for the setup, over at least 8 weeks, covering
  both rising and falling NIFTY weeks;
- net expectancy above zero after conservative charges and slippage, and the
  lower end of its 90 % confidence interval not far below zero;
- profit factor above 1.2 net;
- maximum drawdown within what you would accept with real money;
- zero unresolved incidents; zero rule overrides in the last 4 weeks;
- the board approves (section 9).

### 10.2 Staged live rollout

| Stage | Size | Length | Move on when |
| --- | --- | --- | --- |
| L0 | Paper only | until the gate passes | Gate passes |
| L1 | Minimum size: 1 share or the smallest sensible position, real orders | 4 weeks | Live slippage and behaviour match paper within an agreed band |
| L2 | 25 % of planned risk per trade | 4-8 weeks | Still positive net, no incident |
| L3 | Full planned risk (still the config's max loss limits) | ongoing | Monthly board review |

Run paper in parallel at every stage and compare it with the live results
every week. A big gap between them is a finding, not noise.

### 10.3 Stop rules (automatic step back)

- Drawdown beyond the agreed limit → back one stage.
- Live results worse than paper beyond the agreed band for 2 weeks → back to
  paper and review.
- Any order sent without the full risk and approval path → stop live trading
  until the board reviews it.

### 10.4 The paper/live toggle

**Goal:** one switch that sends approved orders to the real broker once paper
trading has proved itself, without stopping, changing or polluting the dummy
trading. Paper keeps running on every signal whatever the switch says.

#### Problem with today's flag

Today `"paper": true/false` in the config is the only switch, and it is
all-or-nothing: in [ticket.py](../india-broker/ticket.py) it decides whether
`approve` records a simulated fill or prepares a Kite call. Paper and live
also write to the **same** files (`trader-in/portfolio.json`,
`trader-in/state/broker.json`). Flipping the flag would stop the dummy
trading and mix dummy and real fills in one ledger. The toggle below
replaces it.

#### Principle: paper is always on, live is an extra lane

```
signal → exit → timemachine → budget → risk ──┬──► PAPER lane (always): /india-paper simulator
                                               │     trader-in/paper/...
                                               └──► LIVE lane (only when armed): /india-broker → Kite
                                                     trader-in/live/...
```

Every approved signal is always traded on paper. When the live lane is
armed, the same signal is **also** offered as a real order. The paper
ledger is therefore an unbroken record before and after going live, and
paper-vs-live comparison (10.2) comes for free.

#### Modes

| Mode | Paper lane | Live lane | Use |
| --- | --- | --- | --- |
| `paper` (default) | on | off | Today, and the fallback for every failure. |
| `shadow` | on | builds the real ticket and checks it against live broker data (LTP, circuit limits, margin) but **never sends it** | Rehearsal: proves the live path works end to end. At least 2 weeks before `live`. |
| `live` | on | sends the order to Kite after `/india-risk` PASS, the user's typed yes and Claude's "Allow once / Deny" card | Real trading, stage L1-L3 of 10.2. |
| `live-auto` (not planned now) | on | sends without a per-order yes | Out of scope. Needs a separate design, board and human approval, and a check of current SEBI rules for retail algorithmic trading through broker APIs. |

#### Where the switch lives

A separate file, not the strategy config, so changing strategy settings can
never turn on real money by accident:

```json
// trader-in/mode.json
{
  "mode": "paper",
  "armed_by": null,
  "armed_at": null,
  "expires": null,
  "live_limits": {
    "max_loss_per_trade_inr": 100,
    "max_daily_loss_inr": 300,
    "max_trades_per_day": 1,
    "max_order_inr": 10000,
    "allowed_setups": ["orb"],
    "allowed_symbols": ["RELIANCE", "HDFCBANK", "TCS"]
  },
  "gate_file": "docs/promotion-gate-approved.md"
}
```

- **Live has its own, smaller limits** (`live_limits`). `/india-risk` checks
  a live order against **both** the main config and `live_limits` and uses
  the stricter value. Paper keeps the full limits so its statistics stay
  comparable.
- **Separate files per lane** so nothing mixes:

  ```
  trader-in/paper/portfolio.json   trader-in/paper/ledger.jsonl   trader-in/paper/state/
  trader-in/live/portfolio.json    trader-in/live/ledger.jsonl    trader-in/live/state/
  ```

  The daily loss limit, trade count and P&L are counted per lane. A paper
  loss never blocks a live trade, and a live loss never stops paper.

#### Turning it on (arming)

A dedicated command, never a manual file edit:

```bash
python3 india-broker/mode.py status
python3 india-broker/mode.py arm live      # or: arm shadow
python3 india-broker/mode.py disarm        # back to paper, at once
```

`arm live` refuses unless **all** of these are true, and prints which one
failed:

1. The promotion gate (10.1) is met for the setups in `allowed_setups`, and
   `gate_file` exists with the board's approval and date (section 9).
2. At least 2 weeks of `shadow` mode with no failed live-path checks.
3. Unit tests pass and `git status` is clean (the code being armed is the
   code that was reviewed).
4. The broker login is valid today and read-only reconciliation shows no
   unknown positions or open orders.
5. No `trader-in/STOP` kill switch file exists.
6. The user types a confirmation phrase, for example
   `ARM LIVE 2026-12-04 RELIANCE,HDFCBANK,TCS`.

Arming **expires at the end of the trading day**. Every morning the system
starts in `paper` and must be armed again, which forces a daily conscious
decision and a fresh broker login.

#### Turning it off (automatic disarm)

The live lane drops back to `paper` by itself, and paper carries on, when:

- the live daily loss limit or trade count is reached;
- the `STOP` file appears (the kill switch);
- data preflight (4.1) fails or the feed goes stale;
- live and local positions disagree on reconciliation;
- any order result is unknown (sent but no confirmation);
- a stop rule in 10.3 fires;
- the clock passes `expires`.

Disarming **never cancels the stops and targets of an open live position**.
Exits always stay allowed; only new live entries stop.

#### Safety rules for the toggle (all enforced in code and tests)

- Default is `paper`; a missing, unreadable or invalid `mode.json` means
  `paper`.
- Only `mode.py` writes `mode.json`; every change is appended to
  `trader-in/live/mode-log.jsonl` (who, when, from, to, reason).
- In `paper` and `shadow`, no code path produces an executable broker call
  (test from 4.3).
- The live lane keeps every existing check: `/india-risk` PASS for that
  exact order, the user's yes, Claude's "Allow once / Deny" card, Kite order
  tools on "Needs approval".
- Tickets show the lane in large text: `PAPER` or `LIVE ACCOUNT, REAL
  MONEY`, as `ticket.py show` already does for the current flag.
- Turning on `live` never changes, resets or pauses anything in
  `trader-in/paper/`.

#### Build steps

1. Split the state files into `trader-in/paper/` and `trader-in/live/`, and
   migrate today's `portfolio.json` and `state/broker.json` into the paper
   lane.
2. Add `mode.json`, `mode.py` (`status`, `arm`, `disarm`) and the mode log;
   keep reading the old `"paper"` key for one release, then remove it.
3. Run every approved order through the paper lane always, and the live lane
   only when armed.
4. Add `live_limits` to `/india-risk` (stricter value wins).
5. Implement `shadow`.
6. Add the automatic disarm triggers and their tests.
7. Board review (ENG, SEC, RSK) of the toggle itself before first use.

## 11. Delivery plan and acceptance checks

| Priority | Deliverable | Acceptance check |
| --- | --- | --- |
| P0 | Trade journal (manual, then generated) | Every trigger, taken or skipped, has a row with net R and reason. |
| P0 | Data freshness preflight | Stale, malformed, wrong-session and wrong-instrument inputs block entry with an explicit reason; exits are never blocked. |
| P0 | Paper/live boundary in code | Tests prove paper mode cannot produce an executable order call; config mix-ups fail closed. |
| P1 | `/india-paper` simulator and ledger | Fixture tests cover market and limit fills, no fill, partial fill, slippage, charges, stop gap, circuit freeze, flat-by, replay idempotency. |
| P1 | Live price feed for paper (option A, then B) and tape recorder | A full trading day runs unattended in paper; every snapshot saved; report written after the close. |
| P1 | Shared `india_core` module | Tick, IST, holiday, CAS and charge logic exist once and are tested once. |
| P1 | Portfolio risk controls and kill switch | Weekly limit, cool-down, sector cap and `STOP` file all block new entries in tests. |
| P1 | Paper/live toggle (10.4): separate lanes, `mode.json`, `mode.py arm/disarm`, `shadow` mode | Paper keeps trading unchanged while live is armed; arming refuses without the gate, shadow history, clean tests and confirmation phrase; every auto-disarm trigger falls back to paper in tests; exits never blocked. |
| P1 | Restart reconciliation | Local vs broker mismatch blocks new entries until resolved. |
| P1 | Walk-forward evaluation report | Reproducible, out of sample, net of dated costs, with baselines, drawdown and trade counts. |
| P2 | Regime and stock filters (section 5.2-5.3) recorded on every trade | Filters measured on paper trades before they are used as gates. |
| P2 | `/india-profile`: user goals, realism check, generated limits (6.2) | REQ-GOAL-01 to 03. |
| P2 | Confidence score and calibration (6.3), recorded on every paper trade from the start | REQ-CONF-01 to 04; sizing stays equal-risk until the calibration gate passes. |
| P2 | `/india-allocate`: confidence-based split with caps, autonomy levels (6.4-6.5) | REQ-ALLOC-01 to 03, REQ-AUTO-01 to 02, REQ-FEED-01; runs on paper first. |
| P2 | `/india-board` skills and first review | Ten seat reports, BOARD-REPORT and ACTION-TRACKER written; decisions recorded. |
| P2 | `/india-swing` specification, then build | Separate rules, data, costs, gap sizing, tests and board approval before any code goes live. |
| P1 | Local read-only dashboard U1 (12.2, option L1), built with `/india-paper` | REQ-UI-01 to 05, 07. |
| P2 | Risk-reducing dashboard controls U2 and private report artifacts (12.4) | REQ-UI-06. |
| P2 | Hybrid cloud snapshot C1 (12.5) | REQ-CLOUD-01. |
| P2 | `/india-autopilot` level A1: full paper day automated (section 13) | REQ-PILOT-01 to 03, 05, 07, 08. |
| P3 | `/india-autopilot` level A2: live with per-order confirmation | REQ-PILOT-04, 06; after the promotion gate and board review. |
| P3 | Cloud scheduled analysis C2 / cloud paper engine C3 | Runs a full day without the laptop; data failures shown on the Data health page. |
| P3 | Broker streaming feed (option C) | Tick-level paper fills; slippage model calibrated from data. |

Suggested sequence (one person, part time):

1. Weeks 1-2: journal, preflight, paper/live boundary.
2. Weeks 3-5: `/india-paper` with option A feed and tape recorder; start
   shadow mode.
3. Weeks 6-8: shared core, portfolio risk, reconciliation; simulated fills on.
4. Weeks 9-12: walk-forward report, first full board review, swing
   specification.
5. After 12+ weeks of paper data: promotion gate decision.

## 12. User interface and dashboard: local and cloud

### 12.1 Is a UI feasible?

Yes, and it fits the pack well, because every skill already writes plain
JSON and CSV files under `trader-in/` (watchlist, plan, orders, risk
verdicts, portfolio, alerts, and later the paper ledger, allocation and
reports). A dashboard only has to **read those files**; it needs no change
to the trading logic. The chat with Claude stays the place where decisions
and approvals happen; the dashboard is where you **see** everything at once.

| Question | Answer |
| --- | --- |
| Can it run only on my machine, next to VS Code and Claude Code? | Yes. This is the recommended starting point (12.2). |
| Can it run in the cloud? | Yes for viewing, reports and paper trading, with conditions; live order placement from the cloud is the hardest part and is not recommended at first (12.4). |
| Does it break the "no pip install" promise? | Not if the first version uses Python's built-in web server and one HTML page (12.2, option L1). |

### 12.2 Local dashboard (recommended first)

| Option | How | For | Against |
| --- | --- | --- | --- |
| **L1. Standard-library server + one HTML page** (recommended) | `python3 india-dashboard/serve.py` starts Python's built-in `http.server` on `127.0.0.1:8765`, serves a single `index.html` with a small vendored chart library, and a `/api/*.json` route that reads `trader-in/`. The page refreshes every 5-10 s. | No install; same style as the rest of the pack; opens in any browser or in VS Code's **Simple Browser** panel next to Claude Code. | Hand-written HTML and JavaScript; fewer ready-made widgets. |
| L2. Streamlit or Dash (Python) | `pip install streamlit`, one Python file per page. | Fastest to build rich charts and tables. | Adds dependencies; keep it optional (`india-dashboard/requirements.txt`), never required by the skills. |
| L3. VS Code extension webview | A small extension shows the dashboard inside VS Code. | Fully inside the editor. | More work to build and maintain; L1 in the Simple Browser gives almost the same result. |
| L4. Claude artifact snapshot | Claude builds a page from the day's files and publishes it as a private artifact on claude.ai. | Nice for the daily or weekly report; shareable with the board. | A snapshot, not live; the data leaves your machine, so publish summaries only, never tokens or account numbers. |

**Recommendation:** L1 for the live view while trading; L4 for the daily and
weekly reports and board packs.

**Local safety rules:**

- Bind to `127.0.0.1` only, never `0.0.0.0`, so nothing else on the network
  can reach it.
- Read-only in the first version: the server opens files for reading only.
- Never show or store broker tokens, API keys or passwords.

### 12.3 Pages

| Page | Shows | Fed by |
| --- | --- | --- |
| **Today** | Big mode banner (`PAPER` / `SHADOW` / `LIVE, REAL MONEY`), market session and next event (09:15, flat-by, square-off), watchlist with entry status (waiting, distance to trigger, triggered), open positions with live price, stop, target, unrealised P&L in ₹ and R, alerts that rang. | watchlist, entry, portfolio, alerts, mode |
| **Candidates and allocation** | Each candidate's tier, expected net R and range, evidence, multiplier, the caps that bit, final amount; a bar chart of how the money was split and why. | allocation.json (6.4) |
| **Risk** | Limits used today, this week, this month (gauges); open risk; kill switch and lane status; recent BLOCK verdicts with reasons. | risk state, profile, mode |
| **Performance** | Equity curve and drawdown (paper and live as two lines), per-setup table (14.1 metrics), R distribution, monthly profit vs target with expected range. | paper and live ledgers, reports |
| **Confidence calibration** | Predicted vs realised net R per tier; whether confidence sizing is on or off and why. | calibration report (6.3) |
| **Paper vs live** | Same signals side by side: fills, slippage, P&L difference. | both ledgers (10.2) |
| **Journal** | Every trigger, taken or skipped, with filters and notes; filter by setup, stock, day. | journal.csv |
| **Data health** | Feed source, last quote age per symbol, gaps, preflight results. | preflight log (4.1) |
| **Swing portfolio** | Positions held overnight, GTT status, days held, distance to stop, upcoming results dates. | swing lane (section 8) |
| **Board** | Latest scores per seat, open actions and owners. | docs/board-reviews/ |

### 12.4 What the UI may and may not do

| Version | Controls |
| --- | --- |
| U1 | **View only.** |
| U2 | Buttons that can only **reduce** risk: create the kill switch (`STOP`), disarm live back to paper, mark an alert as seen. Each writes to the same log as the command line. |
| U3 (optional, later) | Edit `profile.json` through a form; the change still needs confirmation in Claude or the command line before it takes effect. |
| Never in the dashboard | Arming live, approving a live order, raising a limit. These stay in Claude with the typed yes and the "Allow once / Deny" card (10.4), so a stray click can never spend money. |

### 12.5 Cloud options

| Option | What runs in the cloud | Feasibility and conditions |
| --- | --- | --- |
| **C1. Hybrid: trade locally, view anywhere** (recommended cloud step) | Only a read-only summary: after each update (or each hour, and after the close) the local machine pushes a sanitised snapshot (P&L, positions without account details, reports) to a private page: a private Claude artifact, or a small static site behind login. | Easy and low risk. Lets you check from your phone. Trading, broker login and secrets stay on your machine. |
| C2. Scheduled cloud agents for analysis | Claude Code cloud scheduled tasks (`/schedule`) or a cron job run the evening scan, news, results calendar, insider deals and the weekly report, and publish them. | Feasible for **analysis and reports**. Caveats: NSE's website often blocks cloud IP addresses and Yahoo may rate-limit them, so data fetches may fail; no broker login there. |
| C3. Cloud VM running the paper engine and dashboard | A small Linux VM, preferably in an Indian region, runs `/india-paper` with a Yahoo or broker data feed, the tape recorder and the dashboard. Access only through a private network (for example Tailscale) or a login proxy; never an open port. | Feasible. Runs all day without your laptop, fixing gap G2 for paper. Costs a small monthly fee; you maintain a server; data source terms must allow it. |
| C4. Cloud VM placing live orders | As C3, plus the broker's API placing real orders. | Hardest; **not before** the promotion gate (10.1), the toggle (10.4) and a board and compliance review. Points to check then: the broker needs a fresh login each trading day (it cannot be fully automated within the broker's terms); current SEBI and exchange rules for retail algorithmic trading through APIs (for example registered static IP addresses and order-rate limits); keeping API secrets in a secrets manager; and how you still give the per-order yes from your phone. |

**What makes the cloud harder than local:**

- **Broker login:** Kite MCP and Kite Connect need you to sign in on
  Zerodha's own page every trading day. Locally that is one click in your
  browser; in the cloud you still have to do it yourself each day.
- **Data access:** free sources (NSE website, Yahoo) are unofficial and often
  block or throttle data-centre IP addresses. A paid or broker data feed is
  more dependable in the cloud.
- **Security:** a cloud dashboard is reachable from the internet unless you
  lock it down. Use a private network or a login proxy, HTTPS, and keep it
  read-only.
- **Cost and upkeep:** a VM, monitoring, updates and backups.

### 12.6 Recommended path

1. **U1 local (L1):** read-only dashboard on `127.0.0.1`, in VS Code's
   Simple Browser. Build it together with `/india-paper` (section 7) so the
   paper pilot is visible from day one.
2. **Reports as private artifacts (L4):** daily and weekly paper reports and
   the board pack.
3. **U2:** add the risk-reducing buttons (kill switch, disarm).
4. **C1 hybrid:** private read-only snapshot for the phone.
5. **C2 / C3:** cloud scheduled analysis and a cloud paper engine, once the
   local version has run cleanly for several weeks.
6. **C4:** live orders from the cloud only after section 10's gate, a
   security review (SEC seat) and a compliance check (CMP seat).

### 12.7 Requirements

| ID | Requirement | Acceptance check |
| --- | --- | --- |
| REQ-UI-01 | Local dashboard runs with the standard library only. | `python3 india-dashboard/serve.py` starts on a clean Python 3.8+ with nothing installed. |
| REQ-UI-02 | Listens on `127.0.0.1` only. | Test: the server refuses to bind to other addresses without an explicit, documented flag. |
| REQ-UI-03 | Read-only in U1. | Test: no API route writes a file; the server never calls a broker. |
| REQ-UI-04 | Mode banner always visible and correct. | Test: each `mode.json` state renders the matching banner; an unreadable file shows `PAPER`. |
| REQ-UI-05 | No secrets on any page or snapshot. | Test: snapshot and API output are scanned for token, key and account-number patterns; any match fails. |
| REQ-UI-06 | Controls only reduce risk (U2). | Test: there is no route that arms live, approves an order or raises a limit. |
| REQ-UI-07 | Shows stale data as stale. | Any figure older than its freshness limit (4.1) is greyed out with its age. |
| REQ-CLOUD-01 | Hybrid snapshot is sanitised and private. | Snapshot passes REQ-UI-05; the page is not publicly reachable. |
| REQ-CLOUD-02 | No cloud live trading before the gate. | C4 is only enabled after section 10's gate and SEC and CMP board approvals are on record. |
| REQ-STORE-01 | Live working state stays on local disk; Drive gets copies only (12.8). | Test: with `TRADER_ARCHIVE` on a synced folder, no live state file is ever written there. |
| REQ-STORE-02 | Archive copies are complete and safe to read. | Copies are written to a temporary name and renamed; each day folder has a manifest with file sizes and checksums. |

### 12.8 Using Google Drive for data and processing

Google Drive for desktop on Windows shows up as a drive letter (often `G:`),
so the tools can write to it like any folder. It is useful, but **not as the
place where live trading state is written**.

| Use | Fit | Why |
| --- | --- | --- |
| Live working files during market hours (`mode.json`, risk state, open paper ledger, alerts state) | **No** | Sync can lag, lock files, or create "conflicted copy" files when two machines touch them. Offline Drive or a half-synced file could make the risk check read old limits. Keep these on local disk. |
| Archive after the close: journal, paper and live ledgers, daily reports, tape recordings (7.4), board packs | **Yes** | Off-machine backup, history kept across machines, easy to open from a phone. |
| Heavy processing: walk-forward tests, calibration, Monte Carlo over months of tape | **Yes**, with Google Colab | A Colab notebook can mount Drive and run long backtests on the archived tape without loading your laptop. Results come back to Drive as reports. |
| Journal and reports for viewing | **Yes**, as Google Sheets or published pages | Easy filtering and charts on the phone; a simple form of the hybrid view (C1, 12.5). |
| Broker tokens, API keys, account numbers | **Never** | Drive is a cloud service; secrets stay on the local machine. |

**Proposed setup:**

```
C:\...\project\trader-in\          # live working state, local disk (fast, safe writes)
G:\My Drive\india-trader\archive\  # copy after the close: journal, ledgers, reports, tape (zipped per day)
G:\My Drive\india-trader\colab\    # notebooks for walk-forward and calibration runs
```

- Add an `archive` step (for example `python3 india-paper/paper.py archive`)
  that runs after the close: zips the day's tape, copies ledgers, journal and
  reports to the folder named by the `TRADER_ARCHIVE` environment variable,
  and writes a manifest with checksums.
- Today every tool uses relative `trader-in/...` defaults; a `TRADER_IN`
  environment variable for the working folder and `TRADER_ARCHIVE` for the
  archive would make both paths configurable without changing every command.
- Space: 5-minute bars are small; tick-level tape from a streaming feed (7.4
  option C) grows quickly, so compress it and keep the free Drive quota in
  mind.

## 13. Automation: the autopilot with little human in the loop

### 13.1 Goal

Today every step is started by hand: you ask Claude to scan, then to watch,
then to plan, size, check and ticket. The goal is a new skill,
`/india-autopilot`, that runs the whole trading day by itself and asks the
human only at a few fixed touchpoints. It builds on pieces already in this
roadmap: the paper engine (section 7), the toggle (10.4), the confidence
allocator and autonomy levels (section 6), the dashboard (section 12) and the
kill switch (4.4).

The principle: **automate the routine, keep the human at the points where
money or rules change, and make every failure stop new entries rather than
guess.**

### 13.2 What the human still does (the touchpoints)

| Touchpoint | Why it stays human | Effort |
| --- | --- | --- |
| Morning broker login | The broker requires the account holder to sign in on its own page every trading day; it must not be automated around. | One click, about 08:45 |
| Arming live (10.4) | Real money; a daily conscious decision. | Once a day, only when trading live |
| A yes per live order (autonomy level 2, 6.5) | Required by this pack's rules until a separate review approves otherwise. Made fast: a notification with the ticket, reply yes or no; no reply in time means **no**. | Seconds per trade, at most a few a day |
| Changing the profile, limits or a setup | Changes the rules themselves. | Rare |
| Answering an incident alert | Something unexpected happened (13.6); the autopilot has already stopped new entries. | Only when it happens |
| Weekly review and board decisions (section 9) | Judgement over results. | 30-60 minutes a week |

Everything else runs alone. **In paper mode there is no human step at all
after the morning login**, which makes paper the right place to prove the
autopilot first.

### 13.3 The day, automated

The autopilot is a state machine driven by the IST clock and the NSE
calendar. Each step is the existing skill's command, run in order, with its
output checked before the next starts:

| Time (IST) | Autopilot step | Human |
| --- | --- | --- |
| Previous evening | Daily scan, news, results calendar, insider and bulk deals → candidate watchlist; swing plans and GTT review (section 8) | - |
| 08:30 | Holiday check (stop for the day if closed); preflight (4.1); reconcile with the broker (4.5); notification: "Please log in to the broker" | Log in |
| 08:45 | News on the watchlist; drop names with events today | - |
| 09:15-09:30 | Wait for the opening range; tape recorder on (7.4) | - |
| 09:35 | ORB scan → shortlist (top 2-3 by confidence, 6.3) | - |
| 09:35 until limit or about 11:00 | Entry watch, once per closed candle (3.6) | - |
| On each trigger | exit plan → time machine → confidence score → allocation (6.4) → budget → risk → paper order always; live ticket when armed | Yes per live order (level 2) |
| While in a position | Alerts every 1-2 minutes; paper fills by the fill model; broker-side stop and target for live | - |
| Flat-by (15:00 / 15:10) | Flatten anything still open | - |
| After the close | Journal rows, daily report, archive to Drive (12.8), dashboard update, snapshot for the phone (12.5) | Read the report (optional) |
| Weekly (Saturday) | Calibration (6.3), per-setup statistics, board context pack (9.4) | Weekly review |

### 13.4 How it runs

The Python tools can run by themselves, but the broker's data and orders
reach this pack through Claude's MCP connection, and reading news well needs
Claude's judgement. So the autopilot has two parts:

| Part | Does | Runs as |
| --- | --- | --- |
| **Orchestrator** (`india-autopilot/autopilot.py`, standard library) | Clock and calendar, state machine, calls the Python tools, paper engine, retries, heartbeat, notifications, writes `trader-in/autopilot/state.json` after every step so a restart resumes where it stopped. | A long-running process started by Windows Task Scheduler at 08:15 on trading days (or a service on the cloud paper VM, C3 in 12.5). |
| **Claude worker** | The steps that need the broker MCP (LTP, candles, instruments, live orders) or judgement (news, filings). | `/loop` in an open Claude Code session for the market hours, or headless runs (`claude -p "<step>"`) started by the orchestrator with tightly limited permissions (allowed tools listed explicitly; order tools still on "Needs approval"). |

Hand-off between the two is through files: the orchestrator writes a request
(`trader-in/autopilot/requests/<id>.json`, for example "fetch 5-minute candles
for RELIANCE"), the Claude worker writes the answer next to it, and the
orchestrator checks its age and shape before using it. A request with no
answer in time is a failure (13.6), never a guess.

**Reducing dependence on Claude for data:** where the broker offers a
documented API with a daily login token (for example Kite Connect), the
orchestrator can read prices and candles directly after the morning login,
leaving Claude for judgement and live order approval only. This is more
reliable for an all-day loop, costs an API subscription, and the token is
kept on the local machine only.

**Notifications:** a desktop or phone notification (for example Claude
Code's push notifications, email, or a Telegram bot whose token stays local)
for: log in now, trigger and ticket, live order waiting for yes, stop or
target hit, daily limit reached, incident, daily report ready. Replies that
approve a live order must be authenticated (only your account, a one-time
code in the ticket) and expire after a short time.

### 13.5 Automation levels

These follow the autonomy levels in 6.5 and the modes in 10.4:

| Level | What runs automatically | Human in the loop |
| --- | --- | --- |
| A0 Assist | Schedules reminders; you run each skill | Every step |
| A1 Paper autopilot (first target) | Whole day in paper, all steps | Morning login; weekly review |
| A2 Live with confirmation | Whole day; live tickets prepared automatically when armed | Login, arming, a yes per live order |
| A3 Live without per-order yes | Out of scope now; would need the board, a compliance check of current SEBI rules for retail algorithmic trading through broker APIs, and a separate design | Login, arming |

Move from A1 to A2 only after the autopilot has run at least 4 weeks of
paper days with no unhandled incident, and after the promotion gate (10.1).

### 13.6 Failure handling (fail safe, not fail silent)

| Situation | Autopilot response |
| --- | --- |
| Broker not logged in by 09:25 | Paper continues on the fallback data source (labelled indicative); live stays disarmed; notify. |
| Data stale or preflight fails | No new entries; exits continue; notify. Resume automatically when fresh. |
| Claude worker does not answer a request in time | Treat as stale data. Restart the worker once; if still silent, no new entries for the day. |
| Orchestrator crash or machine restart | Task Scheduler restarts it; it reconciles with the broker and its own state file before anything else; no entry until reconciliation is clean. |
| Laptop goes to sleep | Prevented by a power setting during market hours; the heartbeat file shows the gap; a missed heartbeat on the cloud paper VM sends an alert. |
| Unknown order result, position mismatch | Disarm live, no new entries, notify; human resolves. |
| Daily, weekly or drawdown limit reached | Stop new entries for the period; notify. |
| Any unexpected exception | Same as above: stop new entries, keep exits, log, notify. Never retry an order blindly. |
| `STOP` file present | Nothing new starts; exits continue. |

Every step is idempotent: running it twice (for example after a restart)
never sends a second order or records a second fill.

### 13.7 Guardrails

- The autopilot uses the same skills, the same risk check and the same
  limits as a manual day; it has no shortcut around `/india-risk`.
- It may only reduce risk on its own (skip, size down, stop for the day,
  disarm). It may never raise limits, re-enable a setup, arm live or change
  the profile.
- Permissions for headless Claude runs list only the tools each step needs.
  Order tools stay on "Needs approval".
- Everything it does is logged to `trader-in/autopilot/log.jsonl` and shown
  on the dashboard's Today page with the current step and the last
  heartbeat.
- A one-line "kill" exists in three places: the `STOP` file, a dashboard
  button (U2, 12.4) and a notification reply.

### 13.8 Build steps

1. Orchestrator skeleton with the clock, NSE calendar, state file, heartbeat
   and the "replay a recorded day" mode (runs a whole day from tape in
   minutes, for tests).
2. Wire the existing Python tools into the steps; paper engine as the only
   order sink.
3. Claude worker hand-off through request files; `/loop` first, then
   headless runs.
4. Notifications.
5. Failure handling and tests for every row in 13.6.
6. Two weeks of A1 on recorded days, then 4+ weeks of A1 on live market days.
7. A2 only after the promotion gate and a board review (ENG, SEC, RSK).

### 13.9 Requirements

| ID | Requirement | Acceptance check |
| --- | --- | --- |
| REQ-PILOT-01 | The autopilot runs a full trading day in paper with no human step after login. | Replay of recorded days and 4 live paper days complete with the full journal, report and archive. |
| REQ-PILOT-02 | Resumes after a restart without duplicating anything. | Test: kill the process at each step; on restart no duplicate order, fill or alert. |
| REQ-PILOT-03 | Every failure in 13.6 stops new entries and keeps exits. | One test per row. |
| REQ-PILOT-04 | No path around `/india-risk`, the toggle or the per-order yes at level A2. | Test: an order without a risk PASS or a yes is never sent. |
| REQ-PILOT-05 | Claude worker answers are checked for age and shape before use. | Test: stale or malformed answers are rejected and treated as missing data. |
| REQ-PILOT-06 | Notifications for each touchpoint and incident; live approvals authenticated and time-limited. | Test: an expired or unauthenticated reply never approves an order. |
| REQ-PILOT-07 | Autopilot can only reduce risk on its own. | Test: no code path in the orchestrator writes higher limits, arms live or edits the profile. |
| REQ-PILOT-08 | Full audit trail. | Every step, input file, decision and notification is in `log.jsonl` with timestamps. |

## 14. Appendix: metrics, files and commands

### 14.1 Metrics to report per setup

| Metric | Meaning |
| --- | --- |
| Trades | Count; under ~30 means "not enough to tell". |
| Win rate | Share of trades with net P&L above zero. |
| Average win / average loss (R) | Size of winners and losers in units of planned risk. |
| Net expectancy (R and ₹) | Average net result per trade after charges and slippage. |
| Profit factor | Gross net wins ÷ gross net losses. |
| Max drawdown | Largest fall from a peak in the equity curve. |
| Worst losing streak | Longest run of consecutive losses. |
| Cost share | Charges + slippage as % of planned risk. |
| Slippage | Average ticks between reference price and fill, entries and exits separately. |
| Rule adherence | Overrides, trades outside the window, trades after a limit. |

### 14.2 New files proposed

```
docs/promotion-gate.md            # thresholds, written before the pilot
docs/board-reviews/<date>/        # board output
india_core/                       # shared tick, time, holiday, CAS, charges
india-paper/                      # simulator, fill model, reports
india-swing/                      # after its specification is approved
trader-in/journal.csv             # trade journal
trader-in/paper/ledger.jsonl      # append-only paper events
trader-in/paper/reports/          # daily and weekly reports
trader-in/tape/<date>/            # recorded prices and candles
trader-in/STOP                    # kill switch: present = no new entries
trader-in/mode.json               # paper / shadow / live switch, written only by mode.py
trader-in/live/                   # live lane: portfolio, ledger, state, mode-log.jsonl
india-broker/mode.py              # status, arm, disarm
docs/promotion-gate-approved.md   # board approval required to arm live
india-profile/                    # user goals interview, realism check
india-allocate/                   # confidence score, calibration, allocation
trader-in/profile.json            # the user's goals, limits, autonomy level
trader-in/allocation.json         # per-candidate evidence, tier, split, caps that bit
trader-in/reports/                # weekly calibration, monthly progress vs target
india-dashboard/serve.py          # stdlib web server on 127.0.0.1, read-only API over trader-in/
india-dashboard/index.html        # the dashboard page (vendored chart library, no CDN needed)
india-autopilot/autopilot.py      # orchestrator: clock, calendar, state machine, heartbeat
trader-in/autopilot/state.json    # current step, resumable after a restart
trader-in/autopilot/requests/     # hand-off files between the orchestrator and the Claude worker
trader-in/autopilot/log.jsonl     # audit trail of every step and notification
TRADER_ARCHIVE (env var)          # Drive folder for the after-close archive (12.8)
```

### 14.3 Existing commands referenced

```bash
python3 india-scanner/scan.py universe --index nifty50
python3 india-scanner/scan.py orb --at 10:15
python3 india-entry/entry.py check RELIANCE
python3 india-exit/exit.py plan --stop or-mid --target 1R --write
python3 india-timemachine/timemachine.py run --write
python3 india-budget/size.py --write
python3 india-risk/check.py
python3 india-broker/ticket.py show
python3 india-alerts/alerts.py add --from-plan
python3 india-alerts/alerts.py check --price RELIANCE=1227.8
python3 -m unittest discover -s tests -v
```

---

*This roadmap describes proposed changes. It is not financial, tax or legal
advice. Trading can lose money, including more than planned when prices gap.
Talk to a SEBI-registered adviser and a qualified CA for advice on your own
situation.*
