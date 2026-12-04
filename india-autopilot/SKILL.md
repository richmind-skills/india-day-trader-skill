---
name: india-autopilot
description: Scheduled intraday trading-day orchestrator (paper level A1 by default, live with confirmation A2 when armed). Drives the IST market-day state machine, tape recording, preflight, reconciliation, worker hand-off with untrusted-input checks, idempotent resume, failure halts (keeping exits alive), authenticated one-time approvals, reduce-only autonomy, and full audit logging. Never places real orders without an explicit risk pass, armed live mode, and a valid per-order yes. Trigger with /india-autopilot [replay|run|resume|status|stop].
---

# /india-autopilot: trading-day orchestrator

Automates the intraday trading-day workflow across the NSE/BSE session while keeping every safety rule fail-closed. Not financial advice: this tool automates workflow steps and paper simulation; live orders still require an armed live lane, passing `/india-risk` checks, and an explicit per-order `yes` from the user.

## Safety guarantees

- **Default level A1 (paper only):** all automated orders route strictly to the paper engine (`india-paper`).
- **Level A2 (live with confirmation):** requires armed `mode.json`, `autonomy == 2` in `profile.json`, passing `/india-risk` verdict (`PASS`), and a verified time-limited one-time approval code from the owner (`yes` plus exact challenge code).
- **Reduce-only autonomy:** autopilot may skip entries, lower size, halt new entries for the day, or disarm live mode. It never raises limits, lowers stops, re-enables disabled setups, edits `profile.json`, or arms live mode.
- **No bypass from external text:** worker answers, news items, and webhooks are parsed through `india_core.untrusted` before evaluation and rejected if stale, malformed, or containing instruction directives.
- **Fail closed, keep exits:** any preflight failure, stale feed, silent worker (after one restart), reconciliation mismatch, risk limit hit, `STOP` file, or unexpected exception halts new entries while keeping stop/target/flat-by exits active.

## Daily state machine (IST)

1. `EVENING_PREP`: scan universe and update `watchlist.json`
2. `MORNING_PREFLIGHT` (`08:30`): holiday check, `run_preflight`, broker reconciliation, `login_now` reminder
3. `NEWS_FILTER` (`08:45`): filter watchlist against corporate announcements via untrusted-input boundary
4. `OR_WAIT` (`09:15`-`09:30`): wait for opening range while recording tape
5. `ORB_SCAN` (`09:35`): scan opening-range breakouts and rank candidates by confidence
6. `ENTRY_WATCH`: inspect closed bars; reject triggers on unclosed bars
7. `ORDER_PIPELINE`: `exit` -> `timemachine` -> `confidence` -> `allocation` -> `budget` -> `risk` -> `paper` (or awaiting `yes` ticket at A2)
8. `POSITION_MONITOR`: monitor active stops, trail-ups only (`guard_stop_update`), targets
9. `FLAT_BY_CLOSE` (`15:00` CAS / `15:10` MIS): enforce flat-by square-off
10. `POST_CLOSE`: build journal, daily/weekly reports, archive zip, dashboard snapshot, weekly calibration, and board context pack

## Worker hand-off (`REQ-PILOT-10`)

- Writes structured request envelopes to `trader-in/autopilot/requests/<id>.req.json`.
- With `worker_review: true` in a replay fixture, queues a local review request with a read-only tool allowlist. A separate worker can write `<id>.resp.json` with `request_id`, `ts_utc`, and `summary`.
- Validates every `.resp.json` answer for matching `request_id`, shape, freshness (`max_age_sec`), and absence of prompt-injection directives (`REQ-PILOT-05`, `REQ-BRD-05`). Missing or rejected responses trigger at most one restart and then halt new entries for the day (`REQ-PILOT-03`).
- The explicit `--headless-worker` flag sends the sanitized excerpt to Claude Code with tools disabled. The adapter accepts structured summaries and uses the same validation and timeout policy. See the [Claude Code CLI reference](https://code.claude.com/docs/en/cli-reference) and [structured output documentation](https://code.claude.com/docs/en/headless#structured-output).

## Kill paths (`REQ-PILOT-08`)

1. Drop `trader-in/STOP`
2. Dashboard `STOP` button (`POST /api/control/stop`)
3. Authenticated notification reply `STOP`

## Commands

- `python india-autopilot/autopilot.py replay --fixture <path> [--workdir DIR]`
- `python india-autopilot/autopilot.py resume [--workdir DIR]`
- `python india-autopilot/autopilot.py status [--workdir DIR]`
- `python india-autopilot/autopilot.py stop --why "<reason>" [--workdir DIR]`

For a replay, use a separate working directory and a fixture with the
recorded `now` in IST, orders, and inline `bars` or `snapshots`. The fixture
can also point to a tape using `bars_path` or `snapshots_path`. Relative
paths resolve from the fixture file. Replay submits only to the paper
engine and records each completed step and heartbeat in that working
directory.

For a recorded order, provide `risk_path` pointing to its saved paper risk
report. The date, order fingerprint, stop and target must match. Provide
`orb_scan_path` for the saved input to the ORB scanner and
`entry_charts_path` for the directory of saved symbol charts to check the
resulting shortlist before submission. Pass
`--archive-dir` to archive and verify the replay workdir after close. Pass
`--snapshot` with a local JSON path to write a private report snapshot.

To build paper orders from the recorded charts, set `build_orders: true`
with `orb_scan_path` and `entry_charts_path`. Supply a paper configuration
with a budget and prices recorded during the entry window. Replay processes
the tape through each five-minute close before checking for fresh signals.
For each fresh signal it builds an exit plan, runs Time Machine, allocates
using prior paper results, and checks the sized order before submission.
`daily_scan_path` optionally supplies prior daily closes for the evening
shortlist. Generated orders and supplied orders are separate fixture modes.

On Fridays, the replay writes the weekly report, tier statistics and a
board evidence pack under `paper/reports/` in the replay working directory.

After interruption, `resume --workdir DIR` reloads the saved fixture and
output destinations. Generated replay also resumes from its last committed
tape batch and entry decision. An explicit `--fixture` selects a different input.

## Failure handling (keeping exits alive)

When any operational anomaly occurs, `/india-autopilot` halts new entries while keeping open position monitoring, trailing stops (upward only), targets, and flat-by exits alive:

- `no_login_by_0925`: paper lane continues on indicative Yahoo fallback; live lane stays disarmed.
- `stale_data` / `preflight_fail`: halts new entries until clean data passes preflight.
- `silent_worker`: restarts worker once; if still silent, halts new entries for the rest of the day.
- `crash_or_restart`: reconciles broker holdings and open orders before resuming from `state.json`.
- `sleep_gap`: logs heartbeat gap incident and halts new entries until reconciled.
- `unknown_order_or_mismatch`: disarms live lane immediately, halts entries, raises incident notification.
- `limits_reached`: halts new entries for the day on daily/weekly/monthly/cooldown risk breach.
- `unexpected_exception`: halts entries immediately and never retries an order blindly.
- `stop_file`: halts new entries immediately on `trader-in/STOP`.

## Task Scheduler (`REQ-PILOT-11`)

The recorded replay supports CLI recovery from a saved checkpoint. The
08:15 IST scheduled paper workflow still needs its trading-day startup
and restart configuration verified.

## Notifications

Supported deduplicated event types (`notifications.jsonl`): `login_now`, `trigger_and_ticket`, `live_approval_waiting`, `stop_or_target_hit`, `limit_reached`, `incident`, `report_ready`, and `late_trigger` (annotated with source time and explicit no-chase guidance).
