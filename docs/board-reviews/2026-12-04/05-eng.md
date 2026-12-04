# Board review: Software and Reliability Engineer (Seat 05, ENG)
*Persona:* principal engineer who has run trading systems in production; cares about the retry that doubles an order, the stale file read as fresh, the task that never ran. *Reviewed:* 2026-12-04, commit 7417a8f plus the uncommitted work listed in `_context.md`. *Scope:* full.

## 1. Verdict
The tools are careful one at a time (fingerprinted approvals, atomic writes in the order path, fail-closed JSON reads, a 407-test suite), but the pack as a system is not yet safe to trust unattended: the paper/live switch is read by truthiness in four tools, so a malformed `"paper"` value turns them live while the dashboard still says PAPER, and the paper ledger writes are neither idempotent nor transactional. The single most important change: parse `"paper"` strictly (only the JSON literal `false` means live, anything else is paper and is reported), in one shared function used by every tool and the dashboard, with a test per bad value.

## 2. Scorecard
| Criterion | Score /10 | Why (one line) |
| --- | --- | --- |
| Correctness of money paths | 6 | Three `charges()` copies are identical and sizing/risk/ticket agree on ticks, but paper fills can be priced from the plan or a stale "live" LTP, and the scanner's "up" rounding is one tick low on grid prices. |
| Test coverage and isolation | 6 | 407 tests, 1 error (REQ-MAINT-01); tests touch the real `trader-in/`; the order tool has only 20 test methods and none for bad `paper` values, retries or a crash mid-approve; Python 3.8 is checked by grep, never run. |
| Duplication and design | 4 | `tick_size` x7, `round_to_tick` x7 with 6 different bodies, `session_rules` x8, `to_ist` x8, `parse_now` x8, holiday table x5; two copies have already drifted. |
| Idempotency and recovery | 5 | `approve` and `result` are guarded by fingerprint + day (good); `fill` is not; a paper approve is three separate writes with no reconciliation. |
| Data freshness and paper/live separation | 4 | Paper flag by truthiness (P0); Kite LTP file and watchlist have no age check; risk accepts a 15-minute-old price as fresh. |
| Operations (scheduling, logs, alerts) | 5 | Tasks have WakeToRun, StartWhenAvailable, battery-safe settings and per-day logs; but "no trigger" and "crashed" share exit code 1, failures raise no alert, tasks run only when the user is logged on, the archive hides skipped files. |
| **Overall** | **5.0** | mean of the six |

## 3. What works (keep)
- Order approval is fingerprinted and once-per-day: `india-broker/ticket.py:374` (`fingerprint`) plus `status_of` at `ticket.py:556-570` refuse a second approve of the same order and refuse an edited order whose risk check is stale (`test_broker.test_an_edited_order_is_not_ready`, `test_yesterdays_check_does_not_count`).
- The order path writes atomically: `ticket.py:343-351`, `india-budget/size.py:992-996`, `india-risk/check.py:1224-1228`, `india-alerts/alerts.py:797-801` all write to a temp file then `os.replace`. Corrupt JSON fails closed (`ticket.py:331-340`, `check.py:514-524`).
- `charges()` is byte-for-byte the same body in all three copies (`size.py:329`, `check.py:448`, `timemachine.py:332`; AST hash compared 2026-12-04) and is tested in `test_budget.test_charges`, `test_timemachine.test_charges`, `test_risk.test_37_shares_is_blocked_by_the_max_loss_with_charges`.
- The entry watch is restart- and sleep-aware: `india-entry/entry.py:1116-1186` re-reads the clock each step, catches up after a doze, stops after 5 failed reads, and flags late triggers in text (`entry.py:1033`). Scheduled tasks are configured well: `WakeToRun=true`, `StartWhenAvailable=true`, `DisallowStartIfOnBatteries=false`, `MultipleInstancesPolicy=IgnoreNew`, time limits 2 h / 30 min (schtasks XML, read 2026-12-04).
- The archive is built in a temp folder and renamed into place, then verified by SHA-256 (`india-dashboard/archive.py:84-126`, `verify_day` at 135-155); an interrupted run leaves no half day (`_fail_before_rename` test hook).
- Standard library only and Python 3.8 grammar: every `india-*/*.py` parses with `ast.parse(..., feature_version=(3, 8))` and imports only the stdlib (checked 2026-12-04).

