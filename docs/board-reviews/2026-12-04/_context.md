# Evidence pack: board review 2026-12-04

Prepared by the chair (CHR) for the first full review. Facts only.
Repo: `c:\workArea\pandian\richmind-skills\india-day-trader-skill`.
Scope: full, all nine seats (SWG convened by request although no swing code
exists yet). Focus: none (whole pack, first review).

## 1. Snapshot

- Branch `main`, commit `7417a8f` ("Initial commit: India day-trader skill
  pack (NSE/BSE port), broker-agnostic market data layer"). Only commit.
- Uncommitted work since that commit (all written 2026-12-04):
  - Modified: `.gitignore`; the `__main__` block of all 11 tools (UTF-8
    console fix, REQ-MAINT-05).
  - New: `board/` (review board skills), `config/` (settings and secrets
    templates), `docs/` (roadmap, requirements, configuration,
    board-reviews), `india-dashboard/` (local dashboard and archive),
    `tests/test_board.py`, `tests/test_console.py`, `tests/test_dashboard.py`.
- No earlier board review: this is the first.

## 2. Tests

`python -m unittest discover -p "test_*.py"` in `tests/`: **407 run, 0
failures, 1 error**.

- Error: `test_repo.Repo.test_no_us_pack_paths_left_in_the_skills`,
  `PermissionError` opening `india-scanner/__pycache__` (the test opens
  directories; known, REQ-MAINT-01).
- Known flaky-by-environment: `test_scanner` whole-NIFTY-50 test reads the
  real `trader-in/universe.txt` when present (REQ-MAINT-06); it passed in
  this run.

Test files (lines): test_alerts 806, test_analyst 226, test_board 80,
test_broker 358, test_budget 358, test_console 52, test_dashboard 462,
test_entry 816, test_exit 489, test_insiders 288, test_news 231, test_repo
129, test_risk 453, test_scanner 626, test_timemachine 768.

## 3. Map

The 11 skills (each folder: `SKILL.md` + one tool), standard library only,
Python 3.8+:

| Skill | Tool | Lines | Job |
| --- | --- | --- | --- |
| india-scanner | scan.py | 1746 | Universe, daily setups (breakout_20d, reclaim_ma20, bull_flag, oversold, oversold_bounce), ORB intraday scan, bands, CAS list |
| india-news | news.py | 750 | Corporate announcements and news |
| india-entry | entry.py | 1444 | Opening-range breakout entry check and `watch` loop; `NSE_HOLIDAYS` |
| india-exit | exit.py | 1360 | Stop, target, flat-by ("auto": CAS 15:00, others 15:10), tick rounding |
| india-timemachine | timemachine.py | 1365 | History replay of the plan over past sessions + Monte Carlo (10,000 replays), net of charges |
| india-risk | check.py | 1243 | Pre-order PASS/BLOCK checks against `config.json` limits, `state/risk.json` |
| india-budget | size.py | 1149 | Position sizing from budget and max loss, charges |
| india-broker | ticket.py | 1099 | Order ticket; paper fills when `"paper": true`; Kite MCP for real orders after an explicit yes |
| india-alerts | alerts.py | 1560 | Price/time alert rules and rungs |
| india-analyst | results.py | 855 | Quarterly results metrics |
| india-insiders | insiders.py | 961 | Insider and bulk/block deals |

Note: `charges()` exists in three tools: `india-budget/size.py:329`,
`india-risk/check.py:448`, `india-timemachine/timemachine.py:332`.

Other parts:

- `india-dashboard/`: `serve.py` (local read-only dashboard on 127.0.0.1:8765),
  `archive.py` (daily zip + SHA-256 manifest of `trader-in/`, local
  `~/india-trader/archive`, `migrate` to Google Drive later),
  `dash_settings.py`, `start.cmd`, `archive-daily.cmd`.
- `board/`: the review board skills (this board).
- `docs/`: `reliability-and-paper-trading-roadmap.md` (the plan),
  `requirements.md` (155 requirements, ETAs from W1 = 2026-12-07),
  `configuration.md` (where credentials and settings live),
  `board-reviews/` (MEMBERS.md, README.md, ACTION-TRACKER.md).
- `config/`: `settings.example.json`, `secrets.example.env` (names only).
- Not built yet (planned): `india_core` shared module, `/india-paper`
  engine and fill model, `mode.py` paper/live toggle, preflight, journal
  tooling, autopilot, swing skill.

## 4. Config in use

- No `trader-in/config.json`: the example defaults apply
  (`india-budget/config.example.json`): budget 50,000; cash buffer 10 %;
  max position 75 %; max order 40,000; max loss per trade 500, per day
  1,500; max 3 trades and 10 orders a day; min reward/risk 1.0; stop
  required; entries 09:30-14:45; flat_by auto; product MIS; NSE; paper
  true; options, margin and short off.
- No `trader-in/mode.json`. No `config/settings.json` (defaults in
  `india-dashboard/dash_settings.py`). No secrets set in the environment.
- Broker: Kite MCP (`https://mcp.kite.trade/mcp`), login in the browser;
  no broker data saved in `trader-in/broker/` yet. All data so far from
  Yahoo (free).

## 5. Results so far

- **Journal:** `trader-in/journal.csv` does not exist. **No paper trades
  taken yet.** No paper ledger or reports.
- **Watchlist:** `trader-in/watchlist.json`, daily scan as of 2026-12-04
  close, NIFTY 500 universe (495 symbols), 81 hits (breakout_20d 45,
  reclaim_ma20 19, bull_flag 10, oversold 9, oversold_bounce 2).
- **Replays of 2026-12-04 (ORB, Yahoo 5-minute data), `trader-in/eval/`:**

| Stock | Entry | Stop | Target | Triggered | MC target/stop | MC avg R gross / net | History: sessions, firings, target/stop/close | History avg R gross / net |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| CIPLA | 1468.90 | 1462.10 | 1482.50 | 09:35 | 35.4 % / 58.1 % | +0.157 / -0.014 | 59, 32, 4/19/9 | -0.290 / -0.450 |
| HCLTECH | 1426.80 | 1409.20 | 1462.00 | 09:40 | 2.8 % / 40.4 % | -0.221 / -0.307 | 59, 34, 4/18/12 | -0.265 / -0.395 |
| KOTAKBANK | 525.80 | 518.95 | 539.50 | 10:10 | 0.8 % / 15.0 % | +0.034 / -0.048 | 59, 39, 10/17/12 | +0.188 / +0.023 |
| TECHM | 921.55 | 912.15 | 940.35 | 09:40 | 5.6 % / 44.0 % | -0.124 / -0.227 | 59, 29, 4/10/15 | +0.010 / -0.116 |

  Gate used by the owner so far: skip if replay net avg R < 0 or fewer
  than 20 past firings. **All four fail.** Targets at 2R; history window 59
  sessions.
- **Scheduled (paper only, no orders):** Task Scheduler `\india-trader\`:
  `entry-watch-CIPLA-2026-12-07` and `entry-watch-KOTAKBANK-2026-12-07`
  (Mon 2026-12-07 09:29, `entry.py watch --every 30 --until 11:00`,
  pop-up on trigger) and `archive-daily` (Mon-Fri 16:00).
- **Archive:** 1 day (2026-12-04), 19 files, manifest verified, local disk.
  Google Drive for desktop not installed.
- **Machine:** on AC power sleep and hibernate disabled, wake timers on.

## 6. Incidents and overrides

No register yet (REQ-BOARD-06). Known issue found 2026-12-04: scanner
crashed with `UnicodeEncodeError` on a cp1252 console; fixed in all 11
tools (REQ-MAINT-05, `tests/test_console.py`). No overrides recorded (no
journal).

## 7. Requirements state (`docs/requirements.md`)

9 of 155 done: REQ-MAINT-05; REQ-UI-01, 02, 03, 04, 07, 11; REQ-STORE-02;
REQ-BOARD-01. Partial: REQ-SET-01, 02, 04; REQ-UI-05, 08; REQ-STORE-01, 05;
REQ-BOARD-05. Everything else open, phases 0-11 (W1 2026-12-07 onwards):
foundations (india_core, preflight, tests), paper engine and fill model
(W4-W6), risk/toggle (W4-W8), evaluation (W8-W16), allocation, autopilot,
swing (W13-W32), live rollout L1-L3 after the promotion gate (roadmap 10).

Before raising a finding, check whether a `REQ-...` already covers it.

## 8. Open actions

None (first review; `ACTION-TRACKER.md` is empty).

## 9. For decision

1. **ORB intraday setup (as run by india-entry + india-exit + Time Machine
   gate):** stay in paper, or eligible for anything more? (Expected: a vote
   on whether its evidence justifies continuing the paper pilot as
   designed.)
2. **Monday 2026-12-07 paper entry watches on CIPLA and KOTAKBANK:**
   approve as paper-only practice, or cancel (both failed the gate)?
3. **The local dashboard and daily archive (india-dashboard, uncommitted):**
   approve to commit, or revise?
4. **The roadmap's sequencing** (requirements.md phases and ETAs): approve,
   or reorder?
