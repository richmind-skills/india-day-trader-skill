# India day trader operating runbook

Version: 1.0  
Written: 2026-12-04  
Timezone: India Standard Time (IST)

This runbook is the manual operating order for the India day-trader skills. It
keeps the default paper mode, long-only orders, and the configured trade and
loss limits. A signal, replay, or risk PASS is information for review; it is
not an order. Review every ticket. A live order needs the user's explicit
approval in the broker tool.

## Before the first session

- Install the eleven skills and open a new Claude Code session. Confirm that
  `/india-scanner`, `/india-news`, `/india-entry`, `/india-exit`,
  `/india-timemachine`, `/india-risk`, `/india-budget`, `/india-broker`,
  `/india-alerts`, `/india-analyst`, and `/india-insiders` are available.
- Confirm the working data folder is local, the mode is paper, and the daily
  trade limit is two while learning. Do not copy real credentials into chat,
  the repository, or the journal.
- Keep the machine on AC power during market hours. Confirm the configured
  no-sleep and scheduled-task behavior before relying on unattended watches.
- Use the broker's own quote, candle, and instrument data for a trade when
  available. Yahoo data is for scanning. If the source or freshness of trade
  data is unclear, stop and resolve it before considering an entry.

## Intraday routine

### Previous evening

1. Run `/india-scanner daily`, starting with the NIFTY 50. Review the scan
   rather than treating its output as an instruction.
2. Check the results calendar with `/india-analyst` and review relevant PIT,
   bulk, and block deals with `/india-insiders`.
3. Build a watchlist of 5 to 10 names. Write one concrete reason beside each
   name. Drop names with a scheduled event that conflicts with the plan.
4. Preserve the scan and notes in the local `trader-in/` working folder.

### Morning checks, 08:30 to 09:15

1. Confirm the NSE session is open and is not a holiday. Check the watchlist,
   data connections, machine power, and current trading mode.
2. Log in to the broker yourself. Never automate or share the broker password,
   PIN, or one-time code.
3. At about 08:45, run `/india-news` on the watchlist. Remove names with
   results, board meetings, regulatory orders, or other material events that
   make the setup unsuitable.
4. From 09:15 to 09:30, take no new entry. Let the opening range form.

### Scan and watch, about 09:35 to 11:00

1. At about 09:35, run `/india-scanner orb` on the filtered watchlist. A
   second scan around 10:15 is optional. Shortlist no more than two or three
   names.
2. Start `/india-entry watch <SYMBOL> --every 30 --until 11:00` for each
   shortlisted name, or use `/india-entry watchlist`. Check each completed
   five-minute candle a few seconds after its close. Do not poll randomly
   inside an unfinished candle.
3. Interpret the result correctly:
   - `WAITING` means no trigger has been recorded yet. Continue only while
     the watch, session, and data remain healthy.
   - `TRIGGERED` means the completed candle met the recorded entry condition.
     Compare its source time with the current time and confirm the candle with
     broker data before considering a ticket.
   - If a trigger is more than one candle old, record it as `LATE`, preserve
     its original signal time, and do not chase it.
   - `EXPIRED` means the entry condition did not trigger in its valid window.
   - `NO DATA`, a read error, a stopped process, or a missing log is a data or
     process failure. It is not a no-trigger result. Stop the watch, check the
     source and logs, and resume only after data has recovered and the signal
     is still timely.
4. Stop watching when the daily trade limit is reached or at about 11:00.
   Never make up a missed check by acting on a stale signal.

### For each timely trigger

Run the following chain once for that trigger, in this order:

1. Recheck news and corporate events for the name.
2. Run `/india-exit` and save an entry, stop, target, and flat-by plan.
3. Run `/india-timemachine`. Skip when net average R is negative or the
   history has fewer than about 20 firings. A replay is historical evidence,
   not a prediction.
4. Run `/india-budget` to calculate quantity and rupee risk.
5. Run `/india-risk`. A BLOCK, missing verdict, stale input, or unresolved
   data conflict means no new entry. Do not bypass the block.