## 3a. Failure-mode table
| Failure | What the code does today (path:line) | What it should do | Test that proves it |
| --- | --- | --- | --- |
| Crash during a paper order ticket (`approve`) | Appends "approved" + "placed" and writes `state/broker.json` (`ticket.py:806-809`), then writes `portfolio.json` (`apply_fill`, `ticket.py:811`), then re-reads and writes the fill log (`log_fill`, `ticket.py:813`). A crash after the first write leaves "placed" with no position; a re-run says DONE and never repairs it. | One intent ID per order; the ledger entry and portfolio change written as one record (or a journal replayed on start); a start-up check that every "placed" paper order has its fill. | none |
| Crash during a live ticket | `approve` records "approved" (`ticket.py:823`) and prints the `place_order` call (`ticket.py:824-829`); the order itself is placed by Claude through Kite MCP, outside the code. A crash before `result` leaves "approved" forever; `status_of` then blocks re-approval (`ticket.py:566-568`), which is safe. | Same, plus reconciliation with Kite `get_orders` by `tag` before anything else today (REQ-REC-02). | `test_live_yes_prints_the_exact_kite_call_then_the_exit_legs` (happy path only) |
| Duplicate run: `approve` twice | Second run refused: fingerprint + day already has a record (`ticket.py:537-543`, `566-569`). | Keep. | `test_paper_yes_is_a_local_simulated_fill` (partly) |
| Duplicate run: `fill` twice, or `result` then its fill | `cmd_fill` (`ticket.py:909-919`) has no guard: a second BUY fill adds a second lot and debits cash again. `cmd_result` (`ticket.py:861-892`) is refused on a retry (latest record is no longer "approved"), which also blocks the documented second `result` with fill numbers (`ticket.py:889-891`), pushing the owner to the unguarded `fill`. | Reject a fill whose (date, symbol, side, qty, price, source id) already exists; allow exactly one fill update per placed order. | none |
| Duplicate run: two watches for one symbol | Task Scheduler `MultipleInstancesPolicy=IgnoreNew`; two different tasks for one symbol would both write `trader-in/entry-SYM.json` non-atomically (`entry.py:983-990`). | Lock file per symbol and atomic write. | none |
| Stale watchlist | `entry.py watchlist` reads `trader-in/watchlist.json` with no age check (`entry.py:1322-1334`); its `as_of` ("2026-12-04 close") is never compared to today. | Refuse (or loudly warn) when `as_of` is not the previous trading day's close. | none |
| Stale price for risk / fill | Risk treats a price up to 15 min old as fresh (`check.py:105`, `697`) and, when no fresh price exists, still measures from the old price labelled "stale price" (`check.py:792-793`). A Kite `get_ltp` file is labelled "Kite, live" whatever its `time` (`ticket.py:196-217`, `588-592`) and prices the paper fill (`ticket.py:799-801`). | Age check on every input (REQ-DATA-02): block entries on a stale quote; label the age on the ticket. | none for the LTP file; `check.py` stale path unverified by a test name |
| Expired broker session | No code calls Kite; Claude does. If `get_ltp` fails, the live ticket prints "NOT FETCHED" (`ticket.py:595-596`) but `approve` still records the yes. `result --status failed` exists. | Live approve refused without an LTP younger than N seconds. | none |
| Laptop asleep at 09:29 | `WakeToRun` + `StartWhenAvailable` wake or start it late; the watch catches up (`entry.py:1116-1186`). A late trigger still exits 0 and the pop-up says "ENTRY TRIGGERED" with no age (`trader-in/watch-entry.cmd`, last `if` line). Task logon type is `InteractiveToken`: if the user is signed out (for example after an update restart) the task does not run at all. | Pop-up states the trigger time and "LATE" when older than one bar; missed-start detection; consider "Run whether user is logged on or not". | none |
| Disk full | Writers raise `OSError`, which `ticket.py:1084-1089` does not catch (only `TicketError`): a traceback, exit 1, and the temp file may be left. The archive fails and pops up (`archive-daily.cmd`). | Catch `OSError` in every `main`, say which file failed, never leave a half-updated pair. | none |
| Corrupt JSON | Order path fails closed with a clear message (`ticket.py:336-340`, `check.py:519-524`, `entry.py:1330-1331`). Dashboard falls back to PAPER (`serve.py:137-140`). | Keep. | `test_dashboard` covers the dashboard; none for the ticket |
| Malformed `"paper"` value | `null`, `0`, `""`, `[]` are falsy: `ticket.py:794`, `check.py:675`, `size.py:984` go LIVE; the dashboard shows PAPER because it tests `is False` (`serve.py:141`). | Strict parse, one function, fail to paper with a warning. | none (BRQ-ENG-01) |

