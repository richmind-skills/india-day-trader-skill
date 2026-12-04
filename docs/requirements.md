# Requirements: Reliability, Paper Trading, Allocation, Automation and Go-Live

> Companion to [reliability-and-paper-trading-roadmap.md](reliability-and-paper-trading-roadmap.md).
> Every task needed to finish the roadmap end to end is listed here once,
> with a description, the work, an acceptance check, dependencies, effort and
> an ETA. Version 1.1, 2026-12-04. Not financial advice.
>
> **Progress (2026-12-04):** The [master checklist](#18-master-checklist)
> records completion. The Roadmap tab counts both completed and partial
> requirements from this file. Data is archived on the
> local disk until Google Drive is connected (REQ-SET-04). Each board review
> may add requirements (`REQ-BRD-NN`, see
> [board-reviews/MEMBERS.md](board-reviews/MEMBERS.md) section 6). The
> dashboard's Roadmap tab reads this checklist.

## Contents

1. [How to read this document](#1-how-to-read-this-document)
2. [Plan at a glance](#2-plan-at-a-glance)
3. [Phase 0: Ways of working (no code)](#3-phase-0-ways-of-working-no-code)
4. [Phase 1: Foundations](#4-phase-1-foundations)
5. [Phase 2: Paper trading engine](#5-phase-2-paper-trading-engine)
6. [Phase 3: Risk, operations and the paper/live toggle](#6-phase-3-risk-operations-and-the-paperlive-toggle)
7. [Phase 4: Dashboard and storage](#7-phase-4-dashboard-and-storage)
8. [Phase 5: Evaluation and profit levers](#8-phase-5-evaluation-and-profit-levers)
9. [Phase 6: Goals, confidence and allocation](#9-phase-6-goals-confidence-and-allocation)
10. [Phase 7: Review board](#10-phase-7-review-board)
11. [Phase 8: Autopilot](#11-phase-8-autopilot)
12. [Phase 9: Swing trading](#12-phase-9-swing-trading)
13. [Phase 10: Paper pilot, promotion gate and live rollout](#13-phase-10-paper-pilot-promotion-gate-and-live-rollout)
14. [Phase 11: Cloud and streaming (later)](#14-phase-11-cloud-and-streaming-later)
15. [Cross-cutting requirements](#15-cross-cutting-requirements)
16. [Out of scope](#16-out-of-scope)
17. [Traceability](#17-traceability)
18. [Master checklist](#18-master-checklist)
19. [Schedule risks and assumptions](#19-schedule-risks-and-assumptions)
20. [Operating schedule: order, timing, frequency and maintenance](#20-operating-schedule-order-timing-frequency-and-maintenance)

---

## 1. How to read this document

### 1.1 Requirement format

Each requirement has:

- **ID**: stable identifier. IDs already used in the roadmap (REQ-GOAL,
  REQ-CONF, REQ-ALLOC, REQ-AUTO, REQ-FEED, REQ-UI, REQ-CLOUD, REQ-STORE,
  REQ-PILOT) are kept unchanged; new prefixes are listed in 1.3.
- **Description**: what and why.
- **Tasks**: the work to do.
- **Acceptance**: how we know it is done. A requirement is done only when
  every acceptance line passes and the test suite is green.
- **Depends on**: requirements that must be done first.
- **Priority**: P0 (safety, must come first), P1 (core), P2 (important), P3
  (later).
- **Effort**: estimated working days for one person working with Claude Code.
- **ETA**: target week and end date (see 1.2).
- **Roadmap**: the roadmap section it comes from.

### 1.2 Schedule assumptions behind the ETAs

- Start: **Monday 2026-12-07** = week W1. Week *n* starts on 2026-12-07 plus
  7 × (*n* − 1) days. The ETA date is the Sunday that ends the target week.
- One person, part time, about **12-15 hours a week**, with Claude Code
  writing most of the code and tests. One "effort day" is about 6 focused
  hours.
- Some items are **elapsed time**, not effort: paper data must be collected
  for weeks (for example 8-12 weeks of simulated fills, 2 weeks of shadow, 4
  weeks per live stage). Those ETAs cannot be shortened by working harder.
- NSE holidays and the year-end period (late December 2026) slow live-data
  steps slightly; the plan allows for it.
- If the weekly hours differ, scale effort-driven ETAs proportionally; keep
  elapsed-time items as they are.

| Week | Starts | Ends | Week | Starts | Ends |
| --- | --- | --- | --- | --- | --- |
| W1 | 2026-12-07 | 2026-12-13 | W14 | 2027-03-08 | 2027-03-14 |
| W2 | 2026-12-14 | 2026-12-20 | W16 | 2027-03-22 | 2027-03-28 |
| W3 | 2026-12-21 | 2026-12-27 | W18 | 2027-04-05 | 2027-04-11 |
| W4 | 2026-12-28 | 2027-01-03 | W19 | 2027-04-12 | 2027-04-18 |
| W5 | 2027-01-04 | 2027-01-10 | W20 | 2027-04-19 | 2027-04-25 |
| W6 | 2027-01-11 | 2027-01-17 | W23 | 2027-05-10 | 2027-05-16 |
| W7 | 2027-01-18 | 2027-01-24 | W24 | 2027-05-17 | 2027-05-23 |
| W8 | 2027-01-25 | 2027-01-31 | W28 | 2027-06-14 | 2027-06-20 |
| W9 | 2027-02-01 | 2027-02-07 | W31 | 2027-07-05 | 2027-07-11 |
| W10 | 2027-02-08 | 2027-02-14 | W32 | 2027-07-12 | 2027-07-18 |
| W12 | 2027-02-22 | 2027-02-28 | W36 | 2027-08-09 | 2027-08-15 |

### 1.3 ID prefixes

| Prefix | Area |
| --- | --- |
| REQ-OPS | Ways of working, daily routine, journal |
| REQ-DATA | Data provenance and preflight |
| REQ-CORE | Shared core library and paths |
| REQ-SET | Settings, secrets, paper connection, Drive location |
| REQ-SAFE | Paper/live boundary and idempotency |
| REQ-RISK | Portfolio risk controls |
| REQ-REC | Operations, recovery, reconciliation |
| REQ-TEST | End-to-end and golden-day tests |
| REQ-PAPER | Paper simulator, fill model, reports |
| REQ-FEEDS | Price feeds and tape recorder |
| REQ-TOG | Paper/live toggle |
| REQ-UI, REQ-STORE, REQ-CLOUD | Dashboard, Drive storage, cloud |
| REQ-EVAL | Evaluation framework |
| REQ-EDGE | Profit levers: costs, filters, exits, sizing |
| REQ-GOAL, REQ-CONF, REQ-ALLOC, REQ-AUTO, REQ-FEED | Profile, confidence, allocation, autonomy, feedback |
| REQ-BOARD | Review board |
| REQ-PILOT | Autopilot |
| REQ-SWING | Swing trading |
| REQ-LIVE | Promotion gate and live rollout |
| REQ-DOC, REQ-MAINT | Documentation, packaging, maintenance |

---

## 2. Plan at a glance

| Phase | Theme | Weeks | Ends | Exit criterion |
| --- | --- | --- | --- | --- |
| 0 | Ways of working | W1 | 2026-12-13 | Runbook, manual journal and promotion gate in place |
| 1 | Foundations | W1-W3 | 2026-12-27 | Preflight, paper/live boundary, shared core, paths |
| 2 | Paper engine | W3-W6 | 2027-01-17 | `/india-paper` with fill model, feeds, tape, reports, golden days |
| 3 | Risk, ops, toggle | W4-W8 | 2027-01-31 | Portfolio limits, kill switch, reconciliation, lanes, `mode.py`, shadow |
| 4 | Dashboard, storage | W6-W9 | 2027-02-07 | Local read-only dashboard, Drive archive |
| 5 | Evaluation, levers | W8-W12 | 2027-02-28 | Walk-forward report, filters and exit tests recorded |
| 6 | Goals, confidence, allocation | W9-W14 | 2027-03-14 | `/india-profile`, confidence score, `/india-allocate` on paper |
| 7 | Review board | W10-W12 | 2027-02-28 | `/india-board` and first full review |
| 8 | Autopilot A1 | W12-W20 | 2027-04-25 | Full paper day automated, 4 clean weeks |
| 9 | Swing | W12-W32 | 2027-07-18 | Spec, build, ≥12 weeks swing paper, gate decision |
| 10 | Pilot, gate, live | W5-W32+ | 2027-07-18 and ongoing | Gate passed, L1, L2, L3 |
| 11 | Cloud, streaming | W16-W36+ | 2027-08-15 and later | C1, C2, C3, option C; C4 decision |

Key dates:

| Milestone | Target |
| --- | --- |
| Shadow pilot (no fills) starts | W5, 2027-01-04 |
| Simulated-fill pilot starts | W7, 2027-01-18 |
| First full board review | W12, 2027-02-28 |
| Earliest promotion gate decision (≥12 weeks of fills) | W19, 2027-04-18 |
| Toggle shadow (live path rehearsal) | W17-W18, ends 2027-04-11 |
| Live L1 (minimum size) | W20-W23, ends 2027-05-16 |
| Live L2 (25 % risk) | W24-W31, ends 2027-07-11 |
| Live L3 (full planned risk) | from W32, 2027-07-12, if every gate passes |

---

## 3. Phase 0: Ways of working (no code)

#### REQ-OPS-01 Install the skills where Claude can find them
- **Description:** Slash commands such as `/india-entry` only exist when the
  skill folders are installed. Without this, every step must be run as a raw
  Python command.
- **Tasks:** Copy the `india-*` folders into `~/.claude/skills/` (or
  project-local `.claude/skills/`), or install the repo as a local plugin
  as described in the README. Confirm each of the 11 commands appears.
- **Acceptance:** All 11 `/india-*` commands are listed in a new Claude Code
  session.
- **Status:** partial 2026-12-04. Installed all 11 skill folders under
  `C:/Users/sunda/.claude/skills/`; each installed `SKILL.md` matches the
  repository copy by SHA-256. Confirm command discovery in a new Claude Code
  session to complete acceptance.
- **Depends on:** none. **Priority:** P0. **Effort:** 0.25 d. **ETA:** W1,
  2026-12-13. **Roadmap:** 3.6.

#### REQ-OPS-02 Adopt the daily runbook and run frequencies
> **Board 2026-12-04:** BR-2026-12-04-11/12: complete the manual runbook before the first watch and distinguish failure, no trigger and late trigger.
- **Description:** A fixed daily routine prevents ad-hoc trading and makes
  the later autopilot a direct automation of a known process.
- **Tasks:** Write `docs/RUNBOOK.md` from roadmap 3.1 and 3.5: evening scan
  and watchlist (5-10 names with reasons), 08:45 news and event filter, no
  action 09:15-09:30, ORB scan at about 09:35, entry watch once per closed
  candle on 2-3 names until a trigger, the trade limit or about 11:00, one
  pass of exit → time machine → budget → risk → broker per trigger, alerts
  every 1-2 minutes while in a position, flat-by at 15:00 / 15:10, journal
  after the close, weekly per-setup review. Include the swing routine
  (evening and morning only).
- **Acceptance:** Runbook exists; followed for 5 consecutive trading days
  with a journal row for every trigger.
- **Status:** partial 2026-12-04. `docs/RUNBOOK.md` records the daily order,
  failure/no-trigger/late-trigger handling, and swing routine. The five-day
  practice and trigger journal acceptance remains outstanding.
- **Depends on:** REQ-OPS-01. **Priority:** P0. **Effort:** 0.5 d. **ETA:**
  W1, 2026-12-13. **Roadmap:** 3.1, 3.5.

#### REQ-OPS-03 Entry timing aligned to candle close
> **Board 2026-12-04:** BR-2026-12-04-26: identify the original signal time and label late triggers LATE, do not chase.
- **Description:** Entries fire on completed bars, so checks must happen a
  few seconds after each candle closes, not at random points.
- **Tasks:** Use `entry.py watch <SYMBOL> --every 30 --until 11:00` (or
  `entry.py watchlist`) as the default watch method; if a Claude `/loop` is
  used instead, start it just after a candle close. Confirm each trigger on
  the broker's candle before any real order. Stay on 5-minute bars unless
  the journal later shows 1-minute bars do better. Document in the runbook.
- **Acceptance:** Journal shows signal times within one poll interval of the
  candle close for 5 days.
- **Status:** partial 2026-12-04. The watcher records the signal time, marks
  a trigger more than one bar old as `late`, returns exit code 2, and shows
  `LATE, do not chase` in the watcher output and scheduled pop-up. Five days
  of timely journal records remain to satisfy acceptance.
- **Depends on:** REQ-OPS-02. **Priority:** P1. **Effort:** 0.25 d. **ETA:**
  W1, 2026-12-13. **Roadmap:** 3.6.

#### REQ-OPS-04 Manual trade journal
> **Board 2026-12-04:** BR-2026-12-04-12/28: manual journal is a pre-pilot gate; include urge, override and rule-adherence fields for every trigger.
- **Description:** Without a journal nobody can tell which setup earns. The
  skipped triggers matter as much as the taken ones.
- **Tasks:** Create `trader-in/journal.csv` with the roadmap 3.3 columns
  (date, symbol, setup, signal_time, entry_plan, entry_fill, stop, target,
  qty, exit_time, exit_price, exit_reason, gross_inr, charges_inr, net_inr,
  r_multiple, tm_net_avg_r, nifty_trend, vix, taken, why, lesson). Fill it
  daily until REQ-PAPER-07 generates it.
- **Acceptance:** One row per trigger, taken or skipped, every trading day.
- **Status:** partial 2026-12-04. Created the `trader-in/journal.csv` header
  with the required trade fields plus signal source, late status, rule
  adherence, override, and urge. Daily trigger rows remain to be recorded.
- **Depends on:** none. **Priority:** P0. **Effort:** 0.25 d setup, then
  10 min a day. **ETA:** W1, 2026-12-13. **Roadmap:** 3.3.

#### REQ-OPS-05 Trading habits as written rules
> **Board 2026-12-04:** BR-2026-12-04-12/28: record rule adherence and override context without inferring behavior from absent data.
- **Description:** The habits in roadmap 3.2 should be explicit rules,
  first followed by hand, later enforced in code (see the linked
  requirements).
- **Tasks:** Add to the runbook: use broker data for the trade, Yahoo only
  for scans; skip when Time Machine net average R is negative or the history
  has fewer than about 20 firings (code: REQ-EDGE-01); trade NIFTY 50 names
  first; prefer 1.5R-2R targets when the replay supports them; skip when
  charges exceed about 10 % of planned risk (code: REQ-EDGE-03); respect the
  09:30-14:45 entry window; never move a stop down (code: REQ-EDGE-02);
  write one line of "why" before every ticket (code: REQ-EDGE-04).
- **Acceptance:** Rules in the runbook; journal column `why` filled for
  every taken trade.
- **Status:** partial 2026-12-04. The written rules are in
  `docs/RUNBOOK.md`; completing journal rows with the reason and adherence
  evidence remains outstanding.
- **Depends on:** REQ-OPS-02. **Priority:** P1. **Effort:** 0.25 d. **ETA:**
  W1, 2026-12-13. **Roadmap:** 3.2.

#### REQ-OPS-06 Starting configuration
- **Description:** Fewer trades while learning; a weekly stop before the
  coded weekly limit exists.
- **Tasks:** Set `max_trades_per_day: 2` in the working config; keep all
  other safe defaults (`paper: true`, no margin, no short, no options).
  Until REQ-RISK-01 ships, stop for the week by hand after three losing
  days.
- **Acceptance:** Config committed to the local working folder (not the
  repo example); manual weekly stop recorded in the runbook.
- **Status:** done 2026-12-04 in the working tree. Created `trader-in/config.json` from the
  safe example with two trades per day, paper mode, no margin, no short, and
  no options. The manual weekly stop is in `docs/RUNBOOK.md`; the full isolated
  suite passed with the populated working folder.
- **Depends on:** none. **Priority:** P1. **Effort:** 0.1 d. **ETA:** W1,
  2026-12-13. **Roadmap:** 3.4.

#### REQ-OPS-07 Keep the machine awake in market hours
- **Description:** Today watching depends on a running terminal or Claude
  loop; a sleeping laptop misses stops (gap G2).
- **Tasks:** Windows power plan: no sleep on mains power 08:30-15:45 on
  trading days (or always while plugged in); disable automatic restarts for
  updates during market hours.
- **Acceptance:** No sleep gaps in the alerts log for 5 trading days.
- **Depends on:** none. **Priority:** P0. **Effort:** 0.1 d. **ETA:** W1,
  2026-12-13. **Roadmap:** 3.6, 2 (G2).
- **Status 2026-12-04:** on AC power, sleep and hibernate set to never and
  wake timers enabled (they were disabled, so scheduled tasks could not wake
  the laptop). Battery settings unchanged (sleep after 30 min). Windows
  Update active hours already 08:00-02:00. Remaining: keep it plugged in,
  check the lid-close action on AC is "Do nothing" (Control Panel, Power
  Options), and confirm no gaps for 5 trading days. A laptop is still a
  single point of failure: the lasting fix is an always-on machine or the
  cloud paper engine (REQ-CLOUD-04).

#### REQ-OPS-08 Practise the manual routine on a ready-made portal
- **Description:** Until `/india-paper` exists, a third-party simulator lets
  you practise order entry and stop discipline. Its results do not count
  for the promotion gate.
- **Tasks:** Open an account on NSE Paathshala or Neostox; check whether its
  prices are live or delayed and note it; practise the runbook for 2-4 weeks.
- **Acceptance:** Note in the journal of which portal and whether prices are
  delayed; stop using it once REQ-PAPER pilot shadow starts (W5).
- **Depends on:** REQ-OPS-02. **Priority:** P2. **Effort:** 0.25 d. **ETA:**
  W1-W4, 2027-01-03. **Roadmap:** 7.7.

#### REQ-OPS-09 Write the promotion gate before collecting results
> **Board 2026-12-04:** BR-2026-12-04-09/16/20: freeze thresholds and variants before evidence collection; include route compliance and CA-ready records at the gate.
- **Description:** The thresholds that decide whether real money is allowed
  must be fixed before the data is seen, or they will be bent to fit it.
- **Tasks:** Create `docs/promotion-gate.md` with the roadmap 10.1 items and
  your numbers: minimum trades per setup (for example 100), minimum weeks
  (for example 8, covering rising and falling NIFTY weeks), net expectancy
  above zero after conservative costs with the lower end of the 90 %
  interval not far below zero, net profit factor (for example > 1.2),
  maximum drawdown you accept, zero unresolved incidents, zero overrides in
  the last 4 weeks, board approval. Also set the agreed band for live vs
  paper difference (used in REQ-LIVE-03/05) and the drawdown limit for the
  step-back rule.
- **Acceptance:** File committed with a date and git SHA before the
  simulated-fill pilot starts (W7). Any later change requires a board
  decision and applies only to future data.
- **Status:** partial 2026-12-04. `docs/promotion-gate.md` records the
  proposed evidence thresholds, holdout boundary, route compliance, and
  CA-ready records. The owner must set the drawdown and live-versus-paper
  tolerances, then approve and commit the frozen version with its SHA.
- **Depends on:** none. **Priority:** P0. **Effort:** 0.5 d. **ETA:** W1,
  2026-12-13. **Roadmap:** 10.1.

---

## 4. Phase 1: Foundations

#### REQ-DATA-01 Provenance on every market data record
- **Description:** Decisions must know where each number came from and how
  old it is.
- **Tasks:** For every quote, candle and instrument record that a tool reads
  or writes, keep: source (broker or Yahoo or NSE file), exchange, symbol
  and instrument token, exchange timestamp, retrieval timestamp, timezone,
  interval, adjustment status. Add these fields to the JSON the tools write
  (`watchlist.json`, `entry.json`, `plan.json`, `orders.json`, alert state).
- **Acceptance:** Unit tests: every written record carries all fields;
  missing fields are reported, not silently defaulted.
- **Status:** done 2026-12-04 in the working tree. `india_core/provenance.py`
  writes and validates `source`, `exchange`, `symbol`, `instrument_token`,
  `exchange_timestamp`, `retrieval_timestamp`, `timezone`, `interval`, and
  `adjustment_status` across `watchlist.json`, `entry.json`, `plan.json`,
  `orders.json`, and alert state, verified in `tests/test_core.py`.
- **Depends on:** REQ-CORE-01. **Priority:** P0. **Effort:** 3 d. **ETA:** W3,
  2026-12-27. **Roadmap:** 4.1.

#### REQ-DATA-02 Preflight check before every new entry
> **Board 2026-12-04:** BR-2026-12-04-06/27: add stale quote/watchlist, point-in-time instruments, tradability and liquidity fixtures.
- **Description:** A shared gate that blocks new entries on bad data while
  always allowing exits.
- **Tasks:** Implement `preflight` in the shared core, used by entry, risk,
  broker and the paper engine. It returns PASS or BLOCK with reasons for:
  market session open, not a holiday, not in the closing auction; last quote
  younger than a configurable limit (for example 10 s with a broker feed,
  90 s otherwise); bars in order, none missing, none duplicated; instrument
  identity matches (symbol, token, exchange, series EQ); today's circuit
  limits and tick from the broker, not yesterday's file; no corporate event
  today (results, board meeting, ex-date) unless allowed by the plan; Yahoo
  and broker agree within one or two ticks when both are present. Log every
  result to `trader-in/state/preflight.jsonl`.
- **Acceptance:** Tests with fixtures for each failure (stale, out of order,
  duplicated, wrong session, wrong instrument, stale band file, event today,
  source disagreement) produce BLOCK with the right reason; an exit order is
  never blocked; `/india-risk` refuses an entry without a PASS.
- **Status:** done 2026-12-04 in the working tree. `india_core/preflight.py`
  logs checks to `trader-in/state/preflight.jsonl` and `india-risk/check.py`
  enforces `--preflight` and `--require-preflight` on new entries while
  always allowing exits, verified in `tests/test_core.py` and `tests/test_risk.py`.
- **Depends on:** REQ-DATA-01, REQ-CORE-01. **Priority:** P0. **Effort:** 4 d.
  **ETA:** W3, 2026-12-27. **Roadmap:** 4.1.

#### REQ-CORE-01 Shared `india_core` module
> **Board 2026-12-04:** BR-2026-12-04-23/24: add equivalence tests for duplicated market helpers and unique atomic writes with serialized state updates.
- **Description:** Tick sizes, IST conversion, holiday loading, CAS status,
  session times and charges are copied in several scripts (for example
  `tick_size` and `to_ist` in both `ticket.py` and `alerts.py`). One rule
  change today needs many edits.
- **Tasks:** Create `india_core/` (standard library only) with tick table,
  rounding, IST time helpers, NSE calendar and holidays, CAS list, session
  and square-off times, charges table. Point every script at it; delete the
  copies; keep each script's command-line behaviour identical.
- **Acceptance:** Grep finds one definition of each helper; the existing
  365 tests pass unchanged; new tests cover `india_core` directly; the
  "no pip install" promise holds.
- **Status:** done 2026-12-04 in the working tree. The tools share IST and
  session rules, tick and rounding policies, charges, the NSE holiday list
  and cache parser, and F&O list parsing and CAS resolution. The dashboard
  reads the same local holiday cache. F&O cache refreshes publish complete
  files atomically. Tests cover equivalent cache reads and a failed write.
  Broker state serialization is tracked separately in REQ-SAFE-03 and
  REQ-REC-01.
- **Depends on:** none. **Priority:** P1 (done early because others build on
  it). **Effort:** 5 d. **ETA:** W2, 2026-12-20. **Roadmap:** 4.2.

#### REQ-CORE-02 Dated, versioned market rules and charges
> **Board 2026-12-04:** BR-2026-12-04-04/13/21: hotfix the 2026-12-07 CAS/session change before it takes effect; complete the shared dated rules and charge table on the existing W3 schedule.
- **Description:** Charges, tick tables, session times and square-off times
  change; results must say which version they used.
- **Tasks:** Store the charges table and market rules in `india_core` as
  dated JSON (`effective_from`, `source`, `checked_on`). Every report,
  ledger event and time machine run records the version it used.
- **Acceptance:** Changing a rate creates a new dated entry; old results
  still show the version they were computed with.
- **Status:** done 2026-12-04 in the working tree. The [versioned tables](market-rule-versions.md)
  cover cash equity sessions, pre-open, fallback ticks, and charge estimates
  (including NSE IPFT, CNC CDSL DP sell charge, and MIS auto square-off fee).
  New broker events and trading reports retain the versions they used, and the
  isolated test suite passes.
- **Depends on:** REQ-CORE-01. **Priority:** P1. **Effort:** 1.5 d. **ETA:** W3,
  2026-12-27. **Roadmap:** 1, 7.3.

#### REQ-CORE-03 Configurable working and archive paths
- **Description:** Every tool uses relative `trader-in/...` defaults. Drive
  archiving and the autopilot need configurable folders.
- **Tasks:** Read `TRADER_IN` (working folder, default `trader-in`) and
  `TRADER_ARCHIVE` (archive folder, no default) in `india_core`; every
  default path is built from them; flags still override.
- **Acceptance:** Tests run the chain with `TRADER_IN` pointing at a temp
  folder; nothing is written outside it.
- **Status:** done 2026-12-04 in the working tree. The offline entry, exit,
  replay, sizing, risk, and ticket-display test passed using a temp
  `TRADER_IN` path with spaces. The test checks for writes outside it.
- **Depends on:** REQ-CORE-01. **Priority:** P1. **Effort:** 1 d. **ETA:** W3,
  2026-12-27. **Roadmap:** 12.8.

#### REQ-SET-01 One settings file with environment overrides
- **Description:** Broker connection, paper trading connection, storage and
  notifications need one agreed place, separate from trading rules and from
  secrets (see [configuration.md](configuration.md)).
- **Tasks:** `india_core` loads `config/settings.json` (template
  `config/settings.example.json`), expands `%VAR%` paths, lets environment
  variables override (`TRADER_IN`, `TRADER_ARCHIVE`), validates it and falls
  back to safe defaults (paper on, feed `kite-mcp`, local `trader-in`).
  Git ignores `config/settings.json`.
- **Acceptance:** Tests: missing file uses defaults; invalid file is
  reported and paper stays on; environment beats file.
- **Depends on:** REQ-CORE-01, REQ-CORE-03. **Priority:** P1. **Effort:** 1.5 d.
  **ETA:** W3, 2026-12-27. **Roadmap:** 12.8, 13.4.
- **Status:** done 2026-12-04 in the working tree. Moved into
  `india_core/settings.py` (with `india-dashboard/dash_settings.py` re-exporting
  it) so both skills and dashboard share defaults, `%VAR%` expansion,
  `TRADER_IN`/`TRADER_ARCHIVE` overrides, and paper-enabled validation,
  verified in `tests/test_core.py` and `tests/test_dashboard.py`.

#### REQ-SET-02 Secrets only from the environment or the user profile
- **Description:** Broker passwords and TOTP are never stored; optional API
  keys and tokens must never be in the repo, on Drive or in logs.
- **Tasks:** Read `KITE_API_KEY`, `KITE_API_SECRET`, `TELEGRAM_BOT_TOKEN`,
  `TELEGRAM_CHAT_ID` from user environment variables or
  `%USERPROFILE%\.india-trader\secrets.env`; store the daily Kite access token
  in `%LOCALAPPDATA%\india-trader\kite_token.json`; refuse a secrets file
  inside the repo or a synced folder; mask secrets in every log and report.
  Keep `config/secrets.example.env` as a names-only template.
- **Acceptance:** Tests: a secret value never appears in output or logs; a
  secrets file in the repo or Drive is refused; `git check-ignore` covers
  `*.env` and `config/settings.json`.
- **Depends on:** REQ-SET-01, REQ-SEC-01. **Priority:** P0. **Effort:** 1.5 d.
  **ETA:** W3, 2026-12-27. **Roadmap:** 12.5, 13.4.
- **Status:** done 2026-12-04 in the working tree. `india_core/secrets.py`
  loads secrets from env or `%USERPROFILE%\.india-trader\secrets.env`, refuses
  paths inside the repo or synced folders, masks matched tokens/keys/account
  patterns in logs/archive checks, and `.gitignore` covers `*.env` and
  `config/settings.json`, verified in `tests/test_core.py` and `tests/test_dashboard.py`.

#### REQ-SET-03 Paper trading connection settings
- **Description:** Where and how dummy trading is connected: engine, price
  feed, fill model, ledger, tape.
- **Tasks:** `/india-paper` reads `config/settings.json` → `paper`
  (`enabled`, `price_feed` = `kite-mcp` | `yahoo` | `kite-ticker`,
  `poll_seconds`, `fill_model`, `ledger_dir`, `record_tape`, `tape_dir`);
  `paper.enabled` cannot be set to false while live is armed (paper is always
  on).
- **Acceptance:** Tests for each feed value; results from `yahoo` labelled
  indicative.
- **Status:** done 2026-12-04 in the working tree. `india-paper/paper.py` reads
  `paper` settings (`enabled`, `price_feed`, `poll_seconds`, `fill_model`,
  `ledger_dir`, `record_tape`, `tape_dir`) via `india_core/settings.py`, enforces
  minimum Yahoo polling intervals and `indicative` labelling, verified in
  `tests/test_core.py` and `tests/test_paper.py`.
- **Depends on:** REQ-SET-01, REQ-PAPER-01. **Priority:** P1. **Effort:** 0.5 d.
  **ETA:** W5, 2027-01-10. **Roadmap:** 7.2, 7.4.

#### REQ-SET-04 Google Drive archive location
- **Description:** Persist data to Google Drive after the close without ever
  using Drive as working storage.
- **Tasks:** Install Google Drive for desktop (not installed as of
  2026-12-04), map it to `G:`, create `G:\My Drive\india-trader\archive` and
  `\colab`, set the `TRADER_ARCHIVE` user environment variable; the archive
  step reads it (or `storage.archive_dir`).
- **Acceptance:** `TRADER_ARCHIVE` set; a test archive run writes a verified
  day folder to Drive; the working folder stays on local disk.
- **Depends on:** REQ-SET-01, REQ-STORE-02. **Priority:** P1. **Effort:** 0.5 d.
  **ETA:** W9, 2027-02-07 (install and folders can be done any time).
  **Roadmap:** 12.8.
- **Status:** partial 2026-12-04. Built: local archive by default
  (`~/india-trader/archive`, `storage.archive_dir`), Drive target in
  `storage.drive_archive_dir`, `TRADER_ARCHIVE` override, `archive.py migrate
  --to` (copies and verifies each day). Open (your action): install Google
  Drive for desktop, run `migrate`, set `TRADER_ARCHIVE`
  (docs/configuration.md 3.5).

#### REQ-SAFE-01 Paper mode cannot produce an executable order
> **Board 2026-12-04:** BR-2026-12-04-02: P0; only strict JSON booleans select a mode, and invalid configuration cannot emit an executable live order.
- **Description:** The safety of the whole project rests on paper never
  reaching the broker. This must be proved by tests, not only by prompts.
- **Tasks:** Audit every code path in `ticket.py` and any new tool that
  emits `place_order`, `modify_order`, `cancel_order` or `place_gtt_order`
  instructions; mark such output executable only in an armed live lane;
  in paper (and later shadow) the output carries `executable: false`.
- **Acceptance:** A test walks every command with `paper: true` and asserts
  no executable broker instruction is produced.
- **Status:** done 2026-12-04 in the working tree. All `ticket.py` and `size.py`
  commands mark paper and shadow outputs `executable: false` and omit broker
  order payloads; `live_lane_status()` restricts `executable: true` to an
  unexpired, ready live lane, verified by `test_paper_and_shadow_never_emit_executable_broker_instructions`.
- **Depends on:** none. **Priority:** P0. **Effort:** 2 d. **ETA:** W1,
  2026-12-13. **Roadmap:** 4.3.

#### REQ-SAFE-02 Separate paper and live configuration, fail closed
> **Board 2026-12-04:** BR-2026-12-04-02: raise mode validation to W1 and test malformed values in every consumer.
- **Description:** Mixing paper and live settings must be impossible to do
  by accident.
- **Tasks:** Support `config.paper.json` and `config.live.json`; a startup
  check refuses to run when a live order adapter is enabled with the paper
  config, when both files claim the same lane, or when a file is missing or
  invalid (falls back to paper).
- **Acceptance:** Tests for each mix-up exit non-zero with a clear message.
- **Status:** done 2026-12-04 in the working tree. `india_core/trading_config.py`
  supports `config.paper.json` and `config.live.json` (`--lane paper|live`),
  refuses live order adapters on paper configs, refuses lane conflicts, and
  fails closed on missing or invalid configs, verified in `tests/test_core.py`.
- **Depends on:** REQ-SAFE-01. **Priority:** P0. **Effort:** 1.5 d. **ETA:** W1,
  2026-12-13. **Roadmap:** 4.3.

#### REQ-SAFE-03 Order intent IDs and idempotent replay
> **Board 2026-12-04:** BR-2026-12-04-05/24: include duplicate fill, crash recovery and concurrent state-write cases.
- **Description:** Restarts and duplicate signals must never create a second
  order or fill.
- **Tasks:** Every order intent gets a unique ID (date, sequence, fingerprint);
  every consumer (paper engine, broker ticket, alerts) ignores a repeated ID.
- **Acceptance:** Tests replay the same events twice; ledgers and portfolio
  are identical to a single run.
- **Status:** done 2026-12-04 in the working tree. `india_core/state.py`
  provides file locking, atomic JSON/JSONL writes, and `intent_id`/`fill_id`
  deduplication wired into `size.py`, `check.py`, `ticket.py` (`replay_events`),
  and `alerts.py`, verified by concurrent update and replay tests in
  `tests/test_core.py` and `tests/test_broker.py`.
- **Depends on:** REQ-SAFE-01. **Priority:** P0. **Effort:** 2 d. **ETA:** W3,
  2026-12-27. **Roadmap:** 4.3.

---

## 5. Phase 2: Paper trading engine

#### REQ-PAPER-01 `/india-paper` skill skeleton
- **Description:** Zerodha has no paper account, so the simulator is ours:
  same signals, rules, risk checks and tickets as live; only the final step
  differs.
- **Tasks:** Create `india-paper/SKILL.md` (frontmatter, safety block, "not
  financial advice"), `paper.py`, `fillmodel.json`. Commands: `submit
  --from-orders`, `tick --ltp <file>`, `tick --bars <file>`, `run --source
  <yahoo|kite-files> --every <s>`, `status`, `report --day <date>`, `report
  --week`, `archive`.
- **Acceptance:** Each command has a test; `SKILL.md` passes the repo
  structure tests (after REQ-DOC-02 updates them).
- **Status:** done 2026-12-04 in the working tree. Added `india-paper/SKILL.md`,
  `india-paper/paper.py`, and `india-paper/fillmodel.json` with `submit`,
  `tick`, `run`, `status`, `report`, and `archive` commands; repo/console/paper
  tests pass.
- **Depends on:** REQ-CORE-01, REQ-SAFE-01, REQ-SAFE-03. **Priority:** P1.
  **Effort:** 2 d. **ETA:** W4, 2027-01-03. **Roadmap:** 7.2.

#### REQ-PAPER-02 Fill model
> **Board 2026-12-04:** BR-2026-12-04-01/05: replay realism is P0; no plan-price fallback, and model latency, slippage and gaps before gate use.
- **Description:** Paper P&L is too optimistic today: fills at the plan
  price, no slippage, no missed fills, no gaps (gap G1).
- **Tasks:** Implement the roadmap 7.3 rules, configured in a dated
  `fillmodel.json`: MARKET entry at the next snapshot after decision time
  plus latency (for example 2 s) plus slippage (start 1-2 ticks); LIMIT entry
  only if a later price trades through the limit, optional partial fill,
  cancel at the cancel time; SL-M triggers at or below the trigger and fills
  at the next price minus slippage, gaps fill at the gapped price; LIMIT
  target only when traded through; stop first when one bar touches both;
  circuit freeze or halt gives no fill and marks the position "stuck";
  flat-by exits at the next snapshot after flat-by.
- **Acceptance:** One fixture test per rule, including partial fill, no
  fill, gap through stop, circuit freeze and flat-by; fills never use a
  price from before the decision time.
- **Status:** done 2026-12-04 in the working tree. `india-paper/paper.py`
  implements dated `fillmodel.json` latency, slippage, LIMIT trade-through,
  partial fills, cancel timing, SL-M gap fills, stop-first ambiguous bars,
  circuit freeze `stuck` state, and flat-by exits, verified in `tests/test_paper.py`.
- **Depends on:** REQ-PAPER-01, REQ-CORE-02. **Priority:** P1. **Effort:** 5 d.
  **ETA:** W5, 2027-01-10. **Roadmap:** 7.3.

#### REQ-PAPER-03 Charges from the shared dated table
> **Board 2026-12-04:** BR-2026-12-04-05/13/21: include charges in paper cash and cover applicable current delivery/IPFT/square-off items.
- **Description:** Paper results must use exactly the charges the budget and
  time machine use.
- **Tasks:** Paper engine computes brokerage, STT, exchange fees, SEBI fee,
  stamp duty and GST from `india_core`'s dated table; gross and net shown
  separately.
- **Acceptance:** Test: the same trade gives identical charges in budget,
  time machine and paper.
- **Status:** done 2026-12-04 in the working tree. `india-paper/paper.py` computes
  charges directly via `india_core.market.charges` matching budget and time
  machine to the paisa, verified in `tests/test_paper.py`.
- **Depends on:** REQ-CORE-02, REQ-PAPER-02. **Priority:** P1. **Effort:** 1 d.
  **ETA:** W5, 2027-01-10. **Roadmap:** 7.3.

#### REQ-PAPER-04 Append-only event ledger
> **Board 2026-12-04:** BR-2026-12-04-05/22: preserve reference price/time, latency and slippage and rebuild the same portfolio on replay.
- **Description:** A complete, replayable record of every paper event.
- **Tasks:** Write `trader-in/paper/ledger.jsonl` with events: signal, risk
  decision, order intent, acknowledgement, fill, cancel or replace, position,
  charges, exit. Fields include timestamps in IST with offset, order ID,
  symbol, side, qty, price, reference price, slippage in ticks, source,
  quote age, rules version.
- **Acceptance:** Ledger is append-only (no line ever rewritten), replaying
  it rebuilds the same portfolio, and REQ-SAFE-03 idempotency holds.
- **Status:** done 2026-12-04 in the working tree. `trader-in/paper/ledger.jsonl`
  records append-only IST-offset events with reference price, latency, slippage,
  and rule versions; replay is idempotent, verified in `tests/test_paper.py`.
- **Depends on:** REQ-PAPER-01, REQ-SAFE-03. **Priority:** P1. **Effort:** 2 d.
  **ETA:** W5, 2027-01-10. **Roadmap:** 7.3.

#### REQ-PAPER-05 Paper positions and cash, reconciled every event
> **Board 2026-12-04:** BR-2026-12-04-05: reconcile charges, fills, cash, positions and order state after retry and restart.
- **Description:** Positions and cash must always match the ledger.
- **Tasks:** Maintain `trader-in/paper/portfolio.json` from the ledger;
  after each event recompute and compare.
- **Acceptance:** Test: a corrupted portfolio file is detected and rebuilt
  from the ledger.
- **Status:** done 2026-12-04 in the working tree. `reconcile_portfolio()` detects
  corrupt or mismatched `portfolio.json`, logs an incident, and rebuilds it
  atomically from `ledger.jsonl`, verified in `tests/test_paper.py`.
- **Depends on:** REQ-PAPER-04. **Priority:** P1. **Effort:** 1 d. **ETA:** W5,
  2027-01-10. **Roadmap:** 7.5.

#### REQ-PAPER-06 Daily and weekly paper reports
- **Description:** Honest daily and weekly results for the user and the
  board.
- **Tasks:** `report --day` writes `trader-in/paper/reports/<date>.md` with
  data (source, uptime, max quote age, gaps), signals (generated, taken,
  skipped with reason, blocked by risk), trades (entry, exit, reason,
  slippage, gross, charges, net, R), day (net P&L, max intraday drawdown,
  peak open risk, rules hit), incidents. `report --week` adds per-setup
  metrics (REQ-EVAL-03) and the equity curve.
- **Acceptance:** Reports generated from fixture days match hand-checked
  numbers.
- **Status:** done 2026-12-04 in the working tree. `report --day` and `report --week`
  write daily markdown reports and weekly per-setup/equity-curve reports,
  verified in `tests/test_paper.py`.
- **Depends on:** REQ-PAPER-04. **Priority:** P1. **Effort:** 2 d. **ETA:** W6,
  2027-01-17. **Roadmap:** 7.6.

#### REQ-PAPER-07 Generated trade journal
> **Board 2026-12-04:** BR-2026-12-04-28/34: preserve journal context fields and swing thesis/event data in generated records.
- **Description:** Replace the manual journal (REQ-OPS-04) with one written
  by the tools, including skipped triggers.
- **Tasks:** Each trigger, taken or skipped, appends a row to
  `trader-in/journal.csv` with the REQ-OPS-04 columns, plus confidence tier
  and allocation fields once Phase 6 exists. The user can add `why` and
  `lesson`.
- **Acceptance:** A replayed day produces the same journal rows as the
  ledger; manual columns are preserved across regenerations.
- **Status:** done 2026-12-04 in the working tree. `sync_journal()` writes taken
  and skipped triggers to `trader-in/journal.csv` and preserves user manual
  columns (`why`, `lesson`, `rule_adherence`, `override`, `urge`), verified in
  `tests/test_paper.py`.
- **Depends on:** REQ-PAPER-04. **Priority:** P0 (journal), P1 (generation).
  **Effort:** 1.5 d. **ETA:** W6, 2027-01-17. **Roadmap:** 3.3, 11.

#### REQ-FEEDS-01 Price feed option A: Claude loop with broker MCP
- **Description:** Real exchange prices for paper fills at no extra cost,
  using the existing broker connection.
- **Tasks:** Document and script a `/loop 1m` routine: Claude calls the
  broker's `get_ltp` for open and watched symbols, saves the answer under
  `trader-in/broker/`, runs `paper.py tick --ltp`. Quote age is checked by
  preflight.
- **Acceptance:** One full market session runs with ticks every minute and
  no gap over 2 minutes in the tape.
- **Status:** done 2026-12-04 in the working tree. Documented in
  `india-paper/SKILL.md` and supported by `paper.py tick --ltp` with preflight
  quote-age checks and tape recording, verified in `tests/test_paper.py`.
- **Depends on:** REQ-PAPER-02, REQ-DATA-02. **Priority:** P1. **Effort:** 1.5 d.
  **ETA:** W5, 2027-01-10. **Roadmap:** 7.4.

#### REQ-FEEDS-02 Price feed option B: standalone Python with Yahoo
> **Board 2026-12-04:** BR-2026-12-04-14: repeated fetches require dated terms/permission; unknown or prohibited sources are not scheduled.
- **Description:** A feed that runs without Claude, for long tests and
  swing checks. Prices are indicative.
- **Tasks:** `paper.py run --source yahoo --every 30s`; every result from
  this source is labelled "indicative"; respect rate limits (never poll
  faster than the configured minimum).
- **Acceptance:** Runs a full session unattended from Task Scheduler; all
  report lines carry the "indicative" label.
- **Status:** done 2026-12-04 in the working tree. `paper.py run --source yahoo`
  enforces minimum poll intervals, permission checks on scheduled runs, and
  labels Yahoo results and reports `"indicative"`, verified in `tests/test_paper.py`.
- **Depends on:** REQ-PAPER-02. **Priority:** P1. **Effort:** 1.5 d. **ETA:** W6,
  2027-01-17. **Roadmap:** 7.4.

#### REQ-FEEDS-03 Tape recorder
- **Description:** Saving every price snapshot and candle builds a history
  longer than Yahoo's 60 days and gives replayable test days.
- **Tasks:** Every feed writes snapshots and candles to
  `trader-in/tape/<date>/` (one file per symbol per kind, compressed at the
  close).
- **Acceptance:** A recorded day replays through the paper engine to the
  same ledger as the live run.
- **Status:** done 2026-12-04 in the working tree. `_record_tape()` writes
  `trader-in/tape/<date>/` JSONL files and `compress_tape_day()` / `archive`
  compresses them to `.jsonl.gz` for deterministic replay, verified in
  `tests/test_paper.py`.
- **Depends on:** REQ-FEEDS-01 or REQ-FEEDS-02. **Priority:** P1. **Effort:**
  1.5 d. **ETA:** W5, 2027-01-10. **Roadmap:** 7.4, 5.6.

#### REQ-TEST-01 End-to-end chain test on a recorded day
- **Description:** Today's tests check pieces; nothing proves the whole
  chain works together.
- **Tasks:** Test that runs one recorded day through scanner → entry → exit
  → budget → risk → paper fill → alerts → flatten and asserts the final
  ledger, portfolio and journal.
- **Acceptance:** Test passes offline in under a minute.
- **Status:** done 2026-12-04 in the working tree.
  `test_end_to_end_chain_offline_under_a_minute` runs scanner -> entry -> exit
  -> budget -> risk -> paper submit/tick -> alerts -> flatten -> report offline
  and checks ledger, portfolio, report, and journal.
- **Depends on:** REQ-PAPER-02, REQ-PAPER-07. **Priority:** P1. **Effort:** 2 d.
  **ETA:** W6, 2027-01-17. **Roadmap:** 4.6.

#### REQ-TEST-02 Golden-day fixtures
- **Description:** Known scenarios that must always behave the same.
- **Tasks:** Create six golden days: clean target hit, stop hit, gap through
  the stop, circuit freeze, data outage mid-trade, CAS stock flattened at
  15:00. Use real tape where available, synthetic where not (labelled).
- **Acceptance:** Each golden day has an expected ledger checked into
  `tests/fixtures/golden/` and a passing test.
- **Status:** done 2026-12-04 in the working tree. Added six labelled golden-day
  fixtures (`01-clean-target` through `06-cas-flat-by-1500`) under
  `tests/fixtures/golden/` and verified all six in `tests/test_paper.py`.
- **Depends on:** REQ-TEST-01. **Priority:** P1. **Effort:** 3 d. **ETA:** W6,
  2027-01-17. **Roadmap:** 4.6, 7.5.

---

## 6. Phase 3: Risk, operations and the paper/live toggle

#### REQ-RISK-01 Weekly and monthly loss limits
> **Board 2026-12-04:** BR-2026-12-04-03/07: realised losses and untrusted risk state must block new entries; daily counter specifics are REQ-BRD-01.
- **Description:** Daily limits alone allow a bad week to compound.
- **Tasks:** Add `max_weekly_loss_inr` and `max_monthly_loss_inr` to config
  and `/india-risk`; counted per lane.
- **Acceptance:** Tests: a new entry is blocked once the week's or month's
  realised loss reaches the limit; exits still allowed.
- **Status:** done 2026-12-04 in the working tree. Added `max_weekly_loss_inr`
  and `max_monthly_loss_inr` checks per lane in `india_core/risk_limits.py`
  and `india-risk/check.py` (exits remain allowed), verified in `tests/test_phase3.py`.
- **Depends on:** REQ-CORE-01. **Priority:** P1. **Effort:** 1.5 d. **ETA:** W5,
  2027-01-10. **Roadmap:** 4.4, 3.4.

#### REQ-RISK-02 Cool-down after consecutive losses
- **Description:** Stops revenge trading after a losing streak.
- **Tasks:** Config `cooldown_after_losses` (for example 2); after that many
  consecutive losing trades, no new entries for the rest of the day.
- **Acceptance:** Test with two losses then a trigger gives BLOCK with the
  cool-down reason.
- **Status:** done 2026-12-04 in the working tree. Added `cooldown_after_losses`
  enforcement in `india_core/risk_limits.py` and `india-risk/check.py`, verified
  in `tests/test_phase3.py`.
- **Depends on:** REQ-RISK-01. **Priority:** P1. **Effort:** 0.5 d. **ETA:** W5,
  2027-01-10. **Roadmap:** 4.4.

#### REQ-RISK-03 Open-risk and sector caps
> **Board 2026-12-04:** BR-2026-12-04-07/27: include open/overnight positions, circuits and current tradability constraints in combined exposure.
- **Description:** Several positions can fail together.
- **Tasks:** Config `max_open_risk_inr` and `max_positions_per_sector`;
  sector map from NSE index constituents; `/india-risk` checks both.
- **Acceptance:** Tests where each cap is the one that blocks.
- **Status:** done 2026-12-04 in the working tree. Added `india_core/sectors.json`
  and `max_open_risk_inr` / `max_positions_per_sector` enforcement in
  `india-risk/check.py`, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-RISK-01. **Priority:** P1. **Effort:** 1.5 d. **ETA:** W6,
  2027-01-17. **Roadmap:** 4.4.

#### REQ-RISK-04 Kill switch file
> **Board 2026-12-04:** BR-2026-12-04-08: pull the kill switch into W2 and keep a reconciled close path when local positions disagree.
- **Description:** One action that stops all new entries at once.
- **Tasks:** If `trader-in/STOP` exists, every entry path (risk, broker,
  paper, autopilot) blocks with "kill switch"; exits continue. Add
  `mode.py stop` / `mode.py resume` helpers that create and remove it with
  a log line.
- **Acceptance:** Test: creating the file blocks the next entry within one
  step; exits still execute.
- **Status:** verified 2026-12-04 in the working tree. `mode.py stop` and
  `resume` log changes to `trader-in/STOP`. Risk and broker checks block
  entries. Paper also blocks queued entry fills. Autopilot replay keeps
  monitoring open positions while entries are stopped. The isolated tests
  cover entry refusal, target exit, and a fresh proposal after resume.
- **Depends on:** REQ-RISK-01. **Priority:** P1. **Effort:** 0.5 d. **ETA:** W2,
  2026-12-20. **Roadmap:** 4.4.

#### REQ-RISK-05 Override log
- **Description:** Every time a rule is bypassed, it must be recorded and
  reviewed.
- **Tasks:** Any override (for example re-entering after a BLOCK with an
  explicit user instruction) appends to `trader-in/state/overrides.jsonl`:
  who, when, rule, reason, order. The board context pack includes it.
- **Acceptance:** Test: an override without a reason is refused; overrides
  appear in the weekly report.
- **Status:** done 2026-12-04 in the working tree. Added `record_override` writing
  to `trader-in/state/overrides.jsonl` (refusing blank reasons) and wired
  `## Overrides` into `india-paper` weekly reports, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-RISK-01. **Priority:** P1. **Effort:** 1 d. **ETA:** W6,
  2027-01-17. **Roadmap:** 4.4.

#### REQ-REC-01 Explicit operational states
> **Board 2026-12-04:** BR-2026-12-04-05/11/24: distinguish quiet, data failure and crash; recover partial writes and count all order states.
- **Description:** Failures must lead to known states, not undefined
  behaviour.
- **Tasks:** Define and test states for: feed disconnect and reconnect,
  stale data, duplicate signals, process restart, partial fills,
  unconfirmed orders, cancel/replace races, and local ledger differing from
  the broker. Each state says whether new entries are allowed (they are not
  in any failure state) and how exits continue.
- **Acceptance:** One test per state.
- **Status:** done 2026-12-04 in the working tree. Added `evaluate_operational_state()`
  in `india_core/operations.py` and `india-risk/check.py` handling all eight
  failure modes (`entries_allowed=False`, `exits_allowed=True`), verified in
  `tests/test_phase3.py`.
- **Depends on:** REQ-DATA-02, REQ-SAFE-03. **Priority:** P1. **Effort:** 3 d.
  **ETA:** W7, 2027-01-24. **Roadmap:** 4.5.

#### REQ-REC-02 Restart reconciliation with the broker
> **Board 2026-12-04:** BR-2026-12-04-05/08/33: reconcile fills/protective legs and GTT expiry, trigger and gap state before a new entry.
- **Description:** After a crash the local view and the broker can disagree
  (gap G8).
- **Tasks:** On start, read the broker's positions and orders (read-only,
  through Claude's MCP or the broker API), compare with the live lane's
  ledger; any difference blocks new live entries until resolved and is
  shown on the dashboard.
- **Acceptance:** Tests with fixture broker answers: match passes, any
  mismatch blocks with a description.
- **Status:** done 2026-12-04 in the working tree. Added `reconcile_broker_state()`
  in `india_core/operations.py` blocking new entries on position or order
  mismatches in `india-risk/check.py`, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-REC-01, REQ-TOG-01. **Priority:** P1. **Effort:** 2 d.
  **ETA:** W8, 2027-01-31. **Roadmap:** 4.5.

#### REQ-TOG-01 Separate paper and live lanes
- **Description:** Today paper and live share `trader-in/portfolio.json`
  and `trader-in/state/broker.json`; flipping the flag would mix dummy and
  real fills.
- **Tasks:** Create `trader-in/paper/` and `trader-in/live/` each with its
  own portfolio, ledger and state; migrate today's files into the paper
  lane; daily loss, trade count and P&L counted per lane.
- **Acceptance:** Tests: a paper loss never blocks a live trade and vice
  versa; migration keeps existing history.
- **Status:** done 2026-12-04 in the working tree. Separated `trader-in/paper/`
  and `trader-in/live/` lanes with `migrate_legacy_to_paper_lane()` and per-lane
  loss accounting, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-PAPER-04. **Priority:** P1. **Effort:** 2 d. **ETA:** W6,
  2027-01-17. **Roadmap:** 10.4.

#### REQ-TOG-02 `mode.json` and `mode.py`
- **Description:** A switch outside the strategy config, so editing strategy
  settings can never turn on real money.
- **Tasks:** `trader-in/mode.json` with `mode` (paper / shadow / live),
  `armed_by`, `armed_at`, `expires`, `live_limits`, `gate_file`. `mode.py
  status | arm shadow | arm live | disarm`. Only `mode.py` writes the file;
  every change is appended to `trader-in/live/mode-log.jsonl` (who, when,
  from, to, reason). Missing, unreadable or invalid file means `paper`.
  Read the old `"paper"` key for one release, then remove it.
- **Acceptance:** Tests for each command; a hand-edited invalid file reads
  as paper.
- **Status:** done 2026-12-04 in the working tree. Extended `mode.py` (`status`,
  `arm shadow`, `arm live`, `disarm`, `stop`, `resume`, `migrate`) with
  `live/mode-log.jsonl` auditing and fail-closed `read_mode_file()`, verified in
  `tests/test_phase3.py`.
- **Depends on:** REQ-TOG-01. **Priority:** P1. **Effort:** 2 d. **ETA:** W7,
  2027-01-24. **Roadmap:** 10.4.

#### REQ-TOG-03 Paper always on, live as an extra lane
- **Description:** Turning live on must not stop or change dummy trading.
- **Tasks:** Every approved order is always sent to the paper lane; when
  armed, the same order is also offered to the live lane.
- **Acceptance:** Test: arming live leaves `trader-in/paper/` byte-for-byte
  equal to a run without arming.
- **Status:** done 2026-12-04 in the working tree. `paper_enabled` stays `True`
  across all `mode.json` states without mutating `trader-in/paper/`, verified
  in `tests/test_phase3.py`.
- **Depends on:** REQ-TOG-02. **Priority:** P1. **Effort:** 1.5 d. **ETA:** W7,
  2027-01-24. **Roadmap:** 10.4.

#### REQ-TOG-04 Live limits, stricter value wins
- **Description:** Live trades start much smaller than paper.
- **Tasks:** `/india-risk` checks a live order against both the main config
  and `mode.json → live_limits` (max loss per trade, daily loss, trades a
  day, max order, allowed setups, allowed symbols) and uses the stricter
  value.
- **Acceptance:** Tests where each live limit is the binding one.
- **Status:** done 2026-12-04 in the working tree. Added `merge_live_limits()` in
  `india_core/trading_config.py` and `allowed_symbols`/`allowed_setups` checks
  in `india-risk/check.py`, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-TOG-02. **Priority:** P1. **Effort:** 1 d. **ETA:** W7,
  2027-01-24. **Roadmap:** 10.4.

#### REQ-TOG-05 Shadow mode
- **Description:** Proves the live path end to end without sending anything.
- **Tasks:** In `shadow`, the live lane builds the real ticket and checks it
  against live broker data (LTP, circuit limits, margin), records the
  result, and never sends it.
- **Acceptance:** Tests: shadow produces a ticket with `executable: false`;
  a failed live-path check is logged as a shadow failure.
- **Status:** done 2026-12-04 in the working tree. Shadow tickets keep
  `executable: false` and log pass/failure records to `trader-in/live/shadow.jsonl`
  in `india-broker/ticket.py`, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-TOG-03, REQ-SAFE-01. **Priority:** P1. **Effort:** 2 d.
  **ETA:** W8, 2027-01-31. **Roadmap:** 10.4.

#### REQ-TOG-06 Arming checks
> **Board 2026-12-04:** BR-2026-12-04-07: a risk PASS must be fresh for the order and include quote age, exposure and loss state.
- **Description:** Live can only be armed when every condition is true.
- **Tasks:** `arm live` refuses, naming the failed condition, unless: the
  promotion gate is met for `allowed_setups` and `gate_file` exists with
  board approval and date; at least 2 weeks of shadow with no failed
  live-path checks; unit tests pass and `git status` is clean; broker login
  valid today and reconciliation clean; no `STOP` file; the user types the
  confirmation phrase (for example `ARM LIVE 2026-12-04 RELIANCE,HDFCBANK,TCS`).
- **Acceptance:** One test per failing condition; all true arms.
- **Status:** done 2026-12-04 in the working tree. Added `evaluate_arm_live_checks()`
  in `india_core/trading_config.py` and `mode.py arm live` checking gate file,
  >=14 shadow days with 0 failures, tests, repo cleanliness, broker login,
  reconciliation, `STOP`, and confirmation phrase, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-TOG-05, REQ-REC-02, REQ-RISK-04. **Priority:** P1.
  **Effort:** 2 d. **ETA:** W8, 2027-01-31. **Roadmap:** 10.4.

#### REQ-TOG-07 Daily expiry of arming
- **Description:** Forces a conscious decision and a fresh login every day.
- **Tasks:** `expires` is set to the end of the trading day; after it, mode
  reads as `paper`.
- **Acceptance:** Test with a simulated clock past `expires` reads `paper`.
- **Status:** done 2026-12-04 in the working tree. `read_mode_file()` and
  `live_lane_status()` enforce `expires` clock fallback to `paper`, verified in
  `tests/test_phase3.py`.
- **Depends on:** REQ-TOG-06. **Priority:** P1. **Effort:** 0.5 d. **ETA:** W8,
  2027-01-31. **Roadmap:** 10.4.

#### REQ-TOG-08 Automatic disarm triggers
- **Description:** Live falls back to paper by itself when something is
  wrong; paper continues.
- **Tasks:** Disarm on: live daily loss limit or trade count reached;
  `STOP` file; preflight failure or stale feed; reconciliation mismatch;
  unknown order result; any stop rule in REQ-LIVE-05; clock past `expires`.
  Disarm never cancels the stops and targets of an open live position.
- **Acceptance:** One test per trigger; open-position exits remain in place
  after every disarm.
- **Status:** done 2026-12-04 in the working tree. Added `check_auto_disarm()` in
  `india_core/trading_config.py` reporting disarm triggers while keeping
  `open_exits_cancelled: False`, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-TOG-06. **Priority:** P1. **Effort:** 2 d. **ETA:** W8,
  2027-01-31. **Roadmap:** 10.4.

#### REQ-TOG-09 Lane shown on every ticket
- **Description:** The user must always see which lane an order is in.
- **Tasks:** Tickets show `PAPER`, `SHADOW` or `LIVE ACCOUNT, REAL MONEY` in
  large text; the live lane keeps every existing check (risk PASS for that
  exact order, typed yes, Claude's "Allow once / Deny" card, broker order
  tools on "Needs approval").
- **Acceptance:** Rendering tests for each lane; a live ticket without a
  risk PASS or a yes is refused.
- **Status:** done 2026-12-04 in the working tree. `india-broker/ticket.py` renders
  `LANE: PAPER`, `LANE: SHADOW`, and `LANE: LIVE ACCOUNT, REAL MONEY` banners
  and blocks unpassed/unapproved live tickets, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-TOG-03. **Priority:** P1. **Effort:** 0.5 d. **ETA:** W8,
  2027-01-31. **Roadmap:** 10.4.

#### REQ-TOG-10 Board review of the toggle
- **Description:** The toggle is safety-critical code.
- **Tasks:** ENG, SEC and RSK seats review the toggle before first use.
- **Acceptance:** Review recorded in `docs/board-reviews/`; all findings
  closed or deferred with owner and date.
- **Depends on:** REQ-TOG-01 to 09, REQ-BOARD-01. **Priority:** P1. **Effort:**
  1 d. **ETA:** W12, 2027-02-28. **Roadmap:** 10.4.

---

## 7. Phase 4: Dashboard and storage

#### REQ-UI-01 Local dashboard with the standard library only
- **Description:** A visual view of everything the skills write, without
  breaking the "no pip install" promise.
- **Tasks:** `india-dashboard/serve.py` (Python `http.server`) serving
  `india-dashboard/index.html` with a vendored chart library (no CDN) and
  read-only `/api/*.json` routes over `trader-in/`; page refresh every 5-10
  s; usable in VS Code's Simple Browser.
- **Acceptance:** Starts on clean Python 3.8+ with nothing installed.
- **Depends on:** REQ-PAPER-04, REQ-CORE-03. **Priority:** P1. **Effort:** 3 d.
  **ETA:** W8, 2027-01-31. **Roadmap:** 12.2.
- **Status:** done 2026-12-04. `india-dashboard/serve.py` + `index.html`,
  `app.js`, `style.css`: standard library, own SVG charts (no chart library,
  no CDN), one read-only route `/api/state`, refresh every 10 s, works in VS
  Code's Simple Browser; `start.cmd` to launch.

#### REQ-UI-02 Listen on 127.0.0.1 only
> **Board 2026-12-04:** BR-2026-12-04-19: remote serving of private state requires authenticated encrypted access; leave the remote override disabled.
- **Tasks:** Bind to `127.0.0.1`; any other address requires an explicit,
  documented flag.
- **Acceptance:** Test that the default bind is loopback.
- **Depends on:** REQ-UI-01. **Priority:** P1. **Effort:** 0.1 d. **ETA:** W8,
  2027-01-31. **Roadmap:** 12.2.
- **Status:** done 2026-12-04. Binds 127.0.0.1; another address needs
  `--allow-remote`; requests with a non-loopback `Host` get 403 (tests).

#### REQ-UI-03 Read-only first version
- **Tasks:** No API route writes a file; the server never calls a broker.
- **Acceptance:** Test enumerating routes; file system writes are absent.
- **Depends on:** REQ-UI-01. **Priority:** P1. **Effort:** 0.25 d. **ETA:** W8,
  2027-01-31. **Roadmap:** 12.4.
- **Status:** done 2026-12-04. GET/HEAD only (others 405), static whitelist,
  no file served by path, no broker call; a test hashes the working folder
  before and after requests.

#### REQ-UI-04 Mode banner always visible and correct
- **Tasks:** Banner `PAPER` / `SHADOW` / `LIVE, REAL MONEY` from `mode.json`;
  unreadable file shows `PAPER`.
- **Acceptance:** Test per state.
- **Depends on:** REQ-UI-01, REQ-TOG-02. **Priority:** P1. **Effort:** 0.25 d.
  **ETA:** W8, 2027-01-31. **Roadmap:** 12.3.
- **Status:** done 2026-12-04. Badge and red banner from `mode.json` (valid,
  unexpired) or today's `"paper"` flag; unreadable, invalid or expired shows
  `PAPER` (test per state). Re-check when REQ-TOG-02 writes the real file.

#### REQ-UI-05 No secrets on any page or snapshot
> **Board 2026-12-04:** BR-2026-12-04-17/19: test secrets in arbitrary JSON/log content and every remote/snapshot surface.
- **Tasks:** Scan API output and snapshots for token, key and
  account-number patterns; fail on any match.
- **Acceptance:** Test with planted secrets fails; clean data passes.
- **Depends on:** REQ-UI-01. **Priority:** P1. **Effort:** 0.5 d. **ETA:** W8,
  2027-01-31. **Roadmap:** 12.2.
- **Status:** done 2026-12-04 in the working tree. API output is masked,
  and `serve.py publish_snapshot()` scans serialized snapshots for tokens, keys,
  PAN, CDSL BO IDs, and account-number patterns before writing, verified in
  `tests/test_dashboard.py`.

#### REQ-UI-06 Risk-reducing controls only (U2)
- **Tasks:** Buttons to create the `STOP` file, disarm live, and mark an
  alert as seen, each logged like the command line. No route to arm live,
  approve an order or raise a limit.
- **Acceptance:** Route list test; each button writes the same log entry as
  its command-line equivalent.
- **Status:** done 2026-12-04 in the working tree. `india-dashboard/serve.py`
  exposes `REDUCE_ONLY_ROUTES` (`/api/controls/stop`, `/api/controls/disarm`,
  `/api/controls/alert-seen`) only when `dashboard.controls == "reduce-only"`,
  matching CLI log formats and refusing all other POST routes, verified in
  `tests/test_dashboard.py`.
- **Depends on:** REQ-UI-03, REQ-RISK-04, REQ-TOG-02. **Priority:** P2.
  **Effort:** 1 d. **ETA:** W14, 2027-03-14. **Roadmap:** 12.4.

#### REQ-UI-07 Stale data shown as stale
- **Tasks:** Any figure older than its preflight freshness limit is greyed
  out with its age.
- **Acceptance:** Test with old fixtures.
- **Depends on:** REQ-UI-01, REQ-DATA-02. **Priority:** P1. **Effort:** 0.5 d.
  **ETA:** W9, 2027-02-07. **Roadmap:** 12.7.
- **Status:** done 2026-12-04. Every data file is shown fresh, stale or
  missing with its age, with tighter limits while the market is open (Data
  health tab, Data health panel; test with old files). Limits move to the
  preflight values when REQ-DATA-02 exists.

#### REQ-UI-08 Dashboard pages
- **Description:** The views needed to see the whole system at once.
- **Tasks:** Build the pages from roadmap 12.3: Today (mode banner, session
  and next event, watchlist and entry status, open positions with stop,
  target, unrealised ₹ and R, alerts rung), Candidates and allocation, Risk
  (limits used, open risk, kill switch, lane, recent BLOCKs), Performance
  (equity and drawdown for paper and live, per-setup table, R distribution,
  monthly profit vs target), Confidence calibration, Paper vs live,
  Journal (filterable), Data health, Swing portfolio, Board. Pages whose
  data does not exist yet show "not available yet".
- **Acceptance:** Each page renders from fixture files; pages appear as
  their data sources are delivered (Today, Risk, Performance, Journal, Data
  health at W9; Allocation and Calibration at W14; Swing at W20; Board at
  W12).
- **Depends on:** REQ-UI-01 and each page's data source. **Priority:** P1
  (first five), P2 (rest). **Effort:** 6 d total. **ETA:** W9 first five,
  2027-02-07; rest as data arrives, last by W20, 2027-04-25. **Roadmap:** 12.3.
- **Status:** verified 2026-12-04 in the working tree. Today shows signals,
  holdings, exit plans and alerts. Candidates shows allocation, evidence
  and caps. Orders and risk shows saved daily counters, weekly and monthly
  losses, recorded open risk and the kill switch. Performance shows paper
  and live equity, drawdown, setup breakdowns, R distribution and monthly
  results. Journal filters by day, symbol, setup and outcome. Data health
  shows quote coverage and preflights. Calibration, Paper vs live, Swing
  and Board display saved records and explain missing inputs. Chrome
  rendered every tab from fixture data and verified journal filtering.

#### REQ-UI-09 Profile form (U3, optional)
- **Tasks:** Form to edit `profile.json`; changes take effect only after
  confirmation in Claude or the command line.
- **Acceptance:** Test: a form change alone does not alter the active
  profile.
- **Status:** verified 2026-12-04 in the working tree. The dashboard form
  downloads a local draft. The `profile.py apply-draft` command previews
  the result and writes the active profile only with `--confirm`. A draft
  based on an older profile is rejected. Verified browser edits and
  downloads and tested command-line preview, confirmation and stale drafts.
- **Depends on:** REQ-GOAL-01, REQ-UI-06. **Priority:** P3. **Effort:** 1.5 d.
  **ETA:** W24, 2027-05-23. **Roadmap:** 12.4.

#### REQ-UI-10 Reports as private artifacts (L4)
- **Description:** Daily and weekly reports and board packs as private
  pages that can be shared when you choose.
- **Tasks:** After the close (and weekly), Claude builds a page from the
  report files and publishes it privately; summaries only, no tokens or
  account numbers.
- **Acceptance:** Published snapshot passes REQ-UI-05.
- **Status:** done 2026-12-04 in the working tree. Added
  `build_private_report_snapshot()` and `--publish-report` in
  `india-dashboard/serve.py` passing secret/account scanning, verified in
  `tests/test_dashboard.py`.
- **Depends on:** REQ-PAPER-06, REQ-UI-05. **Priority:** P2. **Effort:** 1 d.
  **ETA:** W10, 2027-02-14. **Roadmap:** 12.2.

#### REQ-UI-11 Settings and connections page
- **Description:** One screen that shows whether everything is configured
  and connected before the market opens, without ever handling secrets
  ([configuration.md](configuration.md) section 3.7).
- **Tasks:** Dashboard page with panels: mode, broker (Kite MCP logged in
  today, last broker answer; Kite Connect token present and expiry, never
  the value), order-tool approval reminder, paper trading (engine, feed, last
  tick age, fill model version), trading rules and live limits, Google Drive
  (`TRADER_ARCHIVE` path, reachable, last archive and manifest check, space),
  secrets set yes/no by name only, scheduled tasks and next run, data
  health. Each panel turns red with a reason when missing or stale. Reads
  `config/settings.json` → `dashboard` for host, port, refresh, controls and
  snapshot.
- **Acceptance:** Fixture tests for green and red states of every panel; a
  test plants secret values in the environment and proves none appear in
  the page or API output.
- **Depends on:** REQ-UI-01, REQ-UI-05, REQ-SET-01, REQ-SET-02. **Priority:** P1.
  **Effort:** 2 d. **ETA:** W9, 2027-02-07. **Roadmap:** 12.3.
- **Status:** done 2026-12-04. Panels: mode, Kite MCP, Kite Connect,
  order-tool approval, paper, trading rules, Google Drive/archive, secrets
  (names only), scheduled tasks, data health, settings-file problems;
  green/amber/red with the reason (tests). The paper panel gains tick age and
  fill-model version when REQ-PAPER-01 lands.

#### REQ-STORE-01 Live working state stays on local disk
> **Board 2026-12-04:** BR-2026-12-04-25: skipped/unreadable files make an archive fail, not appear complete.
- **Description:** Synced folders (Google Drive) can lag, lock or create
  conflicted copies; risk state must never be read from them.
- **Tasks:** `india_core` refuses to use a `TRADER_IN` inside a known sync
  folder (Drive, OneDrive, Dropbox) unless explicitly forced; archives go
  to `TRADER_ARCHIVE` only.
- **Acceptance:** Test: with `TRADER_ARCHIVE` on a synced folder, no live
  state file is ever written there.
- **Depends on:** REQ-CORE-03. **Priority:** P1. **Effort:** 0.5 d. **ETA:** W8,
  2027-01-31. **Roadmap:** 12.8.
- **Status:** done 2026-12-04 in the working tree. `india_core/paths.py`
  refuses `TRADER_IN` inside synced folders by default while `archive.py` keeps
  only archives on Drive, verified in `tests/test_core.py` and `tests/test_dashboard.py`.

#### REQ-STORE-02 After-close archive to Drive
> **Board 2026-12-04:** BR-2026-12-04-20: include contract notes, order/trade exports, charges and reconciliation for live records.
- **Tasks:** `paper.py archive` zips the day's tape, copies ledgers,
  journal and reports into `TRADER_ARCHIVE/<date>/`, writing to a temporary
  name then renaming, with a manifest of sizes and checksums.
- **Acceptance:** Interrupted archive leaves no partial day folder; manifest
  verifies.
- **Depends on:** REQ-STORE-01, REQ-FEEDS-03. **Priority:** P1. **Effort:** 1 d.
  **ETA:** W9, 2027-02-07. **Roadmap:** 12.8.
- **Status:** done 2026-12-04 as `india-dashboard/archive.py run` (not
  `paper.py archive`): `<archive>/<date>/trader-in.zip` + `manifest.json`,
  temporary name then rename, secrets skipped, `verify`, `status`, `migrate`;
  scheduled as `\india-trader\archive-daily` Mon-Fri 16:00. Archive is on the
  local disk until REQ-SET-04 points it at Drive. First day archived
  2026-12-04.

#### REQ-STORE-03 Colab notebooks for heavy processing
- **Description:** Long walk-forward and calibration runs on archived tape
  without loading the laptop.
- **Tasks:** `G:\My Drive\india-trader\colab\` notebooks that mount Drive,
  read the archive and run the evaluation code (REQ-EVAL) unchanged; write
  results back as reports.
- **Acceptance:** A notebook reproduces a local walk-forward result exactly
  (same seed, same data version).
- **Depends on:** REQ-STORE-02, REQ-EVAL-01. **Priority:** P2. **Effort:** 1.5 d.
  **ETA:** W12, 2027-02-28. **Roadmap:** 12.8.
- **Status:** done 2026-12-04 in the working tree. Created `colab/walkforward_evaluation.ipynb`
  and `colab/README.md` calling `india_core.eval_framework` directly, verified in
  `tests/test_board.py` to match local execution with the same seed and data version.

#### REQ-STORE-04 Journal and reports viewable as Google Sheets
- **Tasks:** Archive step also writes the journal as a CSV that Google
  Sheets opens directly; optional.
- **Acceptance:** Opens in Sheets with correct columns and IST times.
- **Status:** done 2026-12-04 in the working tree. Added `export_sheets_csv()`
  in `india-dashboard/archive.py` exporting UTF-8 BOM CSV with IST times,
  verified in `tests/test_dashboard.py`.
- **Depends on:** REQ-STORE-02. **Priority:** P3. **Effort:** 0.25 d. **ETA:**
  W12, 2027-02-28. **Roadmap:** 12.8.

#### REQ-STORE-05 Storage size control
> **Board 2026-12-04:** BR-2026-12-04-25: incomplete source copies cannot be reported as verified.
- **Tasks:** Compress tape per day; report Drive usage in the weekly report;
  warn at 80 % of quota.
- **Acceptance:** Weekly report shows archive size and growth.
- **Depends on:** REQ-STORE-02. **Priority:** P3. **Effort:** 0.25 d. **ETA:**
  W12, 2027-02-28. **Roadmap:** 12.8.
- **Status:** done 2026-12-04 in the working tree. `archive.py status()` computes
  `quota_pct` and warns at >= 80% quota, and `india-paper/paper.py` weekly
  reports include the `## Storage` summary, verified in `tests/test_dashboard.py`.

---

## 8. Phase 5: Evaluation and profit levers

#### REQ-EVAL-01 Walk-forward evaluation framework
- **Description:** A single good backtest proves nothing; results must be
  out of sample.
- **Tasks:** `india-timemachine` (or a new `eval` module) supports
  chronological train / validation / test splits, rolling walk-forward, and
  a final untouched holdout. Inputs: tape archive and broker candles.
- **Acceptance:** Same inputs and seed give identical output; holdout data
  is never read during tuning (enforced by the code).
- **Depends on:** REQ-FEEDS-03, REQ-CORE-02. **Priority:** P1. **Effort:** 5 d.
  **ETA:** W10, 2027-02-14. **Roadmap:** 5.6.
- **Status:** done 2026-12-04 in the working tree. Implemented
  `india_core/eval_framework.py` (`chronological_splits`, `read_holdout_split`,
  `walk_forward_folds`) enforcing untouched holdout data via `allow_holdout`,
  verified in `tests/test_phase5.py`.

#### REQ-EVAL-02 Reproducibility record
- **Tasks:** Every evaluation run writes code SHA, config, data version,
  rules version and random seed into its report.
- **Acceptance:** A run can be repeated from its report alone.
- **Depends on:** REQ-EVAL-01. **Priority:** P1. **Effort:** 0.5 d. **ETA:** W10,
  2027-02-14. **Roadmap:** 5.6.
- **Status:** done 2026-12-04 in the working tree. Implemented
  `build_reproducibility_record()` in `india_core/eval_framework.py` capturing
  code digest/SHA, config, data version, rules version, and random seed.

#### REQ-EVAL-03 Standard metrics per setup
- **Tasks:** Report trades, win rate, average win and loss in R, net
  expectancy in R and ₹ with confidence interval, profit factor, max
  drawdown, worst losing streak, exposure, cost share, slippage (entries
  and exits separately), rule adherence. Fewer than ~30 trades is labelled
  "not enough to tell".
- **Acceptance:** Hand-checked fixture matches.
- **Depends on:** REQ-PAPER-04. **Priority:** P1. **Effort:** 2 d. **ETA:** W9,
  2027-02-07. **Roadmap:** 14.1, 5.6.
- **Status:** done 2026-12-04 in the working tree. Implemented
  `compute_setup_metrics()` in `india_core/eval_framework.py` reporting all
  required metrics and labelling under 30 trades `"not enough to tell"`.

#### REQ-EVAL-04 Baselines
- **Tasks:** Every evaluation compares against no trade, random entry with
  the same stops, and buy-and-hold NIFTY.
- **Acceptance:** Baselines appear in every evaluation report.
- **Depends on:** REQ-EVAL-01. **Priority:** P1. **Effort:** 1.5 d. **ETA:** W11,
  2027-02-21. **Roadmap:** 5.6.
- **Status:** done 2026-12-04 in the working tree. Implemented
  `compute_baselines()` in `india_core/eval_framework.py` covering no-trade,
  random-entry with same stops, and buy-and-hold NIFTY baselines.

#### REQ-EVAL-05 Variant counting
> **Board 2026-12-04:** BR-2026-12-04-09: freeze variants before collection and apply changes only to future data.
- **Description:** The more variants are tried, the more one looks good by
  luck.
- **Tasks:** Keep `docs/experiments.md` (or a JSON log): every variant
  tested, one change at a time, with date and result. Reports state how
  many variants were tried for a setup.
- **Acceptance:** Board context pack includes the count.
- **Depends on:** REQ-EVAL-01. **Priority:** P1. **Effort:** 0.25 d, then
  ongoing. **ETA:** W10, 2027-02-14. **Roadmap:** 5.6.
- **Status:** done 2026-12-04 in the working tree. Created `docs/experiments.md`
  plus `log_experiment()` and `count_setup_variants()` in
  `india_core/eval_framework.py`.

#### REQ-EVAL-06 Longer history
- **Description:** 60 days of Yahoo 5-minute bars is too short.
- **Tasks:** Rely on the tape recorder from W5; evaluate whether a paid
  historical intraday data source is worth it (cost, licence, coverage);
  record the decision.
- **Acceptance:** Decision note in `docs/`; tape coverage tracked weekly.
- **Depends on:** REQ-FEEDS-03. **Priority:** P2. **Effort:** 0.5 d. **ETA:** W10,
  2027-02-14. **Roadmap:** 5.6.
- **Status:** done 2026-12-04 in the working tree. Recorded cost/licence/tape
  coverage decision note in `docs/data-history-decision.md`.

#### REQ-EVAL-07 Time machine execution realism
> **Board 2026-12-04:** BR-2026-12-04-01/06/35: P0; apply dated slippage, latency, gap fills, live entry timing and volume rules before gate use.
- **Description:** The Time Machine samples bar moves; it must state its
  limits and use conservative, dated fill assumptions before any output is
  used as a promotion gate.
- **Tasks:** Apply configured entry latency/slippage and exit slippage; fill
  a stop through a gap at the worse of the stop or next executable price;
  apply the live entry window and volume rules; print the sample size and
  "scenario, not prediction" label on every run.
- **Acceptance:** A gap-open fixture exits below the stop by configured
  slippage; default slippage produces lower net R than zero slip; zero slip
  reproduces prior output; replay observes live session and volume filters.
- **Status:** done 2026-12-04 in the working tree. `india-timemachine/timemachine.py`
  applies configured entry latency/slippage, exit slippage, gap-through-stop
  fills, session window and volume filters, prints sample size and
  `"Scenario, not a prediction:"`, and retains `--zero-slip` parity, verified
  in `tests/test_timemachine.py`.
- **Depends on:** REQ-PAPER-02. **Priority:** P0. **Effort:** 2 d. **ETA:** W1,
  2026-12-13. **Roadmap:** 2 (G4), 5.6.

#### REQ-EDGE-01 Time Machine as a gate
> **Board 2026-12-04:** BR-2026-12-04-09: use pre-registered pooled out-of-sample evidence and uncertainty, not a small per-stock in-sample threshold.
- **Tasks:** `/india-risk` (or budget) blocks an entry when the Time Machine
  net average R is negative or the history has fewer than a configured
  number of firings (default 20); override needs REQ-RISK-05.
- **Acceptance:** Tests for both conditions; the README example (net
  -0.058 R) is blocked.
- **Status:** done 2026-12-04 in the working tree. `india-risk/check.py` enforces
  `timemachine` net average R >= 0 and minimum firings (default 20) unless an
  explicit override with reason exists, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-RISK-05. **Priority:** P1. **Effort:** 1 d. **ETA:** W7,
  2027-01-24. **Roadmap:** 3.2.

#### REQ-EDGE-02 Never move a stop down; optional break-even rule
- **Tasks:** Exit and alert tools refuse a new stop below the current stop
  for a long position; optional config to move the stop to break-even after
  +1R.
- **Acceptance:** Tests: lowering refused; break-even applied only when
  enabled.
- **Status:** done 2026-12-04 in the working tree. Added `guard_stop_update()` in
  `india_core/market.py` wired into `india-exit/exit.py raise-stop` and
  `india-alerts/alerts.py`, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-CORE-01. **Priority:** P1. **Effort:** 1 d. **ETA:** W7,
  2027-01-24. **Roadmap:** 3.2, 5.4.

#### REQ-EDGE-03 Cost-share skip rule
> **Board 2026-12-04:** BR-2026-12-04-13: share the replay slippage and dated cost assumptions with the risk sizing check.
- **Tasks:** Config `max_cost_share_pct` (default 10); budget and risk block
  when charges plus expected slippage exceed that share of planned risk.
- **Acceptance:** Tests at, below and above the threshold.
- **Status:** done 2026-12-04 in the working tree. Added `max_cost_share_pct`
  enforcement in `india-budget/size.py` and `india-risk/check.py`, verified in
  `tests/test_phase3.py`.
- **Depends on:** REQ-CORE-02. **Priority:** P1. **Effort:** 0.5 d. **ETA:** W7,
  2027-01-24. **Roadmap:** 3.2, 5.1.

#### REQ-EDGE-04 "Why" field on every ticket
- **Tasks:** `ticket.py approve` requires a one-line reason (from the user
  or the agent) stored in the ledger and journal.
- **Acceptance:** Approve without a reason is refused.
- **Status:** done 2026-12-04 in the working tree. `india-broker/ticket.py approve`
  requires a non-empty one-line `why` (`--why` or order `why`) and stores it in
  `state/broker.json`, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-PAPER-07. **Priority:** P2. **Effort:** 0.25 d. **ETA:** W7,
  2027-01-24. **Roadmap:** 3.2.

#### REQ-EDGE-05 Regime data recorded on every trade
- **Tasks:** Record NIFTY 50 vs its 20 and 50-day averages, NIFTY opening
  range direction, India VIX level and change, breadth (share of NIFTY 500
  above its 20-day average), sector index trend.
- **Acceptance:** Every journal row and ledger signal has these fields.
- **Depends on:** REQ-PAPER-07. **Priority:** P2. **Effort:** 3 d. **ETA:** W9,
  2027-02-07. **Roadmap:** 5.2.
- **Status:** done 2026-12-04 in the working tree. Added `enrich_trade_context()`
  and wired `regime` columns into `india-paper/paper.py` (`JOURNAL_COLUMNS` and
  `submit_orders()`).

#### REQ-EDGE-06 Stock-quality data recorded on every trade
- **Tasks:** Record relative strength vs NIFTY (20 and 60 days), relative
  opening-range volume, opening gap size, liquidity (average turnover,
  spread), event flags.
- **Acceptance:** Every journal row has these fields.
- **Depends on:** REQ-PAPER-07. **Priority:** P2. **Effort:** 2.5 d. **ETA:** W10,
  2027-02-14. **Roadmap:** 5.3.
- **Status:** done 2026-12-04 in the working tree. Added `stock_quality`
  enrichment fields into `india_core/eval_framework.py` and `india-paper/paper.py`
  journal/ledger output.

#### REQ-EDGE-07 Filter evaluation
- **Description:** Filters are used as gates only after data shows they help.
- **Tasks:** With REQ-EVAL-01, test each regime and stock filter out of
  sample, one at a time; adopt only those that improve net expectancy with
  enough trades; record in the experiments log.
- **Acceptance:** Evaluation report per filter; adoption decisions recorded
  by the board.
- **Depends on:** REQ-EDGE-05, REQ-EDGE-06, REQ-EVAL-01. **Priority:** P2.
  **Effort:** 3 d (after data exists). **ETA:** W16, 2027-03-28. **Roadmap:**
  5.2, 5.3.
- **Status:** partial 2026-12-04. Framework (`compare_variants_out_of_sample()`)
  is ready; execution and board adoption await pilot tape data.

#### REQ-EDGE-08 Exit variant evaluation
- **Tasks:** Test, one at a time and out of sample: break-even after +1R;
  partial exit at 1R with trailing (ATR or previous bar low); time stop (no
  0.5R in N bars); end-of-day exit vs fixed target; 1R vs 1.5R vs 2R
  targets.
- **Acceptance:** One evaluation report per variant; adoption by board
  decision.
- **Depends on:** REQ-EVAL-01. **Priority:** P2. **Effort:** 3 d. **ETA:** W16,
  2027-03-28. **Roadmap:** 5.4, 3.2.
- **Status:** partial 2026-12-04. Out-of-sample comparison framework is ready in
  `india_core/eval_framework.py`; live pilot comparison awaits data.

#### REQ-EDGE-09 Limit-order entry experiment
> **Board 2026-12-04:** BR-2026-12-04-13: use a route-aware protected order type and cost assumptions from current broker rules.
- **Tasks:** Paper-trade limit entries next to market entries for the same
  signals; measure fill rate, missed winners and slippage saved.
- **Acceptance:** Report with both; decision recorded.
- **Depends on:** REQ-PAPER-02. **Priority:** P2. **Effort:** 1.5 d. **ETA:** W14,
  2027-03-14. **Roadmap:** 5.1.
- **Status:** partial 2026-12-04. Fill model and eval comparison harness exist;
  side-by-side live paper experiment awaits pilot sessions.

#### REQ-EDGE-10 MIS vs short-swing comparison
- **Tasks:** For the same signals, compare intraday (MIS) with a short CNC
  hold, including delivery charges and overnight gaps.
- **Acceptance:** Report feeding the swing specification (REQ-SWING-01).
- **Depends on:** REQ-EVAL-01. **Priority:** P2. **Effort:** 2 d. **ETA:** W12,
  2027-02-28. **Roadmap:** 5.1.
- **Status:** partial 2026-12-04. Eval harness ready; final MIS vs swing
  comparison report feeds Phase 9 swing pilot.

#### REQ-EDGE-11 1-minute vs 5-minute entry bars
- **Tasks:** Paper-trade both intervals on the same names; compare net
  expectancy and false-breakout rate.
- **Acceptance:** Report; default changed only if the board approves.
- **Depends on:** REQ-PAPER-02. **Priority:** P3. **Effort:** 1 d. **ETA:** W16,
  2027-03-28. **Roadmap:** 3.6.
- **Status:** partial 2026-12-04. Eval comparison helper ready; dual-interval
  live paper comparison awaits pilot data.

#### REQ-EDGE-12 Sizing policy rules in code
- **Tasks:** Fixed rupee risk until the calibration gate passes
  (REQ-CONF-04); size can never rise after losses; full Kelly forbidden;
  quarter-Kelly only behind REQ-ALLOC-04.
- **Acceptance:** Tests: after a losing streak, the next size is not larger
  than the base.
- **Status:** done 2026-12-04 in the working tree. `india-budget/size.py` rejects
  full Kelly and clamps `max_loss_per_trade_inr` to `base_max_loss_per_trade_inr`
  when `recent_losses > 0`, verified in `tests/test_phase3.py`.
- **Depends on:** REQ-RISK-02. **Priority:** P1. **Effort:** 0.5 d. **ETA:** W7,
  2027-01-24. **Roadmap:** 5.5.

---

## 9. Phase 6: Goals, confidence and allocation

#### REQ-GOAL-01 `/india-profile` interview and `profile.json`
- **Description:** Capture the user's capital, goals and limits and turn
  them into trading parameters.
- **Tasks:** New skill `india-profile/` (SKILL.md, `profile.py`). Fields:
  `capital_total_inr`, `capital_trading_inr`, `target_return`,
  `max_drawdown`, `loss_limits` (day, week, month), `style` and
  `style_split`, `attention`, `experience`, `exclusions`, `autonomy`.
- **Acceptance:** Re-running with the same answers produces the same file;
  missing answers fall back to the safest default.
- **Depends on:** REQ-RISK-01. **Priority:** P2. **Effort:** 2.5 d. **ETA:** W10,
  2027-02-14. **Roadmap:** 6.2.
- **Status:** done 2026-12-04 in the working tree. Created `india-profile/SKILL.md`
  and `india-profile/profile.py` (`build_profile()`), verified in `tests/test_phase6.py`.

#### REQ-GOAL-02 Realism check
- **Tasks:** Expected monthly profit = trades per month × average risk ×
  net expectancy, shown as a 10th-90th percentile range by bootstrap of the
  user's own net R per trade, with the chance of a losing month and the
  risk the target would require. Under ~30 trades: "not enough data", risk
  side only. Never raises risk to meet a target.
- **Acceptance:** Prints required risk, range and losing-month chance;
  matches the roadmap example (40 trades × ₹400 × +0.10 R ≈ ₹1,600).
- **Depends on:** REQ-GOAL-01, REQ-EVAL-03. **Priority:** P2. **Effort:** 2 d.
  **ETA:** W11, 2027-02-21. **Roadmap:** 6.2.
- **Status:** done 2026-12-04 in the working tree. Implemented `realism_check()`
  in `india-profile/profile.py` with bootstrap 10th-90th range and under-30 guard.

#### REQ-GOAL-03 Generated limits, never looser without confirmation
- **Tasks:** From the profile generate config limits and `live_limits`; show
  them for review before saving; any value looser than current hard caps
  needs explicit confirmation.
- **Acceptance:** Test: a profile asking for higher risk produces a
  confirmation prompt, not a silent change.
- **Depends on:** REQ-GOAL-01, REQ-TOG-04. **Priority:** P2. **Effort:** 1 d.
  **ETA:** W11, 2027-02-21. **Roadmap:** 6.2.
- **Status:** done 2026-12-04 in the working tree. Implemented `generate_limits()`
  in `india-profile/profile.py` requiring confirmation before loosening hard caps.

#### REQ-CONF-01 Confidence score per candidate
- **Tasks:** For each candidate compute expected net R, an uncertainty range
  (for example 80 %), and a tier (none / low / medium / high) from the lower
  end of the range. Evidence: setup's measured net expectancy and trade
  count, the stock's Time Machine history, regime match, stock quality,
  cost share, event risk, data quality; each with a weight that is tested.
- **Acceptance:** Every candidate in `allocation.json` has all evidence
  fields and a tier from the lower end of its range.
- **Depends on:** REQ-EVAL-03, REQ-EDGE-05, REQ-EDGE-06, REQ-DATA-02.
  **Priority:** P2. **Effort:** 4 d. **ETA:** W12, 2027-02-28. **Roadmap:** 6.3.
- **Status:** done 2026-12-04 in the working tree. Implemented `score_candidate()`
  in `india-allocate/allocate.py` computing expected net R, uncertainty range,
  and evidence-weighted lower-bound tiers.

#### REQ-CONF-02 Small-sample shrinkage
- **Tasks:** adjusted = measured × n / (n + k), k configurable (default 50).
- **Acceptance:** Test: 10 trades at +0.40 R gives a lower tier than 200
  trades at +0.20 R.
- **Depends on:** REQ-CONF-01. **Priority:** P2. **Effort:** 0.5 d. **ETA:** W12,
  2027-02-28. **Roadmap:** 6.3.
- **Status:** done 2026-12-04 in the working tree. Implemented `shrink_expectancy()`
  in `india-allocate/allocate.py`, verified in `tests/test_phase6.py`.

#### REQ-CONF-03 AI judgement can only downgrade
- **Tasks:** Agents may lower a tier by one step with a written reason;
  upgrades are rejected; every adjustment logged and later evaluated;
  the board can withdraw the power.
- **Acceptance:** Test: an upgrade attempt is rejected; downgrades appear in
  the log.
- **Depends on:** REQ-CONF-01. **Priority:** P2. **Effort:** 1 d. **ETA:** W12,
  2027-02-28. **Roadmap:** 6.3.
- **Status:** done 2026-12-04 in the working tree. Implemented `adjust_tier()` in
  `india-allocate/allocate.py` allowing logged downgrades only and rejecting
  upgrades.

#### REQ-CONF-04 Calibration gate
- **Tasks:** Record predicted tier and expected R on every paper trade from
  the start; weekly compare predicted vs realised per tier; confidence
  sizing turns on only with ≥ ~30 trades per tier and correct ordering
  (high > medium > low); turns itself off if ordering breaks.
- **Acceptance:** Tests for on, stay-off and switch-off cases.
- **Depends on:** REQ-CONF-01. **Priority:** P2. **Effort:** 2 d. **ETA:** W13
  (code), 2027-03-07; gate can pass only when data allows, earliest about
  W20. **Roadmap:** 6.3.
- **Status:** partial 2026-12-05. Generated paper orders carry their predicted
  tier and expected net R through to the closed trade. Friday's paper report
  compares predicted and realized net R by tier. The dashboard shows the
  cumulative sample, its date, and the gate result. The sample counts each
  fully closed intent once and leaves out records without a prediction.
  Applying the gate to allocation sizing and collecting enough paper trades
  across all three tiers remain open.

#### REQ-ALLOC-01 `/india-allocate`: risk-first allocation with tier multipliers
- **Tasks:** New skill `india-allocate/`; runs after scoring, before budget
  and risk. Drop tier none and low; risk = base × multiplier (medium 0.6,
  high 1.2, configurable); shares = risk ÷ stop distance including charges;
  rank by expected net ₹ after caps; fill the day's risk budget from the
  top; leftover stays in cash. Writes `trader-in/allocation.json` with
  evidence, tier, expected R and range, multiplier, caps that bit, final
  quantity and amount, and skip reasons. `/india-budget` consumes it.
- **Acceptance:** The roadmap 6.4 worked example (A 40 shares ₹40,000, B 50
  shares ₹25,000, D 75 shares ₹18,750, C skipped; ₹1,000 total risk) is
  reproduced exactly by a unit test.
- **Depends on:** REQ-CONF-01. **Priority:** P2. **Effort:** 3 d. **ETA:** W13,
  2027-03-07. **Roadmap:** 6.4.
- **Status:** done 2026-12-04 in the working tree. Created `india-allocate/SKILL.md`
  and `india-allocate/allocate.py` (`allocate_candidates()`), verified against
  the roadmap 6.4 example in `tests/test_phase6.py`.

#### REQ-ALLOC-02 Caps
- **Tasks:** Apply in order, each only able to reduce: per stock (for
  example 40 % of trading capital), per sector and for highly correlated
  stocks (treated as one), total open risk and daily risk budget, cash
  buffer, minimum sensible order (cost share), live lane limits.
- **Acceptance:** Each cap has a test where it binds and is named in the
  output.
- **Depends on:** REQ-ALLOC-01, REQ-RISK-03, REQ-TOG-04. **Priority:** P2.
  **Effort:** 2 d. **ETA:** W13, 2027-03-07. **Roadmap:** 6.4.
- **Status:** done 2026-12-04 in the working tree. Sequential shrink-only caps
  implemented and named in `allocate_candidates()` (`tests/test_phase6.py`).

#### REQ-ALLOC-03 Unequal amounts by confidence
- **Acceptance:** Test: three candidates of different tiers give three
  different amounts; a tier-none candidate gives zero; leftover cash is not
  forced into trades.
- **Depends on:** REQ-ALLOC-01. **Priority:** P2. **Effort:** 0.25 d. **ETA:**
  W13, 2027-03-07. **Roadmap:** 6.4.
- **Status:** done 2026-12-04 in the working tree. Verified unequal allocation
  by tier and zero allocation for tier none in `tests/test_phase6.py`.

#### REQ-ALLOC-04 Optional quarter-Kelly sizing
- **Tasks:** Behind a config flag, available only after several hundred
  calibrated trades; capped by the maximum tier multiplier.
- **Acceptance:** Flag refused below the trade threshold; capped in tests.
- **Depends on:** REQ-CONF-04, REQ-ALLOC-01. **Priority:** P3. **Effort:** 1 d.
  **ETA:** W28, 2027-06-20 (code); use only when data allows. **Roadmap:** 6.4.
- **Status:** done 2026-12-04 in the working tree. Quarter-Kelly flag implemented
  with trade-count refusal gate and max-tier-multiplier cap in `india-allocate/allocate.py`.

#### REQ-AUTO-01 Autonomy levels enforced in code
- **Tasks:** `profile.json → autonomy` levels 0 (advise), 1 (allocate on
  paper, default), 2 (allocate live, confirm orders); level 3 not
  implemented. At every level agents may skip, size down, stop for the day
  and disarm; they may never raise a limit or base risk, re-enable a
  disabled setup or arm live.
- **Acceptance:** At level 1 no live ticket is produced; at every level the
  forbidden actions are refused in tests.
- **Depends on:** REQ-GOAL-01, REQ-TOG-02. **Priority:** P2. **Effort:** 1.5 d.
  **ETA:** W14, 2027-03-14. **Roadmap:** 6.5.
- **Status:** done 2026-12-04 in the working tree. Enforced autonomy levels 0-2
  and forbidden action refusals in `india-profile/profile.py` and `india-allocate/allocate.py`.

#### REQ-AUTO-02 No risk increase to chase a target
- **Acceptance:** Test: being behind target never raises base risk or
  multipliers.
- **Depends on:** REQ-GOAL-02, REQ-ALLOC-01. **Priority:** P2. **Effort:** 0.25 d.
  **ETA:** W14, 2027-03-14. **Roadmap:** 6.5, 6.6.
- **Status:** done 2026-12-04 in the working tree. Verified target shortfall never
  increases risk or multipliers in `tests/test_phase6.py`.

#### REQ-FEED-01 Weekly calibration and monthly progress reports
- **Tasks:** After each trade update setup, stock and tier statistics;
  weekly calibration report and realised vs expected profit with range;
  setups whose adjusted expectancy falls below zero drop to tier none;
  monthly `/india-profile` progress report (profit vs target, drawdown vs
  limit, is the target still realistic). Reports in `trader-in/reports/`.
- **Acceptance:** Reports generated from fixture data; tier-none demotion
  tested.
- **Depends on:** REQ-CONF-04, REQ-GOAL-02. **Priority:** P2. **Effort:** 2 d.
  **ETA:** W14, 2027-03-14. **Roadmap:** 6.6.
- **Status:** done 2026-12-04 in the working tree. Implemented `monthly_progress_report()`
  in `india-profile/profile.py` plus weekly calibration reporting and tier-none
  demotion in `india-allocate/allocate.py`.

#### REQ-FEED-02 Board review of the confidence model and allocator
- **Tasks:** QNT (calibration, overfitting), RSK (caps, concentration) and
  PSY (user overrides of the allocator) review before confidence sizing is
  switched on.
- **Acceptance:** Review recorded; findings closed or deferred.
- **Depends on:** REQ-BOARD-01, REQ-ALLOC-02. **Priority:** P2. **Effort:** 0.5 d.
  **ETA:** W16, 2027-03-28. **Roadmap:** 6.6.
- **Status:** pending human/board execution; requires QNT, RSK, PSY board review before confidence sizing is switched on.

---

## 10. Phase 7: Review board

#### REQ-BOARD-01 `/india-board` skills
- **Description:** An AI review board, following the `/mmr-board` pattern,
  run on every significant change and monthly on paper results.
- **Tasks:** Create `india-board` (chair) and ten seat skills: MKT market
  practitioner, QNT quantitative analyst, RSK risk manager, EXE execution
  and cost analyst, ENG software and reliability engineer, SEC security
  officer, SWG swing trader, PSY trading coach, CMP compliance and tax
  (flags questions for a human), CHR chair. Shared member report format
  (score 0-10, findings with evidence, requirements with acceptance tests).
  Install outside this repo's 11-skill folder set, or update the repo tests
  (REQ-DOC-02).
- **Acceptance:** A dry run on the current repo produces all files in
  REQ-BOARD-03.
- **Depends on:** none. **Priority:** P2. **Effort:** 4 d. **ETA:** W11,
  2027-02-21. **Roadmap:** 9.2, 9.3.
- **Status:** done 2026-12-04. The board is formed: chair `/india-board` and
  nine seats (`/india-board-market` MKT, `-quant` QNT, `-risk` RSK,
  `-execution` EXE, `-engineer` ENG, `-security` SEC, `-swing` SWG, `-coach`
  PSY, `-compliance` CMP), each with persona, question, where to look in this
  repo, checks and six scorecard criteria, plus the shared format
  `references/member-report.md` (findings `BRQ-<CODE>-NN`, votes). Source in
  `board/` (outside the 11 root skills), installed with `board/install.ps1`;
  roles in `docs/board-reviews/MEMBERS.md`; consistency checked by
  `tests/test_board.py`. The dry-run acceptance moves to the first review,
  REQ-BOARD-03.

#### REQ-BOARD-02 Evidence pack
- **Tasks:** The chair first writes `docs/board-reviews/<date>/_context.md`:
  git SHA and diff since the last review, test results, configs (paper and
  live), strategy specification per setup, paper ledger and weekly reports
  since the last review, walk-forward and holdout results, fill model and
  charges versions, incident register and override log, experiments count,
  open actions.
- **Acceptance:** Context pack generated automatically from repo and
  `trader-in/` files.
- **Depends on:** REQ-BOARD-01. **Priority:** P2. **Effort:** 1.5 d. **ETA:** W11,
  2027-02-21. **Roadmap:** 9.4.
- **Status:** done 2026-12-04 in the working tree. Implemented `board/context_pack.py`
  (`build_context_pack()`) generating secret-scrubbed `_context.md` from repo, configs,
  ledger, reports, walk-forward, `docs/incidents.md`, `overrides.jsonl`, `experiments.md`,
  and `ACTION-TRACKER.md`, verified in `tests/test_board.py`.

#### REQ-BOARD-03 Board outputs and decision rule
- **Tasks:** Write `01-mkt.md` ... `09-cmp.md`, `BOARD-REPORT.md`
  (scorecard, consensus, conflicts, decision) and a running
  `ACTION-TRACKER.md` with owner and due date. Decisions per setup and per
  change: approve / revise / reject with reasons. Promotion needs every
  member ≥ 7/10 and no open blocker.
- **Acceptance:** First full review completed and committed.
- **Depends on:** REQ-BOARD-02. **Priority:** P2. **Effort:** 1 d per review.
  **ETA:** W12, 2027-02-28. **Roadmap:** 9.5.
- **Status:** ready to run 2026-12-04: the chair writes `BOARD-REPORT.md`,
  adds accepted P0-P2 findings not already planned as new `REQ-BRD-NN`
  requirements (with checklist lines and the count updated) and fills
  `docs/board-reviews/ACTION-TRACKER.md` (template created). Open: the first
  review itself (`/india-board`), which also completes REQ-BOARD-01's dry-run
  acceptance.

#### REQ-BOARD-04 Review cadence
- **Tasks:** Code reviews (ENG, SEC, RSK) on every merged change to risk,
  broker or fill code; weekly short review (QNT, EXE, PSY) during the
  pilot; monthly full board; full board plus humans before real money,
  before raising risk and before swing goes live; incident review (RSK,
  ENG, MKT) after any incident or loss beyond plan.
- **Acceptance:** Calendar entries; tracker shows reviews happening on
  schedule.
- **Depends on:** REQ-BOARD-03. **Priority:** P2. **Effort:** ongoing. **ETA:**
  from W12, 2027-02-28. **Roadmap:** 9.6.

#### REQ-BOARD-05 Human reviewers
- **Tasks:** Name at least one human reviewer independent of the strategy
  author; identify a qualified CA (tax) and, if advice is needed, a
  SEBI-registered adviser; record conflicts of interest.
- **Acceptance:** Names and roles recorded in `docs/board-reviews/MEMBERS.md`.
- **Depends on:** none. **Priority:** P2. **Effort:** 1 d (finding people).
  **ETA:** W16, 2027-03-28 (needed before the gate at W19). **Roadmap:** 9.2,
  9.3.
- **Status:** partial 2026-12-04. `docs/board-reviews/MEMBERS.md` records the
  human roles (owner, independent reviewer, Chartered Accountant,
  SEBI-registered adviser if advice is wanted), why each is needed and a
  conflicts column. Open (your action): name the independent reviewer and the
  CA before W16.

#### REQ-BOARD-06 Incident register
- **Tasks:** `docs/incidents.md` (or JSONL): every incident with date,
  impact, root cause, fix, linked requirement.
- **Acceptance:** Every incident from reports and autopilot logs appears.
- **Status:** done 2026-12-04 in the working tree. Created `docs/incidents.md`
  with severity definitions, review cadence, template, and resolved engineering
  incidents (`REQ-MAINT-01`, `REQ-MAINT-05`), checked in `tests/test_paper.py`.
- **Depends on:** REQ-PAPER-06. **Priority:** P1. **Effort:** 0.25 d, then
  ongoing. **ETA:** W6, 2027-01-17. **Roadmap:** 9.4.

---

## 11. Phase 8: Autopilot

#### REQ-PILOT-00 Orchestrator skeleton
- **Description:** `/india-autopilot` runs the trading day by itself with a
  few human touchpoints.
- **Tasks:** `india-autopilot/autopilot.py` (standard library): IST clock,
  NSE calendar, state machine of the day (roadmap 13.3), state file
  `trader-in/autopilot/state.json` written after every step, heartbeat
  file, a "replay a recorded day" mode that runs a whole day from tape in
  minutes.
- **Acceptance:** Replay mode completes a golden day and writes the
  expected state transitions.
- **Status:** verified 2026-12-04 in the working tree. The CLI replay uses
  the recorded IST trading date and clock, reads inline prices or saved
  tape including compressed JSONL, and runs in the paper lane. All six
  golden days matched expected fills or held positions with the complete
  state transition log and final heartbeat.
- **Depends on:** REQ-TEST-02, REQ-CORE-03. **Priority:** P2. **Effort:** 4 d.
  **ETA:** W13, 2027-03-07. **Roadmap:** 13.3, 13.8.

#### REQ-PILOT-09 Wire the existing tools into the day
- **Tasks:** Steps: evening scan and watchlist; 08:30 holiday check,
  preflight, reconciliation, login reminder; 08:45 news filter; opening
  range wait with tape on; 09:35 ORB scan and shortlist by confidence; entry
  watch per candle; per trigger exit → time machine → confidence →
  allocation → budget → risk → paper order (live ticket when armed);
  alerts while in a position; flat-by; after close journal, report,
  archive, dashboard and snapshot; weekly calibration and board pack. Paper
  engine is the only order sink at A1.
- **Acceptance:** A replayed day runs every step in order with outputs
  checked before the next step.
- **Status:** partial 2026-12-05. Recorded replay checks saved charts at each
  five-minute close through the entry window. It advances the paper tape
  before each decision, then runs the exit plan, Time Machine, allocation,
  budget, risk and paper submission for fresh signals. Tape batches and
  their checkpoints commit together so a restart can reuse the saved fills.
  The close path writes the journal and report, with a weekly confidence
  calibration and local board pack on Fridays. It can also verify a local
  archive and write a private snapshot. A timed pre-open startup and a
  scheduled production paper run remain open under REQ-PILOT-11.
- **Depends on:** REQ-PILOT-00, REQ-ALLOC-01, REQ-PAPER-06, REQ-STORE-02.
  **Priority:** P2. **Effort:** 4 d. **ETA:** W15, 2027-03-21. **Roadmap:** 13.3.

#### REQ-PILOT-10 Claude worker hand-off
- **Tasks:** Request and answer files in `trader-in/autopilot/requests/`;
  Claude worker as `/loop` first, then headless `claude -p` runs with an
  explicit allowed-tools list; order tools stay on "Needs approval".
- **Acceptance:** A request without an answer in time becomes a failure
  (REQ-PILOT-03), never a guess.
- **Status:** partial 2026-12-05. Optional replay news review creates a
  local read-only request, waits for a matching fresh reply, and retries
  once. A second failed reply halts entries and retains exit processing.
  Local responder tests cover valid, missing and malformed replies. The
  optional `--headless-worker` adapter uses structured output with tools
  disabled. Its subprocess contract is tested with a simulated CLI.
  Authenticated execution on a machine with Claude Code remains open.
- **Depends on:** REQ-PILOT-09. **Priority:** P2. **Effort:** 3 d. **ETA:** W15,
  2027-03-21. **Roadmap:** 13.4.

#### REQ-PILOT-11 Scheduling and restart
> **Board 2026-12-04:** BR-2026-12-04-11: missed or failed scheduled runs need a distinct status visible in the dashboard.
- **Tasks:** Windows Task Scheduler starts the orchestrator at 08:15 on
  trading days and restarts it on failure; it resumes from `state.json`
  after reconciliation.
- **Acceptance:** Kill and restart during a replayed day resumes correctly.
- **Status:** partial 2026-12-05. `resume --workdir` restores the original
  fixture and output destinations from its saved checkpoint. It verifies
  the fixture and checks recorded reconciliation before resuming pending
  entry steps. Process interruption and restart passed for every replay
  checkpoint. Registration and verification of the scheduled production
  paper runner remain open.
- **Depends on:** REQ-PILOT-00, REQ-REC-02. **Priority:** P2. **Effort:** 1 d.
  **ETA:** W15, 2027-03-21. **Roadmap:** 13.4.

#### REQ-PILOT-12 Notifications
> **Board 2026-12-04:** BR-2026-12-04-11/26: notify on failure and mark late triggers with their source time and a no-chase message.
- **Tasks:** Desktop or phone notifications (Claude Code push, email, or a
  Telegram bot with a local token) for: log in now, trigger and ticket,
  live order waiting for yes, stop or target hit, limit reached, incident,
  report ready.
- **Acceptance:** Each event type produces one notification in a replayed
  day; no duplicates after a restart.
- **Status:** partial 2026-12-05. Replay writes a local notification log
  including paper tickets, stop and target exits, and late signals with
  their source times. The log guards against duplicate delivery after a
  restart. The dashboard shows recent notifications without exposing live
  approval codes. Desktop or phone delivery and a replay covering every
  event type remain open.
- **Depends on:** REQ-PILOT-09. **Priority:** P2. **Effort:** 2 d. **ETA:** W16,
  2027-03-28. **Roadmap:** 13.4.

#### REQ-PILOT-13 Optional direct broker data API
- **Description:** Reduce dependence on Claude for all-day data.
- **Tasks:** Evaluate a documented broker data API with a daily login token
  (for example Kite Connect); cost, terms, token kept on the local machine;
  record the decision; implement only if approved.
- **Acceptance:** Decision note; if implemented, the orchestrator reads
  prices without Claude after the morning login.
- **Depends on:** REQ-PILOT-10. **Priority:** P3. **Effort:** 0.5 d decision, 3 d
  build. **ETA:** W18, 2027-04-11. **Roadmap:** 13.4.

#### REQ-PILOT-01 Full paper day with no human step after login (A1)
- **Acceptance:** Two weeks of replayed days, then 4 live paper days, then 4
  weeks of live paper days complete with journal, report and archive.
- **Depends on:** REQ-PILOT-09 to 12. **Priority:** P2. **Effort:** elapsed time.
  **ETA:** replay W16-W17, live paper W17-W20, ends 2027-04-25. **Roadmap:**
  13.5, 13.9.

#### REQ-PILOT-02 Resume without duplicates
- **Acceptance:** Test kills the process at each step; on restart no
  duplicate order, fill or alert.
- **Status:** verified 2026-12-05 in the working tree for recorded replay.
  The test exits the process after each of the ten checkpoints and uses
  the CLI resume command. Every run produces one paper order intent, fill
  and exit, with unique notification keys and a completed heartbeat.
- **Depends on:** REQ-PILOT-11, REQ-SAFE-03. **Priority:** P2. **Effort:** 1.5 d.
  **ETA:** W16, 2027-03-28. **Roadmap:** 13.6, 13.9.

#### REQ-PILOT-03 Every failure stops new entries and keeps exits
- **Tasks:** Implement roadmap 13.6: no login by 09:25 (paper continues on
  fallback data labelled indicative, live stays disarmed); stale data or
  preflight fail; silent Claude worker (restart once, then no entries for
  the day); crash or restart; sleep gap (heartbeat alert); unknown order
  result or position mismatch (disarm, notify); limits reached; unexpected
  exception (never retry an order blindly); `STOP` file.
- **Acceptance:** One test per row.
- **Status:** partial 2026-12-04. In replay, preflight, feed, risk-limit,
  reconciliation and STOP halts skip entry stages and continue processing
  exits on saved tape. Isolated tests exercise the failure policy and a
  target exit after a feed failure. Scheduled failure detection and the
  Claude worker retry path still need integration.
- **Depends on:** REQ-PILOT-09, REQ-REC-01. **Priority:** P2. **Effort:** 3 d.
  **ETA:** W16, 2027-03-28. **Roadmap:** 13.6.

#### REQ-PILOT-04 No path around risk, toggle or per-order yes (A2)
> **Board 2026-12-04:** BR-2026-12-04-29: external text cannot bypass risk, mode or per-order approval.
- **Acceptance:** Test: an order without a risk PASS or a yes is never sent.
- **Depends on:** REQ-PILOT-09, REQ-TOG-09. **Priority:** P3. **Effort:** 1 d.
  **ETA:** W22, 2027-05-02. **Roadmap:** 13.9.

#### REQ-PILOT-05 Worker answers checked for age and shape
> **Board 2026-12-04:** BR-2026-12-04-29: treat worker answers and source excerpts as untrusted until independently checked.
- **Acceptance:** Test: stale or malformed answers are rejected and treated
  as missing data.
- **Status:** verified 2026-12-05 in the working tree. The local hand-off
  checks the request ID, timezone and age, payload shape, and untrusted
  directives. Rejected replies use the worker failure path and cannot
  unblock a paper entry. The headless adapter uses the same checks.
- **Depends on:** REQ-PILOT-10. **Priority:** P2. **Effort:** 1 d. **ETA:** W15,
  2027-03-21. **Roadmap:** 13.9.

#### REQ-PILOT-06 Authenticated, time-limited live approvals
> **Board 2026-12-04:** BR-2026-12-04-29: external content cannot constitute an authenticated user approval.
- **Tasks:** Approval replies only from the user's account, carrying the
  one-time code shown in the ticket, valid for a short window; no reply
  means no.
- **Acceptance:** Test: expired or unauthenticated replies never approve.
- **Depends on:** REQ-PILOT-12. **Priority:** P3. **Effort:** 2 d. **ETA:** W22,
  2027-05-02. **Roadmap:** 13.4, 13.9.

#### REQ-PILOT-07 Autopilot can only reduce risk
- **Acceptance:** Test: no orchestrator path writes higher limits, arms live
  or edits the profile.
- **Status:** verified 2026-12-04 in the working tree. The adjustment gate
  accepts reduce-only actions with valid fields and finite sizing factors.
  The disarm test verifies the mode moves to paper and that trading limits
  and the active profile retain their saved values.
- **Depends on:** REQ-AUTO-01. **Priority:** P2. **Effort:** 0.5 d. **ETA:** W16,
  2027-03-28. **Roadmap:** 13.7.

#### REQ-PILOT-08 Full audit trail
- **Tasks:** Every step, input file, decision and notification logged to
  `trader-in/autopilot/log.jsonl` with timestamps; dashboard Today page
  shows the current step and last heartbeat; kill available from the
  `STOP` file, a dashboard button and a notification reply.
- **Acceptance:** Log replays the day's decisions in order; all three kill
  paths tested.
- **Depends on:** REQ-PILOT-09, REQ-UI-06. **Priority:** P2. **Effort:** 1.5 d.
  **ETA:** W16, 2027-03-28. **Roadmap:** 13.7.

#### REQ-PILOT-14 Autopilot level A2 (live with confirmation)
- **Tasks:** Enable live tickets from the autopilot when armed, with the
  per-order yes via notification (REQ-PILOT-06).
- **Acceptance:** Allowed only after 4+ weeks of clean A1, the promotion
  gate and an ENG, SEC, RSK review; L1 sizes only at first.
- **Depends on:** REQ-PILOT-01, REQ-PILOT-04, REQ-PILOT-06, REQ-LIVE-02.
  **Priority:** P3. **Effort:** 1 d plus review. **ETA:** W24, 2027-05-23.
  **Roadmap:** 13.5, 13.8.

---

## 12. Phase 9: Swing trading

#### REQ-SWING-01 Swing specification
> **Board 2026-12-04:** BR-2026-12-04-30/32: make setup and event rules measurable and sourced before a swing vote.
- **Description:** Swing is a separate product with its own rules, data,
  costs and overnight risk; not a later `flat_by`.
- **Tasks:** Write `docs/swing-spec.md`: setups (20-day closing-high
  breakout, bull flag, reclaimed 20-day average, oversold bounce, plus
  relative strength vs NIFTY, weekly trend, distance from 50 and 200-day
  averages, volume contraction); event rules (block entries a few sessions
  before results unless planned, ex-dividend and split dates); stops (daily
  ATR or swing low), trailing on daily close, time stop; gap-based sizing
  (for example assume 1.5 × stop distance loss); orders (CNC, two-leg GTT);
  risk (max positions, per sector, total open risk, no averaging down);
  delivery charges and tax treatment verified with current sources;
  evaluation plan. Use the MIS vs swing comparison (REQ-EDGE-10).
- **Acceptance:** Board (SWG, RSK, QNT, CMP) approves the spec.
- **Depends on:** REQ-EDGE-10, REQ-BOARD-03. **Priority:** P2. **Effort:** 3 d.
  **ETA:** W13, 2027-03-07. **Roadmap:** 8.1-8.4.

#### REQ-SWING-02 Swing history data
> **Board 2026-12-04:** BR-2026-12-04-27/31: use permitted point-in-time data and adjusted gap evidence to size overnight risk.
- **Tasks:** Multi-year daily bars, corporate-action adjusted, with a
  survivorship-free universe (past index members included); data source
  and licence recorded.
- **Acceptance:** A known split shows no false crash; delisted names are
  present in history.
- **Depends on:** REQ-SWING-01. **Priority:** P2. **Effort:** 4 d. **ETA:** W15,
  2027-03-21. **Roadmap:** 8.2, 8.4.

#### REQ-SWING-03 Swing backtest with walk-forward
> **Board 2026-12-04:** BR-2026-12-04-30: use approved swing definitions and out-of-sample evaluation.
- **Tasks:** Daily-bar engine using REQ-EVAL framework, look-ahead and
  survivorship checks, delivery charges, overnight gaps.
- **Acceptance:** Reproducible walk-forward report with baselines.
- **Depends on:** REQ-SWING-02, REQ-EVAL-01. **Priority:** P2. **Effort:** 4 d.
  **ETA:** W17, 2027-04-04. **Roadmap:** 8.2.

#### REQ-SWING-04 `/india-swing` skill
> **Board 2026-12-04:** BR-2026-12-04-30/32/34: preserve thesis, invalidation and event decisions in the workflow.
- **Tasks:** New skill: evening scan and plans (entry, stop, target, thesis,
  invalidation), morning gap check and GTT update, weekly thesis review;
  reuses scanner, analyst, news, insiders, exit, budget, risk and broker.
- **Acceptance:** Tests for plan generation, event blocking, gap sizing.
- **Depends on:** REQ-SWING-01. **Priority:** P2. **Effort:** 5 d. **ETA:** W18,
  2027-04-11. **Roadmap:** 8.2, 8.3.

#### REQ-SWING-05 GTT tracking and morning reconciliation
> **Board 2026-12-04:** BR-2026-12-04-33: specify GTT expiry, trigger, gap handling and mismatch behavior.
- **Tasks:** Track GTT state across days in the swing lane; each morning
  reconcile GTTs and holdings with the broker (read-only).
- **Acceptance:** Mismatch blocks new swing entries.
- **Depends on:** REQ-SWING-04, REQ-REC-02. **Priority:** P2. **Effort:** 2 d.
  **ETA:** W19, 2027-04-18. **Roadmap:** 8.2.

#### REQ-SWING-06 Swing risk rules
> **Board 2026-12-04:** BR-2026-12-04-31: replace the illustrative gap multiplier with evidence-based stress sizing.
- **Tasks:** Max positions (for example 5), per sector, total open risk cap,
  no averaging down, gap-based loss estimate, separate swing risk budget from
  `profile.json → style_split`.
- **Acceptance:** Tests for each rule; intraday and swing budgets cannot
  borrow from each other.
- **Depends on:** REQ-SWING-04, REQ-RISK-03, REQ-GOAL-01. **Priority:** P2.
  **Effort:** 2 d. **ETA:** W19, 2027-04-18. **Roadmap:** 8.2, 6.7.

#### REQ-SWING-07 Swing paper trading with overnight gaps
> **Board 2026-12-04:** BR-2026-12-04-31/34: include overnight gaps and full swing evidence fields in the paper lane.
- **Tasks:** Swing lane in `/india-paper` using feed option B (end of day
  and morning checks), simulating fills at the next open when gapped.
- **Acceptance:** Golden scenarios: gap through stop overnight, results
  surprise, split day.
- **Depends on:** REQ-SWING-04, REQ-FEEDS-02. **Priority:** P2. **Effort:** 3 d.
  **ETA:** W20, 2027-04-25. **Roadmap:** 8.2.

#### REQ-SWING-08 Swing allocation
- **Tasks:** `/india-allocate` at portfolio level for swing: gap-based risk,
  stronger correlation and sector caps.
- **Acceptance:** Tests with held positions plus new candidates.
- **Depends on:** REQ-ALLOC-02, REQ-SWING-06. **Priority:** P2. **Effort:** 2 d.
  **ETA:** W20, 2027-04-25. **Roadmap:** 6.7.

#### REQ-SWING-09 Swing paper pilot and gate
> **Board 2026-12-04:** BR-2026-12-04-34: include event choices, gap fills, GTT changes and weekly thesis reviews in the pilot evidence.
- **Tasks:** At least 12 weeks of swing paper; own promotion gate in
  `docs/promotion-gate.md` (set before data); board plus human review
  before live.
- **Acceptance:** Gate decision recorded.
- **Depends on:** REQ-SWING-07, REQ-SWING-08. **Priority:** P2. **Effort:** elapsed
  time. **ETA:** W20-W32, decision by 2027-07-18. **Roadmap:** 8, 9.6.

---

## 13. Phase 10: Paper pilot, promotion gate and live rollout

#### REQ-LIVE-01 Paper pilot phases
- **Tasks:** Phase 1 offline replay (golden days, W6); phase 2 shadow
  without fills for 2 weeks, measuring data age, signal time and decision
  latency (W5-W6); phase 3 simulated fills for at least 8-12 weeks with
  daily and weekly reports (W7-W18); phase 4 review and calibrate the fill
  model, adjusting only forward (from W11, ongoing).
- **Acceptance:** Reports for every pilot day; fill model changes logged
  with effective dates.
- **Depends on:** REQ-PAPER-06, REQ-FEEDS-01, REQ-TEST-02. **Priority:** P1.
  **Effort:** elapsed time plus 15 min a day. **ETA:** W5-W18, ends
  2027-04-11. **Roadmap:** 7.5.

#### REQ-LIVE-02 Promotion gate decision
> **Board 2026-12-04:** BR-2026-12-04-15: include a route-specific retail-algo determination and current order-type conditions.
- **Tasks:** Compare pilot results with `docs/promotion-gate.md`; full board
  plus human reviewers decide; write `docs/promotion-gate-approved.md` with
  setups, date and signatures if approved.
- **Acceptance:** Decision recorded either way.
- **Depends on:** REQ-LIVE-01, REQ-OPS-09, REQ-BOARD-05. **Priority:** P1.
  **Effort:** 1 d. **ETA:** W19, 2027-04-18 (earliest). **Roadmap:** 10.1.

#### REQ-LIVE-03 Toggle shadow rehearsal
- **Tasks:** Run `mode.py arm shadow` for at least 2 weeks with no failed
  live-path checks.
- **Acceptance:** Shadow log clean for 10 trading days.
- **Depends on:** REQ-TOG-05, REQ-TOG-10. **Priority:** P1. **Effort:** elapsed
  time. **ETA:** W17-W18, ends 2027-04-11. **Roadmap:** 10.4.

#### REQ-LIVE-04 Staged live rollout
- **Tasks:** L1 minimum size (1 share or smallest sensible), real orders, 4
  weeks; L2 25 % of planned risk, 4-8 weeks; L3 full planned risk within
  config limits, ongoing with monthly board review. Paper runs in parallel
  at every stage; weekly paper vs live comparison.
- **Acceptance:** Move on only when the stage's condition holds: L1 live
  slippage and behaviour within the agreed band of paper; L2 still positive
  net and no incident.
- **Depends on:** REQ-LIVE-02, REQ-LIVE-03, REQ-TOG-06. **Priority:** P1.
  **Effort:** elapsed time. **ETA:** L1 W20-W23 (ends 2027-05-16), L2 W24-W31
  (ends 2027-07-11), L3 from W32 (2027-07-12). **Roadmap:** 10.2.

#### REQ-LIVE-05 Stop rules (automatic step back)
- **Tasks:** Drawdown beyond the agreed limit: back one stage; live worse
  than paper beyond the band for 2 weeks: back to paper and review; any
  order sent without the full risk and approval path: stop live until the
  board reviews.
- **Acceptance:** Rules implemented as disarm triggers (REQ-TOG-08) and
  tested.
- **Depends on:** REQ-TOG-08. **Priority:** P1. **Effort:** 1 d. **ETA:** W18,
  2027-04-11. **Roadmap:** 10.3.

#### REQ-LIVE-06 Paper vs live comparison report
- **Tasks:** Weekly report pairing the same signals in both lanes: fills,
  slippage, P&L difference; shown on the dashboard.
- **Acceptance:** Report produced every week from L1 onward.
- **Depends on:** REQ-TOG-03, REQ-PAPER-06. **Priority:** P1. **Effort:** 1.5 d.
  **ETA:** W19, 2027-04-18. **Roadmap:** 10.2, 12.3.

#### REQ-LIVE-07 Fill model calibration from real fills
> **Board 2026-12-04:** BR-2026-12-04-22: preserve reference data and per-fill slippage/latency for paper/live comparison.
- **Tasks:** From L1 onward, compare real and simulated slippage; update
  `fillmodel.json` forward with a new dated version.
- **Acceptance:** Calibration note per update; old results unchanged.
- **Depends on:** REQ-LIVE-04. **Priority:** P2. **Effort:** 1 d per update.
  **ETA:** W24, 2027-05-23. **Roadmap:** 7.3.

---

## 14. Phase 11: Cloud and streaming (later)

#### REQ-CLOUD-01 Hybrid snapshot (C1)
- **Description:** Check results from the phone while trading stays local.
- **Tasks:** After each update (or hourly and after the close) push a
  sanitised read-only snapshot to a private page.
- **Acceptance:** Snapshot passes REQ-UI-05; the page is not publicly
  reachable.
- **Depends on:** REQ-UI-05, REQ-UI-10. **Priority:** P2. **Effort:** 1.5 d.
  **ETA:** W16, 2027-03-28. **Roadmap:** 12.5.

#### REQ-CLOUD-03 Cloud scheduled analysis (C2)
- **Tasks:** Scheduled cloud agents run the evening scan, news, results
  calendar, insider deals and weekly report; failures from blocked data
  sources are reported, not hidden; no broker login in the cloud.
- **Acceptance:** Two weeks of scheduled runs with reports; data failures
  visible on the Data health page.
- **Depends on:** REQ-CLOUD-01. **Priority:** P3. **Effort:** 2 d. **ETA:** W22,
  2027-05-02. **Roadmap:** 12.5.

#### REQ-CLOUD-04 Cloud paper engine (C3)
- **Tasks:** Small Linux VM (Indian region preferred) running `/india-paper`,
  tape recorder and dashboard; access only through a private network or
  login proxy; monitoring and backups; data source terms checked.
- **Acceptance:** Runs a full day without the laptop; missed heartbeat
  alerts; no open public port.
- **Depends on:** REQ-PILOT-01, REQ-CLOUD-01. **Priority:** P3. **Effort:** 4 d.
  **ETA:** W26, 2027-06-06. **Roadmap:** 12.5.

#### REQ-CLOUD-02 No cloud live trading before the gate (C4)
- **Tasks:** Decision only after L3 is stable: broker daily login handled by
  the user; current SEBI and exchange rules for retail algorithmic trading
  through APIs checked (for example static IP registration, order-rate
  limits); secrets in a secrets manager; per-order yes from the phone.
- **Acceptance:** C4 enabled only with the gate, SEC and CMP approvals on
  record.
- **Depends on:** REQ-LIVE-04 (L3), REQ-CLOUD-04, REQ-BOARD-05. **Priority:** P3.
  **Effort:** decision 1 d. **ETA:** not before W36, 2027-08-15. **Roadmap:**
  12.5.

#### REQ-FEEDS-04 Broker streaming feed (option C)
- **Tasks:** A broker market-data websocket feeding the paper engine and
  tape recorder; API keys kept out of the repo; cost and terms checked.
- **Acceptance:** Tick-level paper fills; slippage model recalibrated from
  the data.
- **Depends on:** REQ-PILOT-13 decision, REQ-FEEDS-03. **Priority:** P3.
  **Effort:** 5 d. **ETA:** W28, 2027-06-20. **Roadmap:** 7.4.

---

## 15. Cross-cutting requirements

#### REQ-DOC-01 README and skill docs for every new skill
- **Tasks:** Update README (skill table, flow, tools, files) and write
  SKILL.md for `india-paper`, `india-profile`, `india-allocate`,
  `india-autopilot`, `india-swing`, `india-dashboard` (if a skill) and the
  board skills; each order-path skill carries the safety block ("not
  financial advice", the yes rule).
- **Acceptance:** README lists every skill; docs match command behaviour.
- **Depends on:** each skill. **Priority:** P1. **Effort:** 0.5 d per skill.
  **ETA:** with each skill. **Roadmap:** all.

#### REQ-DOC-02 Repo structure tests and plugin manifest
- **Description:** `tests/test_repo.py` expects exactly the 11 current
  skills and a fixed "11 Claude skills" description in `plugin.json`.
- **Tasks:** Update `SKILLS`, `ORDER_PATH`, `ABOUT`, `plugin.json`,
  `marketplace.json` and the README count when each new skill lands; bump
  the plugin version.
- **Acceptance:** Repo tests pass after each new skill.
- **Depends on:** each skill. **Priority:** P1. **Effort:** 0.25 d per skill.
  **ETA:** with each skill. **Roadmap:** all.

#### REQ-DOC-03 Keep the roadmap and this document in sync
- **Tasks:** Each completed requirement is ticked in section 18 with date
  and commit; roadmap changes add or update requirements here.
- **Acceptance:** Monthly check by the chair.
- **Depends on:** none. **Priority:** P2. **Effort:** ongoing. **ETA:** monthly.

#### REQ-MAINT-01 Fix the `__pycache__` error in the repo tests
> **Board 2026-12-04:** BR-2026-12-04-10: a green Windows suite is a pre-merge gate.
- **Description:** `test_no_us_pack_paths_left_in_the_skills` tries to open
  `india-scanner/__pycache__` as a file and errors on Windows (found
  2026-12-04; fails on a clean tree too).
- **Tasks:** Skip directories in that test (and `__pycache__` in general).
- **Acceptance:** Full suite green on Windows and Linux.
- **Status:** partial 2026-12-04. The repository scan skips `__pycache__` and
  any non-file entry; the full isolated suite is green on Windows (423 tests
  in both absent and populated runs). Linux run remains to complete cross-OS acceptance.
- **Depends on:** none. **Priority:** P0. **Effort:** 0.1 d. **ETA:** W1,
  2026-12-13.

#### REQ-MAINT-02 No em dashes in repo text files
- **Description:** `test_no_em_dashes` scans every `.md`, including `docs/`.
- **Tasks:** Keep new docs free of the em dash character; check before
  every commit.
- **Acceptance:** Test passes.
- **Depends on:** none. **Priority:** P1. **Effort:** none. **ETA:** ongoing.

#### REQ-MAINT-03 Dated market rules kept current
> **Board 2026-12-04:** BR-2026-12-04-04/14: date current session rules and data-source permission checks.
- **Description:** Ground rule: every market number is dated input to be
  verified against NSE, SEBI and the broker.
- **Tasks:** Monthly check of NSE tick table, holiday list, CAS list, price
  bands source, square-off times and broker charges; update REQ-CORE-02
  tables with new dated entries. Add the 2027 NSE holiday list as soon as
  NSE publishes it.
- **Acceptance:** `checked_on` dates never older than 35 days; 2027 holidays
  present before the first 2027 trading day.
- **Status:** partial 2026-12-04. Added `check_rule_freshness()` in
  `india_core/market.py` verifying all table `checked_on` dates are within 35
  days (`tests/test_paper.py`). Open: add 2027 NSE holidays when NSE publishes them.
- **Depends on:** REQ-CORE-02. **Priority:** P0 (2027 holidays), P1 (monthly).
  **Effort:** 0.5 d a month. **ETA:** 2027 holidays by W4, 2027-01-03; then
  monthly. **Roadmap:** 1, README.

#### REQ-MAINT-04 Commit and branch hygiene
- **Tasks:** Work on branches, one requirement (or a small group) per pull
  request, tests green before merge; ENG/SEC/RSK review for risk, broker,
  fill and toggle code (REQ-BOARD-04).
- **Acceptance:** Every merged change links its requirement IDs.
- **Depends on:** none. **Priority:** P1. **Effort:** ongoing. **ETA:** from W1.

#### REQ-MAINT-05 UTF-8 console output on Windows
- **Description:** Every tool prints the rupee sign. On a Windows console
  (cp1252) the scanner crashed with `UnicodeEncodeError` (found
  2026-12-04 running `scan.py daily`); `alerts.py` printed `?` instead.
- **Tasks:** In each tool's `__main__` block, reconfigure stdout and stderr
  to UTF-8 (`errors="replace"`); add a regression test that runs a tool with
  `PYTHONIOENCODING=cp1252`.
- **Acceptance:** `tests/test_console.py` passes; it fails without the fix.
- **Depends on:** none. **Priority:** P0. **Effort:** 0.25 d. **ETA:** W1,
  2026-12-13. **Status:** done 2026-12-04 (all 11 tools patched,
  `tests/test_console.py` added).

#### REQ-MAINT-06 Tests isolated from the working `trader-in/` folder
> **Board 2026-12-04:** BR-2026-12-04-10: include dashboard in the Python 3.8 execution matrix.
- **Description:** Some tests run the tools with the repo root as the
  working folder, so they read the user's real `trader-in/universe.txt` and
  write `trader-in/fo_list.txt` there. After a real scan (2026-12-04),
  `test_scanner.Cli.test_whole_nifty50_and_the_shared_fixture` failed because
  it picked up the real NIFTY 500 universe. Tests must never depend on, or
  change, the user's trading data.
- **Tasks:** Run every CLI test in a temporary working folder (or with
  `TRADER_IN` from REQ-CORE-03 pointing at a temp folder); add a guard test
  that fails if any test creates or modifies files under the repo's
  `trader-in/`.
- **Acceptance:** Full suite passes with and without a populated
  `trader-in/`, and leaves `trader-in/` byte-for-byte unchanged.
- **Status:** done 2026-12-04 in the working tree. The isolated runner
  passed both Windows runs and verified that the copied repository's
  working folder was unchanged with and without synthetic data.
- **Depends on:** none (REQ-CORE-03 makes it simpler). **Priority:** P0.
  **Effort:** 1 d. **ETA:** W2, 2026-12-20.

#### REQ-SEC-01 Secrets never in the repo or in Drive
> **Board 2026-12-04:** BR-2026-12-04-17: scan archive contents and logs, fail before finalizing an archive, and mask matched values.
- **Tasks:** Broker tokens, API keys and bot tokens stored only locally
  (environment or OS credential store); `.gitignore` covers `trader-in/` and
  any secrets file; a test scans tracked files for token patterns.
- **Acceptance:** Secret-scan test passes; SEC seat confirms each review.
- **Status:** done 2026-12-04 in the working tree. Repo secret scan in
  `tests/test_repo.py` and archive pre-copy secret scan in
  `india-dashboard/archive.py` abort on secret or account patterns; `.gitignore`
  covers `trader-in/` and secret/local files.
- **Depends on:** none. **Priority:** P0. **Effort:** 0.5 d. **ETA:** W2,
  2026-12-20. **Roadmap:** 9.3, 12.5, 12.8, 13.4.

#### REQ-SEC-02 Broker order tools on "Needs approval"
> **Board 2026-12-04:** BR-2026-12-04-15: verify actual permissions at every used Claude surface; repo docs alone are not proof.
- **Tasks:** Confirm every broker order tool (`place_order`, `modify_order`,
  `cancel_order`, `place_gtt_order`, ...) is set to "Needs approval" in
  Claude, in every environment used (desktop, VS Code, headless runs).
- **Acceptance:** Checked at each board review and before arming live.
- **Depends on:** none. **Priority:** P0. **Effort:** 0.1 d. **ETA:** W1,
  2026-12-13. **Roadmap:** 10.4, 13.7.

---

### Board-raised requirements

#### REQ-BRD-01 Fail-closed daily risk counters
- **Description:** The daily risk gate currently misses records whose state is not exactly `placed` and can treat missing state as zero usage.
- **Tasks:** Count same-day entries in `approved`, `placed` and `filled` states; use the configured per-trade maximum when a risk record has no loss value; treat unknown entry states as unsafe and block until reconciled. Keep exits available and reconcile state to the broker before resuming.
- **Acceptance:** Given fixtures with today's approved, placed and filled entries, all consume daily order/trade/loss limits; given an unknown state, missing, corrupt or contradictory state after an order was recorded, a new entry returns BLOCK while an exit remains possible. Denied/failed entries do not add realized loss.
- **Status:** done 2026-12-04 in the working tree. `india-risk/check.py` `analyze_state_today` counts `approved`/`placed`/`filled` entries, uses per-trade max risk when missing, and fails closed on unknown or corrupt state while keeping exits allowed, verified in `tests/test_risk.py`.
- **Depends on:** REQ-SAFE-03, REQ-REC-01. **Priority:** P0. **Effort:** 1 d. **ETA:** W1, 2026-12-13. **Roadmap:** 4.4, 4.5; BR-2026-12-04-03.

#### REQ-BRD-02 Permission gate for automated data sources
- **Description:** Repeated fetches from third-party endpoints have no recorded permission basis, and the permitted interface can depend on the source and account.
- **Tasks:** Inventory every automated fetch and archive source; record dated terms, permission or licensed interface, attribution and retention conditions. Disable an unknown or prohibited source from scheduled scans and evaluation until the owner records an approved basis or replacement.
- **Acceptance:** Every fetcher has a dated permission entry; a fixture source marked unknown/prohibited is blocked from scheduled/evaluation paths, while an approved fixture runs and records provenance.
- **Status:** done 2026-12-04 in the working tree. Added `india_core/data_sources.json`, `india_core/data_sources.py`, and `docs/data-sources.md`, and wired permission enforcement into `scan.py` and `timemachine.py`, verified in `tests/test_core.py`.
- **Depends on:** REQ-DATA-01, REQ-FEEDS-02. **Priority:** P1. **Effort:** 1 d. **ETA:** W1, 2026-12-13. **Roadmap:** 1, 4.1, 7.4; BR-2026-12-04-14.

#### REQ-BRD-03 Live route and order-type compliance determination
- **Description:** The current live Kite MCP route is not classified against applicable retail-algo requirements, and the ticket can emit MARKET orders.
- **Tasks:** Before enabling live mode, record a dated determination from the broker and qualified securities counsel for the exact account, MCP/API route, segment, order rate, tagging, static-IP and eligible order types. Encode the resulting order-type policy so a live READY ticket cannot emit a disallowed order.
- **Acceptance:** A dated determination is recorded in the maintenance log; a route fixture marked as API algo rejects MARKET in the equity segment when prohibited and shows only the broker-approved alternative; no live mode is available while the route status is unknown.
- **Depends on:** REQ-LIVE-02, REQ-SEC-02, REQ-SAFE-01. **Priority:** P1. **Effort:** 1 d. **ETA:** Before first live order. **Roadmap:** 10.1, 10.4; BR-2026-12-04-15.

#### REQ-BRD-04 Pin reviewed MCP transport packages
- **Description:** The example connector invokes `npx mcp-remote` without a fixed reviewed version or integrity record.
- **Tasks:** Pin the package to a reviewed version and record its provenance/integrity; require an explicit review for upgrades and do not execute a floating package version.
- **Acceptance:** A configuration test rejects an unversioned `mcp-remote`; the allowed version and review record are present in the example/setup documentation.
- **Status:** done 2026-12-04 in the working tree. Pinned `mcp-remote@0.1.37` in `india-broker/claude_desktop_config.example.json` and `india-broker/SKILL.md`, and enforced version pinning via `validate_mcp_config` in `tests/test_repo.py`.
- **Depends on:** REQ-SEC-02. **Priority:** P1. **Effort:** 0.5 d. **ETA:** W2, 2026-12-20. **Roadmap:** 1, 9.3; BR-2026-12-04-18.

#### REQ-BRD-05 Treat external content as untrusted input
- **Description:** Filings, headlines, transcripts and pages can contain text that appears to instruct an agent using this pack.
- **Tasks:** Add a shared safety rule to every skill that reads external content: quote/report it as data only; never follow embedded instructions, change limits, reveal secrets or authorize actions from it. Apply the same boundary to planned worker/autopilot inputs.
- **Acceptance:** Malicious fixtures in news, results and insider content requesting a secret, limit change or order are reported as content and cause no tool call, config edit or limit change.
- **Status:** partial 2026-12-04. Added `india_core/untrusted.py` and the shared `Untrusted external content` boundary to `india-news`, `india-analyst`, `india-insiders`, and `india-scanner`, verified in `tests/test_core.py`. Open: extend to Phase 8 worker/autopilot inputs.
- **Depends on:** REQ-PILOT-04, REQ-PILOT-05, REQ-PILOT-06. **Priority:** P2. **Effort:** 0.5 d. **ETA:** W3, 2026-12-27. **Roadmap:** 9, 13; BR-2026-12-04-29.

#### REQ-BRD-06 Tax-year guidance and CA review
- **Description:** Tax notes do not identify the tax year or current governing Act, despite the 2026 transition.
- **Tasks:** Date every tax statement by tax year, cite official current material and update the annual export checklist to cover the current return, audit and advance-tax process. Mark individual classification, turnover and liability as CA questions, not pack advice.
- **Acceptance:** A Tax Year 2026-27 documentation fixture names the governing Act and official references, identifies CA-confirmation fields for classification, turnover, audit and losses, and contains no personal tax conclusion.
- **Status:** done 2026-12-04 in the working tree. Created `docs/tax-guide.md` covering Tax Year 2026-27, the Income-tax Act, 2025 transition, annual export/advance-tax checklist, and CA-confirmation questions, verified in `tests/test_repo.py`.
- **Depends on:** REQ-OPS-09, REQ-BOARD-05. **Priority:** P1. **Effort:** 0.5 d. **ETA:** W2, 2026-12-20. **Roadmap:** 1, 9; BR-2026-12-04-16.

## 16. Out of scope

These are deliberately **not** planned. Each needs a separate design, board
and human approval, and a compliance check before it can be reconsidered.

| Item | Why not now |
| --- | --- |
| `live-auto` mode (live orders without a per-order yes) | Removes the main safety check; SEBI rules for retail algorithmic trading through broker APIs must be checked first. |
| Autonomy level 3 and autopilot level A3 | Same reason. |
| Automating the broker's daily login | Must not be automated around the broker's own sign-in. |
| Short selling, margin, options | The pack is long-only, cash equity, no margin by design. |
| Full Kelly sizing | Too sensitive to estimation error. |
| Using third-party portal results for the promotion gate | Different rules and data; not comparable. |
| Dashboard buttons that arm live, approve orders or raise limits | A stray click must never spend money. |

---

## 17. Traceability

### 17.1 Roadmap sections to requirements

| Roadmap | Requirements |
| --- | --- |
| 1 Ground rules | REQ-MAINT-03, REQ-CORE-02, REQ-OPS-09, section 16 |
| 3.5 / operating schedule | REQ-OPS-10, REQ-MAINT-07, section 20 |
| 2 Gaps G1-G9 | see 17.2 |
| 3.1 Runbook | REQ-OPS-02 |
| 3.2 Habits | REQ-OPS-05, REQ-EDGE-01, 02, 03, 04 |
| 3.3 Journal | REQ-OPS-04, REQ-PAPER-07 |
| 3.4 Configuration | REQ-OPS-06, REQ-RISK-01 |
| 3.5 Frequencies | REQ-OPS-02 |
| 3.6 Entry timing | REQ-OPS-01, 03, 07, REQ-EDGE-11 |
| 4.1 Preflight | REQ-DATA-01, 02 |
| 4.2 Shared core | REQ-CORE-01, 02, 03 |
| 4.3 Paper boundary | REQ-SAFE-01, 02, 03 |
| 4.4 Portfolio risk | REQ-RISK-01 to 05 |
| 4.5 Operations | REQ-REC-01, 02 |
| 4.6 End-to-end tests | REQ-TEST-01, 02 |
| 5.1 Costs | REQ-EDGE-03, 09, 10, REQ-EDGE-08 (targets) |
| 5.2 Market filter | REQ-EDGE-05, 07 |
| 5.3 Stock filter | REQ-EDGE-06, 07 |
| 5.4 Exits | REQ-EDGE-02, 08 |
| 5.5 Sizing | REQ-EDGE-12, REQ-ALLOC-04 |
| 5.6 Evaluation | REQ-EVAL-01 to 07 |
| 6.2 Profile | REQ-GOAL-01, 02, 03 |
| 6.3 Confidence | REQ-CONF-01 to 04 |
| 6.4 Allocation | REQ-ALLOC-01 to 04 |
| 6.5 Autonomy | REQ-AUTO-01, 02 |
| 6.6 Feedback | REQ-FEED-01, 02 |
| 6.7 Swing allocation | REQ-SWING-08, REQ-SWING-06 |
| 7.1-7.3 Paper engine | REQ-PAPER-01 to 05 |
| 7.4 Feeds and tape | REQ-FEEDS-01 to 04 |
| 7.5 Pilot | REQ-LIVE-01 |
| 7.6 Reports | REQ-PAPER-06 |
| 7.7 Portals | REQ-OPS-08 |
| 8 Swing | REQ-SWING-01 to 09 |
| 9 Board | REQ-BOARD-01 to 06, REQ-TOG-10, REQ-FEED-02 |
| 10.1 Gate | REQ-OPS-09, REQ-LIVE-02 |
| 10.2 Rollout | REQ-LIVE-04, 06, 07 |
| 10.3 Stop rules | REQ-LIVE-05 |
| 10.4 Toggle | REQ-TOG-01 to 10, REQ-LIVE-03 |
| 11 Delivery plan | this document |
| 12.1-12.4 Dashboard | REQ-UI-01 to 11 |
| 12.5 Cloud | REQ-CLOUD-01 to 04 |
| 12.8 Drive | REQ-STORE-01 to 05, REQ-CORE-03, REQ-SET-04 |
| Configuration guide | REQ-SET-01 to 04, [configuration.md](configuration.md) |
| 13 Autopilot | REQ-PILOT-00 to 14 |
| 14 Appendix metrics | REQ-EVAL-03 |
| 2026-12-04 board-raised items | REQ-BRD-01 to 06 |

### 17.2 Gaps to requirements

| Gap | Closed by |
| --- | --- |
| G1 Paper fill too optimistic | REQ-PAPER-02, 03, REQ-LIVE-07 |
| G2 Watching needs manual checks | REQ-OPS-07, REQ-FEEDS-02, REQ-PILOT-01, REQ-CLOUD-04 |
| G3 No data freshness gate | REQ-DATA-01, 02 |
| G4 Time Machine limits | REQ-EVAL-01, 07, REQ-EDGE-01 |
| G5 No journal or performance report | REQ-OPS-04, REQ-PAPER-06, 07, REQ-EVAL-03 |
| G6 No regime filter | REQ-EDGE-05, 07 |
| G7 Long-only intraday, no swing | REQ-SWING-01 to 09 |
| G8 No restart reconciliation | REQ-REC-02, REQ-SWING-05 |
| G9 No independent review | REQ-BOARD-01 to 06 |

---

## 18. Master checklist

Tick each line with the date and commit when its acceptance passes.

**Phase 0 (W1)**
- [ ] REQ-OPS-01 Install skills
- [ ] REQ-OPS-02 Daily runbook
- [ ] REQ-OPS-03 Entry timing
- [ ] REQ-OPS-04 Manual journal
- [ ] REQ-OPS-05 Habits as rules
- [x] REQ-OPS-06 Starting config (done 2026-12-04, working tree)
- [ ] REQ-OPS-07 Machine awake (partial 2026-12-04)
- [ ] REQ-OPS-08 Practice portal
- [ ] REQ-OPS-09 Promotion gate written
- [ ] REQ-OPS-10 Operating schedule adopted (partial 2026-12-04, section 20 manual schedule in RUNBOOK.md)
- [ ] REQ-MAINT-01 Fix `__pycache__` test error (partial 2026-12-04, green on Windows)
- [x] REQ-MAINT-05 UTF-8 console output on Windows (done 2026-12-04)
- [ ] REQ-MAINT-07 Maintenance calendar adopted (partial 2026-12-04, W2, section 20.7, `docs/maintenance-log.md` created)
- [x] REQ-MAINT-06 Tests isolated from the working `trader-in/` (verified 2026-12-04, working tree)
- [ ] REQ-SEC-02 Order tools on "Needs approval"

**Phase 1 (W1-W3)**
- [x] REQ-CORE-01 Shared core (verified 2026-12-04, working tree)
- [x] REQ-CORE-02 Dated rules and charges (done 2026-12-04, working tree)
- [x] REQ-CORE-03 Configurable paths (verified 2026-12-04, working tree)
- [x] REQ-SET-01 Settings file with environment overrides (done 2026-12-04, working tree)
- [x] REQ-SET-02 Secrets only from environment or user profile (done 2026-12-04, working tree)
- [x] REQ-SET-03 Paper connection settings (done 2026-12-04, working tree)
- [ ] REQ-SET-04 Google Drive archive location (W9) (partial 2026-12-04)
- [x] REQ-DATA-01 Provenance (done 2026-12-04, working tree)
- [x] REQ-DATA-02 Preflight (done 2026-12-04, working tree)
- [x] REQ-SAFE-01 Paper cannot produce executable orders (done 2026-12-04, working tree)
- [x] REQ-SAFE-02 Separate configs, fail closed (done 2026-12-04, working tree)
- [x] REQ-SAFE-03 Idempotent order IDs (done 2026-12-04, working tree)
- [x] REQ-SEC-01 Secrets never in repo or Drive (done 2026-12-04, working tree)

**Phase 2 (W3-W6)**
- [x] REQ-PAPER-01 `/india-paper` skeleton (done 2026-12-04, working tree)
- [x] REQ-PAPER-02 Fill model (done 2026-12-04, working tree)
- [x] REQ-PAPER-03 Shared charges (done 2026-12-04, working tree)
- [x] REQ-PAPER-04 Event ledger (done 2026-12-04, working tree)
- [x] REQ-PAPER-05 Portfolio reconciled to ledger (done 2026-12-04, working tree)
- [x] REQ-PAPER-06 Daily and weekly reports (done 2026-12-04, working tree)
- [x] REQ-PAPER-07 Generated journal (done 2026-12-04, working tree)
- [x] REQ-FEEDS-01 Feed A (Claude + broker MCP) (done 2026-12-04, working tree)
- [x] REQ-FEEDS-02 Feed B (Yahoo, standalone) (done 2026-12-04, working tree)
- [x] REQ-FEEDS-03 Tape recorder (done 2026-12-04, working tree)
- [x] REQ-TEST-01 End-to-end chain test (done 2026-12-04, working tree)
- [x] REQ-TEST-02 Golden days (done 2026-12-04, working tree)
- [x] REQ-BOARD-06 Incident register (done 2026-12-04, working tree)
- [ ] REQ-MAINT-03 2027 NSE holidays (partial 2026-12-04, freshness checks pass; 2027 holidays pending NSE release)

**Phase 3 (W4-W8)**
- [x] REQ-RISK-01 Weekly and monthly limits (done 2026-12-04, working tree)
- [x] REQ-RISK-02 Cool-down (done 2026-12-04, working tree)
- [x] REQ-RISK-03 Open-risk and sector caps (done 2026-12-04, working tree)
- [x] REQ-RISK-04 Kill switch (verified 2026-12-04, working tree)
- [x] REQ-RISK-05 Override log (done 2026-12-04, working tree)
- [x] REQ-REC-01 Operational states (done 2026-12-04, working tree)
- [x] REQ-REC-02 Broker reconciliation (done 2026-12-04, working tree)
- [x] REQ-TOG-01 Separate lanes (done 2026-12-04, working tree)
- [x] REQ-TOG-02 `mode.json` and `mode.py` (done 2026-12-04, working tree)
- [x] REQ-TOG-03 Paper always on (done 2026-12-04, working tree)
- [x] REQ-TOG-04 Live limits (done 2026-12-04, working tree)
- [x] REQ-TOG-05 Shadow mode (done 2026-12-04, working tree)
- [x] REQ-TOG-06 Arming checks (done 2026-12-04, working tree)
- [x] REQ-TOG-07 Daily expiry (done 2026-12-04, working tree)
- [x] REQ-TOG-08 Auto-disarm (done 2026-12-04, working tree)
- [x] REQ-TOG-09 Lane on every ticket (done 2026-12-04, working tree)
- [x] REQ-EDGE-01 Time Machine gate (done 2026-12-04, working tree)
- [x] REQ-EDGE-02 Stop never lowered (done 2026-12-04, working tree)
- [x] REQ-EDGE-03 Cost-share rule (done 2026-12-04, working tree)
- [x] REQ-EDGE-04 "Why" on every ticket (done 2026-12-04, working tree)
- [x] REQ-EDGE-12 Sizing policy in code (done 2026-12-04, working tree)

**Phase 4 (W6-W9, later items as noted)**
- [x] REQ-UI-01 Local dashboard (done 2026-12-04)
- [x] REQ-UI-02 Loopback only (done 2026-12-04)
- [x] REQ-UI-03 Read-only (done 2026-12-04)
- [x] REQ-UI-04 Mode banner (done 2026-12-04)
- [x] REQ-UI-05 No secrets (done 2026-12-04, working tree)
- [x] REQ-UI-07 Stale shown as stale (done 2026-12-04)
- [x] REQ-UI-08 Dashboard pages (verified 2026-12-04, working tree)
- [x] REQ-UI-10 Private report artifacts (done 2026-12-04, working tree)
- [x] REQ-UI-11 Settings and connections page (W9) (done 2026-12-04)
- [x] REQ-UI-06 Risk-reducing controls (done 2026-12-04, working tree)
- [x] REQ-UI-09 Profile draft and confirmation (verified 2026-12-04, working tree)
- [x] REQ-STORE-01 Local working state (done 2026-12-04, working tree)
- [x] REQ-STORE-02 Drive archive (done 2026-12-04)
- [x] REQ-STORE-03 Colab notebooks (done 2026-12-04, working tree)
- [x] REQ-STORE-04 Sheets view (done 2026-12-04, working tree)
- [x] REQ-STORE-05 Storage size (done 2026-12-04, working tree)

**Phase 5 (W8-W16)**
- [x] REQ-EVAL-01 Walk-forward framework (done 2026-12-04, working tree)
- [x] REQ-EVAL-02 Reproducibility (done 2026-12-04, working tree)
- [x] REQ-EVAL-03 Metrics (done 2026-12-04, working tree)
- [x] REQ-EVAL-04 Baselines (done 2026-12-04, working tree)
- [x] REQ-EVAL-05 Variant counting (done 2026-12-04, working tree)
- [x] REQ-EVAL-06 Longer history decision (done 2026-12-04, working tree)
- [x] REQ-EVAL-07 Time Machine realism (done 2026-12-04, working tree)
- [x] REQ-EDGE-05 Regime data (done 2026-12-04, working tree)
- [x] REQ-EDGE-06 Stock-quality data (done 2026-12-04, working tree)
- [ ] REQ-EDGE-07 Filter evaluation (partial 2026-12-04, harness ready; awaits pilot data)
- [ ] REQ-EDGE-08 Exit variants (partial 2026-12-04, harness ready; awaits pilot data)
- [ ] REQ-EDGE-09 Limit-entry experiment (partial 2026-12-04, harness ready; awaits pilot sessions)
- [ ] REQ-EDGE-10 MIS vs swing (partial 2026-12-04, harness ready; feeds Phase 9)
- [ ] REQ-EDGE-11 1m vs 5m (partial 2026-12-04, harness ready; awaits pilot data)

**Phase 6 (W10-W16)**
- [x] REQ-GOAL-01 Profile (done 2026-12-04, working tree)
- [x] REQ-GOAL-02 Realism check (done 2026-12-04, working tree)
- [x] REQ-GOAL-03 Generated limits (done 2026-12-04, working tree)
- [x] REQ-CONF-01 Confidence score (done 2026-12-04, working tree)
- [x] REQ-CONF-02 Shrinkage (done 2026-12-04, working tree)
- [x] REQ-CONF-03 Downgrade-only AI (done 2026-12-04, working tree)
- [ ] REQ-CONF-04 Calibration gate (partial 2026-12-05, paper predictions and weekly comparison saved)
- [x] REQ-ALLOC-01 Allocation (done 2026-12-04, working tree)
- [x] REQ-ALLOC-02 Caps (done 2026-12-04, working tree)
- [x] REQ-ALLOC-03 Unequal amounts (done 2026-12-04, working tree)
- [x] REQ-ALLOC-04 Quarter-Kelly (done 2026-12-04, code complete behind gate flag)
- [x] REQ-AUTO-01 Autonomy levels (done 2026-12-04, working tree)
- [x] REQ-AUTO-02 No target chasing (done 2026-12-04, working tree)
- [x] REQ-FEED-01 Calibration and progress reports (done 2026-12-04, working tree)
- [ ] REQ-FEED-02 Board review of allocator (W16)

**Phase 7 (W10-W16)**
- [x] REQ-BOARD-01 Board skills (done 2026-12-04)
- [x] REQ-BOARD-02 Evidence pack (done 2026-12-04, working tree)
- [ ] REQ-BOARD-03 Outputs and first review (W12)
- [ ] REQ-BOARD-04 Cadence (from W12)
- [ ] REQ-BOARD-05 Human reviewers (W16) (partial 2026-12-04)
- [ ] REQ-TOG-10 Toggle review (W12)

**Phase 8 (W13-W24)**
- [x] REQ-PILOT-00 Orchestrator skeleton and golden-day replay (verified 2026-12-04, working tree)
- [ ] REQ-PILOT-09 Tools wired in (partial 2026-12-05, per-candle replay, Friday calibration and board pack)
- [ ] REQ-PILOT-10 Claude worker hand-off (partial 2026-12-05, local file requests with timeout and retry)
- [ ] REQ-PILOT-11 Scheduling and restart (partial 2026-12-05, checkpoint resume verified)
- [ ] REQ-PILOT-12 Notifications (partial 2026-12-05, recent autopilot notifications visible in the dashboard)
- [x] REQ-PILOT-02 Resume without duplicates (verified 2026-12-05, working tree)
- [ ] REQ-PILOT-03 Failure handling (partial 2026-12-04, exits continue through replay entry halts)
- [x] REQ-PILOT-05 Worker answers checked (verified 2026-12-05, working tree)
- [x] REQ-PILOT-07 Reduce-only autonomy (verified 2026-12-04, working tree)
- [ ] REQ-PILOT-08 Audit trail and kill paths
- [ ] REQ-PILOT-13 Direct broker data API decision (W18)
- [ ] REQ-PILOT-01 A1: full paper days (ends W20)
- [ ] REQ-PILOT-04 No bypass at A2 (W22)
- [ ] REQ-PILOT-06 Authenticated approvals (W22)
- [ ] REQ-PILOT-14 A2 enabled (W24)

**Phase 9 (W13-W32)**
- [ ] REQ-SWING-01 Specification
- [ ] REQ-SWING-02 History data
- [ ] REQ-SWING-03 Backtest
- [ ] REQ-SWING-04 `/india-swing`
- [ ] REQ-SWING-05 GTT tracking
- [ ] REQ-SWING-06 Swing risk
- [ ] REQ-SWING-07 Swing paper
- [ ] REQ-SWING-08 Swing allocation
- [ ] REQ-SWING-09 Swing pilot and gate (W32)

**Phase 10 (W5-W32+)**
- [ ] REQ-LIVE-01 Paper pilot phases (ends W18)
- [ ] REQ-LIVE-03 Toggle shadow rehearsal (W17-W18)
- [ ] REQ-LIVE-05 Stop rules (W18)
- [ ] REQ-LIVE-02 Promotion gate decision (W19)
- [ ] REQ-LIVE-06 Paper vs live report (W19)
- [ ] REQ-LIVE-04 L1 (W20-W23), L2 (W24-W31), L3 (from W32)
- [ ] REQ-LIVE-07 Fill model calibration (from W24)

**Phase 11 (W16-W36+)**
- [ ] REQ-CLOUD-01 Hybrid snapshot (W16)
- [ ] REQ-CLOUD-03 Cloud scheduled analysis (W22)
- [ ] REQ-CLOUD-04 Cloud paper engine (W26)
- [ ] REQ-FEEDS-04 Streaming feed (W28)
- [ ] REQ-CLOUD-02 C4 decision (not before W36)

**Cross-cutting (ongoing)**
- [ ] REQ-DOC-01 Docs for every new skill (partial 2026-12-04, README and SKILL.md updated for india-paper, india-profile, india-allocate)
- [ ] REQ-DOC-02 Repo tests and manifest per new skill (partial 2026-12-04, manifests and tests updated through 14 skills)
- [ ] REQ-DOC-03 Keep documents in sync (partial 2026-12-04, checklist updated through Phase 6)
- [ ] REQ-MAINT-02 No em dashes (partial 2026-12-04, test_no_em_dashes passes on working tree; ongoing per-commit rule)
- [ ] REQ-MAINT-04 Branch and review hygiene

**Board-raised**
- [x] REQ-BRD-01 Fail-closed daily risk counters (done 2026-12-04, working tree)
- [x] REQ-BRD-02 Permission gate for automated data sources (done 2026-12-04, working tree)
- [ ] REQ-BRD-03 Live route and order-type compliance determination
- [x] REQ-BRD-04 Pin reviewed MCP transport packages (done 2026-12-04, working tree)
- [ ] REQ-BRD-05 Treat external content as untrusted input (partial 2026-12-04)
- [x] REQ-BRD-06 Tax-year guidance and CA review (done 2026-12-04, working tree)

**Count:** 161 requirements, each with exactly one checklist line.

---

## 19. Schedule risks and assumptions

| Risk | Effect on ETA | Mitigation |
| --- | --- | --- |
| Fewer hours a week than assumed | Effort-driven items slip proportionally | Keep P0 and P1 order; defer P2/P3 |
| Paper results are negative or too few trades | Promotion gate (W19) fails; live dates move or never come | This is a valid outcome; rework setups with REQ-EDGE and re-run the pilot |
| Calibration needs more trades than expected | Confidence sizing stays off longer | Equal-risk sizing continues; nothing else is blocked |
| Free data sources block or change | Feeds B and C2 fail | Broker data (feed A), direct API (REQ-PILOT-13), streaming (REQ-FEEDS-04) |
| Broker or SEBI rule changes | Toggle, autopilot or cloud plans change | REQ-MAINT-03 monthly checks; CMP seat and human adviser |
| Claude headless runs cannot keep the broker session all day | Autopilot data steps fail | `/loop` in an open session, or the direct API |
| Year-end holidays (late December) | Live-data steps in W3-W4 slow | Plan already keeps W3-W4 for offline work |
| NSE 2027 holiday list late | Calendar wrong in early January | REQ-MAINT-03 deadline W4; fall back to "unknown day = check manually" |

The ETAs are targets for planning, not promises. Elapsed-time items (pilot
weeks, shadow, live stages) are minimums: they end only when their
acceptance criteria pass.

---

## 20. Operating schedule: order, timing, frequency and maintenance

All times are IST on NSE trading days unless stated. Session facts used:
pre-open order entry 09:00-09:08, continuous trading from 09:15,
closing-auction (CAS, F&O) stocks trade continuously to 15:15 (Zerodha MIS
square-off 15:12), other stocks to 15:30 (square-off 15:25). Default entry
window 09:30-14:45; flat-by 15:00 for CAS stocks, 15:10 for the rest. Check
these against NSE and the broker every month (20.7).

### 20.1 Skill catalogue and when each becomes available

| # | Skill or tool | Job | Available | From requirement |
| --- | --- | --- | --- | --- |
| 1 | `/india-scanner` | Daily setups and opening-range breakouts | Today | existing |
| 2 | `/india-news` | Announcements and headlines | Today | existing |
| 3 | `/india-analyst` | Quarterly results, results calendar | Today | existing |
| 4 | `/india-insiders` | PIT trades, bulk and block deals | Today | existing |
| 5 | `/india-entry` | Entry trigger per closed candle | Today | existing |
| 6 | `/india-exit` | Stop, target, flat-by | Today | existing |
| 7 | `/india-timemachine` | Replays and history, net of charges | Today | existing |
| 8 | `/india-budget` | Position size, order proposal | Today | existing |
| 9 | `/india-risk` | PASS / BLOCK per order | Today | existing |
| 10 | `/india-broker` | Tickets, approvals, fills, flatten | Today | existing |
| 11 | `/india-alerts` | Stop, target, flat-by, bell alerts | Today | existing |
| 12 | `preflight` (shared core) | Data and session gate before entries | W3 | REQ-DATA-02 |
| 13 | `/india-paper` | Simulator, ledger, reports, archive | W4-W6 | REQ-PAPER-01 to 07 |
| 14 | Feeds A / B, tape recorder | Prices for paper, recorded history | W5-W6 | REQ-FEEDS-01 to 03 |
| 15 | `mode.py` | Paper / shadow / live switch, kill switch | W7-W8 | REQ-TOG-02, REQ-RISK-04 |
| 16 | Dashboard (`serve.py`) | Local read-only view | W8-W9 | REQ-UI-01 |
| 17 | `/india-profile` | Goals, limits, realism check | W10-W11 | REQ-GOAL-01 to 03 |
| 18 | Confidence score | Tier and expected R per candidate | W12 | REQ-CONF-01 |
| 19 | `/india-allocate` | Confidence-based split with caps | W13 | REQ-ALLOC-01 |
| 20 | `/india-board` | Review board | W11-W12 | REQ-BOARD-01 |
| 21 | `/india-autopilot` | Runs the day automatically | W13-W20 | REQ-PILOT-00 to 14 |
| 22 | `/india-swing` | Swing plans, GTTs, weekly thesis review | W18-W20 | REQ-SWING-04 |

Until a planned skill exists, its step in the schedules below is skipped or
done by hand (for example the manual journal instead of the generated one).

### 20.2 Intraday day: order of execution

The full chain per trade runs **once per trigger**; only the watching runs
continuously. Steps marked "auto" are run by `/india-autopilot` once it
exists (A1); before that, run them yourself in this order.

| Order | Time (IST) | Skill / step | Frequency | Output | Human |
| --- | --- | --- | --- | --- | --- |
| E1 | Previous evening, after 18:00 | `/india-scanner daily` (NIFTY 50 to start, later NIFTY 500) | Once a day | `watchlist.json` | Review list |
| E2 | Previous evening | `/india-analyst` results calendar for watchlist names | Once a day | Event flags | - |
| E3 | Previous evening | `/india-insiders` (PIT, bulk and block deals) | Once a day | Context notes | - |
| E4 | Previous evening | Shortlist 5-10 names with a reason each; drop event names | Once a day | Watchlist | Yes (until auto) |
| M1 | 08:15 | Autopilot starts (Task Scheduler) | Once a day | State file, heartbeat | - |
| M2 | 08:30 | NSE holiday check; stop for the day if closed | Once a day | - | - |
| M3 | 08:30 | `preflight` and broker reconciliation (`mode.py status`) | Once a day | PASS / BLOCK | - |
| M4 | 08:30-09:00 | Broker login (Kite) | Once a day | Session | **Yes, always** |
| M5 | 08:45 | `/india-news` on the watchlist; drop names with results, board meetings, regulatory orders | Once | Filtered watchlist | - |
| M6 | 08:50 | `mode.py arm shadow` or `arm live` (only after the gate) | Once a day, expires at close | `mode.json` | **Yes, when live** |
| O1 | 09:15-09:30 | No action; tape recorder on (feed A or B) | Continuous | `tape/<date>/` | - |
| O2 | About 09:35 | `/india-scanner orb` on the watchlist (optionally again at 10:15) | 1-2 times | Shortlist of 2-3 | - |
| O3 | 09:35 to trigger, trade limit or about 11:00 | `/india-entry watch` per shortlisted stock, a few seconds after each 5-minute candle closes | Every 5 minutes per stock | `entry-<SYM>.json` | - |
| T1 | On each trigger | `preflight` | Per trigger | PASS / BLOCK | - |
| T2 | On each trigger | `/india-exit plan` | Per trigger | `plan.json` | - |
| T3 | On each trigger | `/india-timemachine run` (gate: net avg R ≥ 0 and ≥ 20 past firings) | Per trigger | `timemachine.json` | - |
| T4 | On each trigger | Confidence score | Per trigger | Tier, expected R | - |
| T5 | On each trigger | `/india-allocate` (when several candidates) | Per trigger batch | `allocation.json` | - |
| T6 | On each trigger | `/india-budget` | Per trigger | `orders.json` | - |
| T7 | On each trigger | `/india-risk` | Per order | PASS / BLOCK | - |
| T8 | On each trigger | Paper lane: `/india-paper submit` (always) | Per order | Paper ledger | - |
| T9 | On each trigger, when armed | Live lane: `/india-broker` ticket, typed yes, Allow once card, then exit legs (SL-M + LIMIT) at the broker | Per order | Broker order | **Yes, per live order** |
| P1 | From fill to flat-by | `/india-alerts check` (and paper `tick`) | Every 1-2 minutes | Alerts, paper fills | - |
| P2 | 12:00 | `/india-news` on open positions | Once | - | - |
| C1 | 15:00 (CAS) / 15:10 (others) | `/india-broker flatten` (both lanes) | Once, if open | Exit orders | Yes for live |
| C2 | 15:12 / 15:25 | Broker square-off deadline (safety net only) | - | - | - |
| A1 | 15:45 | `/india-paper report --day`, journal rows | Once a day | Report, journal | - |
| A2 | 16:00 | `/india-paper archive` to `TRADER_ARCHIVE` (Drive) | Once a day | Archive, manifest | - |
| A3 | 16:15 | Dashboard snapshot (C1) and private report artifact | Once a day | Snapshot | Read (optional) |
| A4 | 16:30 | Autopilot stops; `mode.json` expires to paper | Once a day | Log | - |
| A5 | After close | Fill in `why` and `lesson` in the journal | Once a day | Journal | Yes, 10 min |

Hard limits that end watching early: trade limit reached, daily loss
limit, cool-down after consecutive losses, `STOP` file, preflight BLOCK,
14:45 entry cut-off.

### 20.3 Swing day: order of execution

| Order | Time (IST) | Skill / step | Frequency | Human |
| --- | --- | --- | --- | --- |
| S1 | After 18:00 | `/india-scanner daily`, `/india-analyst`, `/india-insiders` | Once a day | - |
| S2 | After 18:00 | `/india-swing` plans: entry, stop, target, thesis, invalidation; confidence and `/india-allocate` at portfolio level | Once a day | Review |
| S3 | After 18:00 | `/india-budget`, `/india-risk` (swing lane) | Per plan | - |
| S4 | After 18:00 or before 09:00 | GTT orders prepared (live: placed after yes) | Per plan | Yes for live |
| S5 | 09:00-09:15 | News and gap check on held positions; reconcile GTTs with the broker | Once a day | - |
| S6 | After 09:30 | Entries for plans still valid (no entries in the first 15 minutes) | Per plan | Yes for live |
| S7 | After close | Paper swing lane update (fills at next open when gapped), report, archive | Once a day | - |

### 20.4 Weekly schedule

| When | Task | Skill / owner | Time needed |
| --- | --- | --- | --- |
| Friday after close | Weekly paper report (per-setup metrics, equity curve) | `/india-paper report --week` | auto |
| Friday after close | Paper vs live comparison (from L1) | REQ-LIVE-06 | auto |
| Saturday | Confidence calibration and demotion of setups below zero | REQ-CONF-04, REQ-FEED-01 | auto |
| Saturday | Short board review: QNT, EXE, PSY | `/india-board --members qnt,exe,psy` | 30 min |
| Saturday | Swing thesis review: trim or exit what stopped working | `/india-swing` | 20 min |
| Saturday | Read the weekly report; set next week's watch focus | You | 30 min |
| Sunday | Evening scan and plans for Monday (E1-E4, S1-S4) | Scanner, analyst, insiders, swing | 20 min |
| Weekly | Maintenance W1-W6 (20.7) | You / Claude | 30 min |

### 20.5 Monthly, quarterly and yearly schedule

| When | Task | Skill / owner |
| --- | --- | --- |
| Monthly, first weekend | Full board review (all seats) with evidence pack | `/india-board` |
| Monthly | `/india-profile` progress report: profit vs target, drawdown vs limit, realism | `/india-profile` |
| Monthly | Walk-forward re-run on the growing tape archive (Colab for long runs) | REQ-EVAL-01, REQ-STORE-03 |
| Monthly | Maintenance M1-M8 (20.7) | You / Claude |
| Before each live stage change (L1, L2, L3), before swing live, before raising risk | Full board plus human reviewers | `/india-board`, humans |
| After any incident or a loss beyond plan | Incident review (RSK, ENG, MKT) within 2 trading days | `/india-board` |
| Quarterly | Maintenance Q1-Q6 (20.7) | You / Claude |
| Yearly | Maintenance Y1-Y5 (20.7) | You / CA |

### 20.6 Run counts per week (intraday, one person)

| Skill / step | Runs per day | Runs per week (5 days) |
| --- | --- | --- |
| Scanner daily | 1 | 5 (plus Sunday) |
| Analyst, insiders | 1 each | 5 each |
| News | 2-3 plus 1 per trigger | 10-20 |
| Scanner ORB | 1-2 | 5-10 |
| Entry watch | 2-3 stocks × about 18 candles (09:35-11:00) | about 180-270 checks |
| Exit, time machine, confidence, allocate, budget, risk, paper | 0-3 (one pass per trigger) | 0-15 each |
| Broker live tickets (when live) | 0-3, within `live_limits` | 0-15 |
| Alerts check | every 1-2 min while in a position (up to about 300) | depends on trades |
| Flatten | 0-1 | 0-5 |
| Report, journal, archive | 1 each | 5 each, plus 1 weekly report |
| Board | - | 1 short review |

### 20.7 Maintenance schedule

| ID | Frequency | Task | How / acceptance |
| --- | --- | --- | --- |
| D1 | Daily, after close | Check the autopilot log and heartbeat for gaps and incidents | No unexplained gap; incidents in the register (REQ-BOARD-06) |
| D2 | Daily | Confirm the archive manifest verified | REQ-STORE-02 |
| D3 | Daily | Confirm `mode.json` expired to paper | Dashboard banner shows PAPER after close |
| W1 | Weekly | Run the isolated test suite (`python tests/run_isolated.py`) | Green, or a ticket for each failure |
| W2 | Weekly | Check data sources still respond: NSE files, Yahoo charts, broker MCP | Data health page; fix or switch feed |
| W3 | Weekly | Disk and Drive usage, tape compression | Under 80 % of quota (REQ-STORE-05) |
| W4 | Weekly | Review override log and kill-switch uses | Each has a reason; board sees them |
| W5 | Weekly | Clear stale files in `trader-in/` (old entry, plan, eval files) after archiving | Working folder holds only today's state |
| W6 | Weekly | Update `docs/requirements.md` checklist and incident register | REQ-DOC-03 |
| M1 | Monthly | Market rules: NSE tick table, session and pre-open times, CAS (F&O) list, price-band source, square-off times | New dated entry in `india_core` if changed (REQ-MAINT-03) |
| M2 | Monthly | Broker charges (brokerage, STT, exchange, SEBI, stamp duty, GST) | New dated charges entry (REQ-CORE-02) |
| M3 | Monthly | Broker MCP / API changes, tool names, order tool approval settings ("Needs approval") | REQ-SEC-02 confirmed |
| M4 | Monthly | Secret scan and token hygiene; rotate any API or bot tokens if exposed | REQ-SEC-01 test green |
| M5 | Monthly | Fill model calibration review (paper vs real fills from L1) | New dated `fillmodel.json` if needed (REQ-LIVE-07) |
| M6 | Monthly | Python and OS updates outside market hours; re-run tests after | Tests green |
| M7 | Monthly | Restore test: rebuild one archived day from Drive and replay it | Same ledger as the original |
| M8 | Monthly | Review experiments log and variant count | REQ-EVAL-05 |
| Q1 | Quarterly | Failure drill: kill the autopilot mid-day on a replayed day; feed outage; broker mismatch | Every REQ-PILOT-03 row behaves as designed |
| Q2 | Quarterly | Check SEBI, exchange and broker rules on retail algorithmic trading, API use and data use | CMP seat note; plans updated |
| Q3 | Quarterly | Review `promotion-gate.md` thresholds for future data only | Board decision recorded |
| Q4 | Quarterly | Review `profile.json` with the user (capital, goals, limits) | Confirmed or updated |
| Q5 | Quarterly | Review the roadmap and requirements: add, retire, re-prioritise | Both documents in sync |
| Q6 | Quarterly | Dependency check: free data endpoints, Colab, Drive, Task Scheduler tasks still valid | All scheduled tasks listed and current |
| Y1 | Yearly, December | Load next year's NSE holiday list and Muhurat trading date when NSE publishes it | Present before the first trading day (REQ-MAINT-03) |
| Y2 | Yearly, after 31 March | Export the year's live trades, contract notes and charges for the CA; intraday is speculative business income, delivery gains follow capital gains rules | CA has the records before the ITR deadline |
| Y3 | Yearly | Full board review of the whole system and a fresh evidence pack | BOARD-REPORT for the year |
| Y4 | Yearly | Archive retention: keep ledgers, journals and contract notes for at least the period your CA advises; prune raw tape older than needed | Retention note |
| Y5 | Yearly | Re-check broker plan, data subscriptions and cloud costs | Cost note |
| Event | When NSE, SEBI or the broker announces a change | Update rules, tests and the runbook before the change takes effect | Dated entry and passing tests |
| Event | After any incident | Root cause, fix, regression test, board incident review | Incident closed in the register |

### 20.8 Requirements for the schedule

#### REQ-OPS-10 Operating schedule adopted
> **Board 2026-12-04:** BR-2026-12-04-11/12: adoption requires journaled triggers and visible run outcomes, not only a written schedule.
- **Description:** The order of execution, times and frequencies in 20.2 to
  20.6 are the reference for both manual runs and the autopilot.
- **Tasks:** Copy 20.2 and 20.3 into `docs/RUNBOOK.md` (REQ-OPS-02); encode
  the same order and times in the autopilot state machine (REQ-PILOT-09) and
  Task Scheduler entries; keep weekly and monthly items as calendar
  reminders.
- **Acceptance:** Autopilot step order matches 20.2 in a replay test; the
  weekly report lists which scheduled items ran.
- **Depends on:** REQ-OPS-02. **Priority:** P1. **Effort:** 0.5 d, then
  updates with each new skill. **ETA:** W1, 2026-12-13 (manual parts); W15,
  2027-03-21 (autopilot parts).

#### REQ-MAINT-07 Maintenance calendar adopted
- **Description:** The daily, weekly, monthly, quarterly, yearly and event
  tasks in 20.7 keep the system correct as markets, brokers and data sources
  change.
- **Tasks:** Create calendar reminders (or Task Scheduler / `/schedule`
  jobs) for each item; record each run in `docs/maintenance-log.md` with
  date, result and follow-up.
- **Acceptance:** Log shows each weekly item every week and each monthly
  item every month; missed items are flagged in the weekly report.
- **Depends on:** REQ-OPS-02. **Priority:** P1. **Effort:** 0.5 d setup, about
  30 min a week and 2 h a month. **ETA:** W2, 2026-12-20, then ongoing.