6. Write the reason for taking or skipping the trigger in the journal before
   preparing a ticket. Check that estimated charges are well under 10 percent
   of planned risk; otherwise skip.
7. Review `/india-broker`'s exact order, side, quantity, price type, product,
   stop, target, mode, and risk result. Keep paper mode on. Do not submit a
   live order without the user's explicit approval for that exact order.

Trade NIFTY 50 names first. Prefer a 1.5R to 2R target when the replay
supports it. Respect the 09:30 to 14:45 entry window. Never move a stop down.
If a position is open, a stop may move up only when the written plan permits
it.

### While a position is open

- Check `/india-alerts check` every one to two minutes from the confirmed fill
  until flat-by. Confirm that the alert source and timestamp are current.
- If the watcher, machine, broker connection, or market data fails, treat the
  position as requiring attention. Restore the connection and check the actual
  broker position and open orders; do not assume a stop or alert fired.
- Close all intraday equity positions by 15:10 IST from December 7, 2026.
  For sessions from August 3 through December 6, the flat-by time for
  closing-auction stocks was 15:00 IST. Use `/india-broker flatten` if
  anything remains open, and verify the
  resulting order and position state. Do not rely on the broker's later
  automatic square-off.

### After close

- Record every trigger, whether taken or skipped, in `trader-in/journal.csv`.
  Include the actual signal time, plan, fill or skip reason, exit, charges,
  net result, rule adherence, any override, urge or lesson where known. Do
  not infer a missing fact; leave it blank and explain the gap.
- Reconcile recorded fills and positions against the broker's actual state.
- Review the day's logs and data freshness. Record failures separately from
  quiet watches and no-trigger outcomes.

## Weekly review

Review results by setup, including taken and skipped triggers, net R after
charges, win rate, slippage, adherence, overrides, and data or process
failures. Retire or change a setup only through the documented evaluation
process; preserve the old variant and its evidence.

Until coded weekly controls exist, stop for the week after three losing days.
Do not raise limits to recover losses.

## Swing routine

Swing work is separate from the intraday entry watch. In the evening, scan,
review events and results, write the thesis and holding plan, and review GTT
orders. In the morning, check overnight gaps, news, actual holdings, and GTT
status, then update the plan if needed. Do not run an intraday watch for a
swing position; check the broker-held stop and target orders.

## Daily completion record

| Date | Session check | Watchlist | Entry checks | Trades / skips journaled | Positions reconciled | Issues and follow-up |
| --- | --- | --- | --- | --- | --- | --- |
|  |  |  |  |  |  |  |

The runbook document is only the procedure. REQ-OPS-02 is accepted after the
routine has been followed for five consecutive trading days and every trigger
has a journal row.

## Operating schedule reference (REQ-OPS-10)

All times are IST on NSE trading days unless stated. Until a planned skill exists
(for example `/india-paper`, `mode.py`, `/india-profile`, `/india-allocate`,
`/india-autopilot`, `/india-swing`), skip that step or perform it manually.

### Intraday day: order of execution