## 4. Findings summary
| ID | Pri | Type | Title | Area | Effort |
| --- | --- | --- | --- | --- | --- |
| BRQ-ENG-01 | P0 | Fix | Paper flag read by truthiness: a malformed value turns the tools live while the dashboard shows PAPER | india-broker | S |
| BRQ-ENG-02 | P1 | Fix | `ticket.py fill` is not idempotent and `result` cannot record a later fill: a retry doubles a paper position | india-broker | S |
| BRQ-ENG-03 | P1 | Fix | Paper approve is three separate writes with no recovery | india-broker | M |
| BRQ-ENG-04 | P1 | Fix | No age check on the Kite LTP file or the watchlist; 15-minute "fresh" prices drive risk | india-risk | S |
| BRQ-ENG-05 | P1 | Fix | Scheduled watches cannot report failure: "no trigger" and "crashed" share exit code 1, no alert | operations | S |
| BRQ-ENG-06 | P1 | Fix | Suite not green, not isolated, and the Python 3.8 promise is never executed | tests | S |
| BRQ-ENG-07 | P2 | Fix | Duplicated helpers have drifted: scanner rounds "up" one tick low; banker's rounding in two copies | india-scanner | S |
| BRQ-ENG-08 | P2 | Fix | Non-atomic writes and unlocked read-modify-write outside the order path | india-entry | S |
| BRQ-ENG-09 | P2 | Fix | Archive skips unreadable files silently and still reports "every checksum matches" | india-dashboard | S |
| BRQ-ENG-10 | P2 | Fix | Late triggers are announced as fresh in the pop-up | operations | S |
| BRQ-ENG-11 | P2 | Fix | Uncaught `OSError` in tool `main`s (disk full, locked file) | india-broker | S |

## 5. Findings

### BRQ-ENG-01 Paper flag read by truthiness: a malformed value turns the tools live while the dashboard shows PAPER
- **Priority / Type / Effort:** P0 / Fix / S
- **Problem (evidence):** `ticket.py` reads `trader-in/config.json` raw (`ticket.py:736`, no defaults merged) and branches on `if cfg.get("paper", True):` (`ticket.py:794`, also `612`, `649`, `864`, `900`, `916`, `957`). `check.py:675` (`if not c.get("paper", True)`) and `check.py:1089`, and `size.py:984` (`bool(cfg.get("paper", True))`) do the same. So `"paper": null`, `0`, `""`, `[]` or `{}` select the LIVE branch, which prints the exact Kite `place_order` call (`ticket.py:826-829`). The dashboard decides differently: LIVE only when `cfg.get("paper") is False` (`india-dashboard/serve.py:141`), so for the same file it shows "PAPER". The dashboard also honours `trader-in/mode.json` (`serve.py:120-136`), which no tool reads: a `mode.json` saying `live` shows "LIVE, REAL MONEY" while the tools paper-trade, and the reverse. No test feeds a bad `paper` value (`test_repo.test_paper_trading_is_the_default` only checks the example file).
- **Why it matters:** Paper-first is the yardstick's first safety line; a hand-edit typo must never produce an executable live instruction, and the screen the owner trusts must never disagree with the tool that acts.
- **Requirement:** The pack shall resolve the lane with one shared function that returns LIVE only for the JSON literal `false` (later: a valid, unexpired `mode.json` per REQ-TOG-02) and PAPER with a visible warning for anything else; every tool and the dashboard shall use that function.
- **Acceptance:**
  1. Given `config.json` with `"paper"` set to each of `null`, `0`, `""`, `"false"`, `[]`, `{}` and missing, when `ticket.py approve` runs on a PASS order with a yes, then it takes the paper branch, prints "PAPER", and prints no `place_order` call; `check.py` reports `"paper": true`; the dashboard Mode panel shows PAPER with the warning.
  2. Given `"paper": false`, then all four (ticket, check, size, dashboard) report LIVE, and a test asserts the four agree for every value above.
- **Links:** sharpens REQ-SAFE-02 (fail closed; ETA W3) and REQ-SAFE-01; more urgent than its ETA because the fix is an hour and the hole exists today. REQ-TOG-02 (mode.json) must land in the same shared function. -> SEC.

### BRQ-ENG-02 `ticket.py fill` is not idempotent and `result` cannot record a later fill: a retry doubles a paper position
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** `cmd_fill` (`ticket.py:909-919`) calls `apply_fill` and `log_fill` with no duplicate check; a second identical BUY appends a second lot (`ticket.py:680-687`) and debits cash again. `cmd_result` (`ticket.py:861-892`) checks only that the latest record is "approved" (`ticket.py:867-869`); after it appends the "placed" row, `latest()` returns that row, so a retry is refused (good); but a `result --status placed` without fill numbers followed by another `result` is refused too, so the documented second call (`ticket.py:889-891`) cannot happen and the owner falls back to `fill`, which is unguarded. Paper broker IDs are `PAPER-<day>-<index>` (`ticket.py:808`), not unique across two orders files on one day.
- **Why it matters:** The paper record is the evidence for the promotion gate; a doubled fill fakes a position and a P&L, and Claude retries tool calls.
- **Requirement:** The pack shall record each fill at most once per intent ID (REQ-SAFE-03) and refuse a repeated fill with the same (day, symbol, side, qty, price, source) unless `--again` is given with a reason.
- **Acceptance:**
  1. Given a recorded `fill --symbol RELIANCE --side buy --qty 30 --price 1227.8`, when the same command runs again, then it exits 1 with "already recorded", `portfolio.json` and `state/broker.json` are byte-identical to after the first run.
  2. Given a live approval, `result --status placed --broker-id X` and later `result --filled-qty 30 --filled-price 1227.8` for the same approval records one placed row and one fill.
- **Links:** REQ-SAFE-03 (ETA W3): add these two cases to its acceptance. -> EXE for fill-price source.