| Order | Time (IST) | Skill / step | Frequency | Output | Human |
| --- | --- | --- | --- | --- | --- |
| E1 | Previous evening, after 18:00 | `/india-scanner daily` (NIFTY 50 first, later NIFTY 500) | Once a day | `watchlist.json` | Review list |
| E2 | Previous evening | `/india-analyst` results calendar for watchlist names | Once a day | Event flags | - |
| E3 | Previous evening | `/india-insiders` (PIT, bulk and block deals) | Once a day | Context notes | - |
| E4 | Previous evening | Shortlist 5-10 names with a reason each; drop event names | Once a day | Watchlist | Yes (until auto) |
| M1 | 08:15 | Autopilot starts (Task Scheduler, once built) | Once a day | State file, heartbeat | - |
| M2 | 08:30 | NSE holiday check; stop for the day if closed | Once a day | - | - |
| M3 | 08:30 | `preflight` and broker reconciliation (`mode.py status`) | Once a day | PASS / BLOCK | - |
| M4 | 08:30-09:00 | Broker login (Kite) | Once a day | Session | **Yes, always** |
| M5 | 08:45 | `/india-news` on the watchlist; drop names with results, board meetings, regulatory orders | Once | Filtered watchlist | - |
| M6 | 08:50 | `mode.py arm shadow` or `arm live` (only after the promotion gate) | Once | `mode.json` | **Yes** |
| O1 | 09:15-09:30 | No action; tape recorder on (feed A or B) | Continuous | `tape/<date>/` | - |
| O2 | About 09:35 | `/india-scanner orb` on the watchlist (optionally again at 10:15) | 1-2 times | Shortlist of 2-3 | - |
| O3 | 09:35 to trigger, trade limit or about 11:00 | `/india-entry watch` per shortlisted stock, a few seconds after each 5-minute candle closes | Every 5 minutes per stock | `entry-<SYM>.json` | - |
| T1 | On each trigger | `preflight` | Per trigger | PASS / BLOCK | - |
| T2 | On each trigger | `/india-exit plan` | Per trigger | `plan.json` | - |
| T3 | On each trigger | `/india-timemachine run` (gate: net avg R >= 0 and >= 20 past firings) | Per trigger | `timemachine.json` | - |
| T4 | On each trigger | Confidence score | Per trigger | Tier, expected R | - |
| T5 | On each trigger | `/india-allocate` (when several candidates) | Per trigger batch | `allocation.json` | - |
| T6 | On each trigger | `/india-budget` | Per trigger | `orders.json` | - |
| T7 | On each trigger | `/india-risk` | Per order | PASS / BLOCK | - |
| T8 | On each trigger | Paper lane: `/india-paper submit` (always) | Per order | Paper ledger | - |
| T9 | On each trigger, when armed | Live lane: `/india-broker` ticket, typed yes, Allow once card, then exit legs (SL-M + LIMIT) at the broker | Per order | Broker order | **Yes, per live order** |
| P1 | From fill to flat-by | `/india-alerts check` (and paper `tick`) | Every 1-2 minutes | Alerts, paper fills | - |
| P2 | 12:00 | `/india-news` on open positions | Once | - | - |
| C1 | 15:00 (CAS before 2026-12-07) / 15:10 (all equity from 2026-12-07) | `/india-broker flatten` (both lanes) | Once, if open | Exit orders | Yes for live |
| C2 | 15:12 / 15:25 | Broker square-off deadline (safety net only) | - | - | - |
| A1 | 15:45 | `/india-paper report --day`, journal rows | Once a day | Report, journal | - |
| A2 | 16:00 | Archive to `TRADER_ARCHIVE` (`india-dashboard/archive.py run`, later `/india-paper archive`) | Once a day | Archive, manifest | - |
| A3 | 16:15 | Dashboard snapshot (C1) and private report artifact | Once a day | Snapshot | Read (optional) |
| A4 | 16:30 | Autopilot stops; `mode.json` expires to paper | Once a day | Log | - |
| A5 | After close | Fill in `why` and `lesson` in the journal | Once a day | Journal | Yes, 10 min |

### Swing day: order of execution

| Order | Time (IST) | Skill / step | Frequency | Human |
| --- | --- | --- | --- | --- |
| S1 | After 18:00 | `/india-scanner daily`, `/india-analyst`, `/india-insiders` | Once a day | - |
| S2 | After 18:00 | `/india-swing` plans: entry, stop, target, thesis, invalidation; confidence and `/india-allocate` at portfolio level | Once a day | Review |
| S3 | After 18:00 | `/india-budget`, `/india-risk` (swing lane) | Per plan | - |
| S4 | After 18:00 or before 09:00 | GTT orders prepared (live: placed after yes) | Per plan | Yes for live |
| S5 | 09:00-09:15 | News and gap check on held positions; reconcile GTTs with the broker | Once a day | - |
| S6 | After 09:30 | Entries for plans still valid (no entries in the first 15 minutes) | Per plan | Yes for live |
| S7 | After close | Paper swing lane update (fills at next open when gapped), report, archive | Once a day | - |