### BRQ-ENG-03 Paper approve is three separate writes with no recovery
- **Priority / Type / Effort:** P1 / Fix / M
- **Problem (evidence):** `cmd_approve` paper branch writes `state/broker.json` (`ticket.py:806-809`), then `portfolio.json` (`ticket.py:811-812`), then reloads and rewrites `state/broker.json` (`log_fill`, `ticket.py:813`, `710-720`). A crash, a disk-full error or a locked file between them leaves "placed" with no position (or a position with no fill row). On re-run `status_of` reports DONE (`ticket.py:569`) and nothing detects the gap. The paper fill price falls back to the plan's entry when no price is given (`ticket.py:802-803`), which is a perfect fill. -> EXE.
- **Why it matters:** Paper results must be reproducible from the record; a silently missing position changes the next day's risk check and the journal.
- **Requirement:** The pack shall write each paper order as one append-only ledger event from which portfolio and fill log are derived (or replayed), and shall detect on start any "placed" order without a matching fill.
- **Acceptance:**
  1. Given a test that raises after the first write in `cmd_approve`, when `ticket.py show` (or a start-up check) runs next, then it reports "order N placed without a fill" and offers the repair; after repair, portfolio and log equal a clean single run.
- **Links:** REQ-PAPER engine (W4-W6), REQ-REC-01, REQ-REC-02, REQ-SAFE-03. Until the paper engine lands, the start-up check alone is S.

### BRQ-ENG-04 No age check on the Kite LTP file or the watchlist; 15-minute "fresh" prices drive risk
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** `load_kite_ltp` keeps `time` (`ticket.py:207-208`) but `kite_lookup` and `ltp_line` never read it; any `--kite-ltp` file is shown as "Kite, live, get_ltp" (`ticket.py:592`) and prices the paper fill as "Kite, live" (`ticket.py:799-801`). `entry.py watchlist` uses `trader-in/watchlist.json` without comparing its `as_of` to today (`entry.py:1322-1334`). `check.py` treats prices up to `FRESH_MINUTES = 15` as fresh (`check.py:105`, `697`) and, with no plan entry and no fresh price, measures the order from the old price labelled "stale price" (`check.py:792-793`) instead of blocking. `size.py:84` repeats the 15-minute rule.
- **Why it matters:** A 15-minute-old price in an ORB trade is a different trade; sizing and max-loss from it understate or overstate the written limits.
- **Requirement:** The pack shall reject, for a new entry, any price input older than a configured limit (default 90 s Yahoo, 10 s broker) and any watchlist whose `as_of` is not the last trading day's close, and shall print the age on every ticket.
- **Acceptance:**
  1. Given a Kite LTP file with `last_trade_time` 20 minutes before `--now`, when `ticket.py show` runs, then the ticket says "Kite LTP 20 min old: not used" and a paper approve without `--fill-price` exits 1.
  2. Given `watchlist.json` with `as_of` "2026-12-01 close" and `--now 2026-12-07T04:00Z`, `entry.py watchlist` exits 1 naming the date.
  3. Given a MARKET entry with only a 16-minute-old price, `check.py` returns BLOCK, not PASS with "stale price".
- **Links:** REQ-DATA-02 (P0, W3): these are three concrete fixture cases for its acceptance; the 15-minute constant is looser than REQ-DATA-02's 10 s / 90 s. -> RSK, EXE.

### BRQ-ENG-05 Scheduled watches cannot report failure: "no trigger" and "crashed" share exit code 1, no alert
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** `entry.py watch` returns 1 for no trigger, expiry, market closed, 5 failed reads and `--until` (`entry.py:1134`, `1153`, `1183`, `1186`); an uncaught exception also exits 1. `trader-in/watch-entry.cmd` pops up only when `RC==0`; every other outcome goes silently to `trader-in/logs/watch-SYM-DAY.log`. Both entry tasks run with `LogonType=InteractiveToken` (schtasks XML): if the user is signed out at 09:29 they do not run, and "Last Result 267011" (never ran) is not checked by anything. `archive-daily.cmd` does alert on failure (good model).
- **Why it matters:** Paper evidence collection starts Monday; a watch that died at 09:31 looks identical to a quiet day, so missed signals bias the sample.
- **Requirement:** The pack shall use distinct exit codes (0 triggered, 1 no trigger, 2 usage, 3 data failure, 4 crash) and alert on any code of 2 or more, and shall record each scheduled run (start, end, code) in one log the dashboard shows.
- **Acceptance:**
  1. Given a provider that fails 5 times, `entry.py watch` exits 3 and `watch-entry.cmd` raises a pop-up "watch FAILED"; a test runs the loop with a fake provider for each code.
  2. Given a task that has not run by 09:45 on a trading day, the dashboard health panel shows it red.
- **Links:** REQ-REC-01 (states), REQ-PILOT-11/12 (later); REQ-OPS-07 (awake machine) does not cover signed-out sessions. -> CCH for the habit of reading the log.

### BRQ-ENG-06 Suite not green, not isolated, and the Python 3.8 promise is never executed
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** Re-run 2026-12-04: 407 tests, 1 error, `test_repo.Repo.test_no_us_pack_paths_left_in_the_skills` opens `india-scanner/__pycache__` (`tests/test_repo.py:87`). Tests read the real `trader-in/universe.txt` and write `trader-in/fo_list.txt` (REQ-MAINT-06). `test_every_tool_runs_on_python_3_8` (`tests/test_repo.py:92-106`) is a substring grep over the 11 skill folders only (not `india-dashboard/`, `SKILLS` at `test_repo.py:8-10`); the machine has Python 3.13 and 3.11 only (`py -0`), so nothing has run on 3.8. The broker tool, the most dangerous file, has 20 test methods (`tests/test_broker.py`) and none for a bad `paper` value, a repeated fill, or a failed write.
- **Why it matters:** A red suite trains the owner to ignore red; an untested 3.8 claim breaks on the first older machine.
- **Requirement:** The pack shall run green on Windows from a clean clone, in a temp working folder, and shall be executed under Python 3.8 (and the current version) before each merge.
- **Acceptance:**
  1. `python -m unittest discover -p "test_*.py"` in `tests/` reports 0 errors and 0 failures on Windows with `__pycache__` present.
  2. A guard test fails if any test creates or modifies a file under the repo's `trader-in/`.
  3. The suite passes under a Python 3.8 interpreter (local `py -3.8` or a CI matrix), including `india-dashboard/`.
- **Links:** REQ-MAINT-01 (P0, W1), REQ-MAINT-06; adds the 3.8 execution, which no REQ covers.

### BRQ-ENG-07 Duplicated helpers have drifted: scanner rounds "up" one tick low; banker's rounding in two copies
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** Copies (AST compared 2026-12-04): `tick_size` in `alerts.py:149`, `ticket.py:265`, `size.py:304`, `exit.py:469` (Decimal), `check.py:419`, `scan.py:215`, `timemachine.py:308`; `round_to_tick` in the same 7 files with 6 distinct bodies; `session_rules` in 8 (`alerts.py:313`, `ticket.py:111`, `size.py:148`, `exit.py:250`, `check.py:263`, `scan.py:370`, `timemachine.py:140`, `entry.py:390`); `to_ist` and `parse_now` in 8; `cas_status` in 7; `NSE_HOLIDAYS` in `entry.py:103`, `exit.py:87`, `check.py:112`, `scan.py:126`, plus `timemachine.py:115` and `serve.py:48`. Sweeping every price 10.000-2599.999 in steps of 0.001: `scan.round_to_tick(p, "up")` returns one tick **below** an on-grid price (10.00 gives 9.99) in 55,000 cases, because `int(n - 1e-9)` truncates (`scan.py:237-238`); it feeds the lower circuit (`scan.py:257`). In "nearest" mode `alerts.py:172` and `scan.py:240` use Python's half-even `round` and disagree with the other five on exact half ticks (10.025 gives 10.02 vs 10.03). The money-path copies (ticket, size, check, exit, timemachine) agree on all three modes.
- **Why it matters:** Today the drift is in display and alert fields; the next rule change (tick table, holiday list) has to be made in up to 8 places and one will be missed.
- **Requirement:** Until REQ-CORE-01 lands, the pack shall have one test that imports every copy and asserts identical outputs on a price sweep and on every holiday date; REQ-CORE-01 then deletes the copies.
- **Acceptance:**
  1. A test sweeping 10.00-2600.00 in 0.001 steps over all `round_to_tick` copies and modes finds zero disagreements (fails today on `scan.py` "up" and `alerts`/`scan` "nearest").
  2. `scan.circuits(1000.0, 10)` returns `(1100.0, 900.0)`.
- **Links:** REQ-CORE-01 (W2): the equivalence test is the safety net for the refactor; REQ-CORE-02.

### BRQ-ENG-08 Non-atomic writes and unlocked read-modify-write outside the order path
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** Direct `open(path, "w")` on files other tools read: `entry.py:987` (`entry-SYM.json`, read by exit and the dashboard), `scan.py:1260` (watchlist), `scan.py:791`, `exit.py:1264` (exit plan), `news.py:737`, `insiders.py:559`, `timemachine.py:1255`, `results.py:824/838`. The atomic writers use a fixed `path + ".tmp"` (`ticket.py:347`, `check.py:1224`, `size.py:992`), so two processes writing the same file collide. `state/broker.json` is load-modify-write in `ticket.py` with no lock; two Claude sessions lose an update.
- **Why it matters:** A half-written plan or watchlist read at 09:30 is a wrong trade or a crash at the worst minute.
- **Requirement:** The pack shall write every `trader-in/` file through one atomic writer (unique temp name, flush, `os.replace`) and serialise writers of `state/*.json` with a lock file.
- **Acceptance:**
  1. Grep finds no `open(..., "w")` on a `trader-in/` path outside the shared writer.
  2. A test runs two `ticket.py fill` processes on one state file and both records are present.
- **Links:** REQ-CORE-01, REQ-SAFE-03.

### BRQ-ENG-09 Archive skips unreadable files silently and still reports "every checksum matches"
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** `archive.py:99-104` catches `OSError` per file, records `{"path", "error"}` in the manifest and continues; `verify_day` skips entries without `sha256` (`archive.py:147-148`); `cmd_run` prints "Verified: every checksum matches" and returns 0 (`archive.py:268-276`), so `archive-daily.cmd` raises no alert. A `journal.csv` held open by Excel at 16:00 would be missing from that day's archive without notice. No free-space check before zipping.
- **Why it matters:** The archive is the audit trail for the promotion gate; a silent gap is found only when it is needed.
- **Requirement:** The archive shall exit non-zero and name every skipped file when any file could not be read.
- **Acceptance:**
  1. Given a locked file in a temp working folder, `archive.py run` exits 1 and prints "skipped: <path> (<error>)"; `archive-daily.cmd` shows the failure pop-up.
- **Links:** REQ-STORE-01/05 (partial). Vote item 3.

### BRQ-ENG-10 Late triggers are announced as fresh in the pop-up
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** With `StartWhenAvailable`, a watch that starts after a wake evaluates the whole session and can return a trigger that happened long ago; `entry.py:1033-1036` writes "That was N minutes ago ... A late entry is a different trade" to the log only, and exits 0. `watch-entry.cmd` then shows "ENTRY TRIGGERED: SYM" with no time.
- **Why it matters:** The pop-up is the one thing the owner sees; a stale trigger invites a chased entry.
- **Requirement:** The watch shall return a separate code (or JSON field) for a late trigger, and the pop-up shall show the trigger time and "LATE, do not chase" when older than one bar.
- **Acceptance:**
  1. Given a replay started at 10:30 for a 09:40 trigger, the exit is the "late" code and the pop-up text contains "09:40" and "LATE".
- **Links:** REQ-OPS-03, REQ-PILOT-12. -> CCH, EXE.

### BRQ-ENG-11 Uncaught `OSError` in tool `main`s (disk full, locked file)
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** `ticket.py:1084-1089` catches only `TicketError`; `write_json` and `apply_fill` raise `OSError` on disk full or a locked file, giving a traceback and leaving `*.tmp`. Same pattern in the other tools' `main` (unverified one by one; spot-checked `ticket.py`, `check.py:1209-1228`).
- **Why it matters:** A traceback in the middle of a three-file update (BRQ-ENG-03) is the worst time to be unclear about what was written.
- **Requirement:** Every tool shall catch `OSError` in `main`, name the file, remove its temp file, and exit with a distinct code.
- **Acceptance:**
  1. Given a read-only `state/` folder, `ticket.py decline --index 1` prints "could not write trader-in/state/broker.json: ..." and exits non-zero with no `.tmp` left.
- **Links:** REQ-REC-01.

## 6. Votes
| Setup or change | Vote | Score /10 | Reason |
| --- | --- | --- | --- |
| ORB intraday setup (entry + exit + Time Machine gate) | revise (stay in paper) | 4 | From the code side the evidence chain is not yet trustworthy: no journal, paper fills can be priced at the plan or a stale LTP (BRQ-ENG-03/04), fills can double (BRQ-ENG-02). Keep collecting paper data only after BRQ-ENG-01/02 land. |
| Monday 2026-12-07 paper watches on CIPLA and KOTAKBANK | approve (paper-only practice) | 7 | They place nothing (`entry.py`, `watch-entry.cmd`), are well configured (wake, battery, single instance), and are a useful first test of the scheduler; check the logs afterwards because failures are silent (BRQ-ENG-05), and do not act on any trigger since both failed the gate. |
| Local dashboard and daily archive (uncommitted) | approve (commit now) | 7 | Read-only, loopback-only, atomic archive with checksums, 34 tests; uncommitted code is itself a risk with one commit in the repo. Follow with BRQ-ENG-01 (mode panel must match the tools) and BRQ-ENG-09. |
| Roadmap sequencing | revise | 6 | Sound order (core, preflight, safety before paper engine), but pull the S-sized safety fixes into W1: BRQ-ENG-01 (REQ-SAFE-02 core), REQ-MAINT-01, BRQ-ENG-02, and the BRQ-ENG-07 equivalence test before REQ-CORE-01 starts. |

## 7. Guidance and questions for the owner
- Keep `trader-in/config.json` absent or exactly `"paper": true` until BRQ-ENG-01 lands; never hand-edit that key to anything but `true`/`false`.
- After each scheduled day, open `trader-in/logs/` and read the last line of every log: "exit code 1" today can mean either "no trigger" or "crashed".
- Commit the uncommitted work on a branch now (REQ-MAINT-04); 2,000+ lines of dashboard, tests and docs exist only on one laptop disk.
- Stay signed in (lock, do not sign out) on trading mornings; the tasks run only in a signed-in session.
- Treat any paper fill recorded without `--fill-price` as suspect until BRQ-ENG-03/04 are fixed.
- Open questions: (1) Do you want the scheduled tasks to run when signed out (stores your Windows password with the task)? (2) Will the paper engine own the ledger, or should `ticket.py` get the append-only event log first? (3) Is a CI runner (for Python 3.8) acceptable, or local only?

## 8. Follow-up on earlier actions
First review.

## 9. Recommended order
1. BRQ-ENG-01: an hour of work that closes the only path to an unintended live instruction.
2. BRQ-ENG-06: a green, isolated suite is the base for every later change.
3. BRQ-ENG-02: stops doubled paper fills before the first paper trade on 2026-12-07.
4. BRQ-ENG-05: so Monday's and later watches report failure.
5. BRQ-ENG-04: freshness checks, as REQ-DATA-02 fixtures.
6. BRQ-ENG-07: the equivalence test, then REQ-CORE-01 removes the copies safely.
7. BRQ-ENG-03, BRQ-ENG-08, BRQ-ENG-11: one atomic writer and a recoverable paper ledger (with the paper engine).
8. BRQ-ENG-09, BRQ-ENG-10: archive and pop-up honesty.
