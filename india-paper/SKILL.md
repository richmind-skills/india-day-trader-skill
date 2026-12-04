---
name: india-paper
description: >-
  Paper trading simulator and event-sourced ledger for Indian NSE and BSE cash
  equities. Zerodha has no paper account, so this skill runs the exact same
  signals, market rules, risk checks, and charges as live trading while keeping
  all simulated orders and fills strictly local (`executable: false`, never
  calling Kite order tools and never placing a live trade without your explicit
  yes in `/india-broker`). Models realistic decision latency, slippage in
  ticks, limit trade-through and partial fills, SL-M gaps, stop-first bar
  ambiguity, circuit freeze / halt stuck states, flat-by exits, tape recording,
  ledger-reconciled portfolio state, daily/weekly reports, and generated
  journal rows. Use when the user asks to "paper trade", "submit to paper",
  "tick paper", "run paper feed", "paper status", "paper report", or
  "archive paper day".
argument-hint: "[submit | tick | run | status | report | archive]"
---

# india-paper

**Safety rule:** Paper trading never produces an executable broker order (`executable: false`) and never places a real order. Live trades require a separate armed lane and your explicit typed `yes` in `/india-broker`. Education and tooling, not financial advice.

Zerodha has no native paper account, so `india-paper` runs locally under `trader-in/paper/` using the exact same rules, preflight gates, risk verdicts, dated brokerage/tax tables, and market session cut-offs as live trading. No real money is ever risked here, and `/india-broker` still requires your explicit `yes` for any live order.

`${CLAUDE_SKILL_DIR}` below is this skill's folder.

```bash
python3 "${CLAUDE_SKILL_DIR}/paper.py" submit --from-orders trader-in/orders.json --from-risk trader-in/state/risk.json --now "2026-10-19 09:50"
python3 "${CLAUDE_SKILL_DIR}/paper.py" tick --ltp trader-in/broker/RELIANCE-ltp.json --source kite-mcp --now "2026-10-19 09:51"
python3 "${CLAUDE_SKILL_DIR}/paper.py" tick --bars tests/fixtures/shared/RELIANCE-60d5m.json.gz --source offline --now "2026-10-19 15:10"
python3 "${CLAUDE_SKILL_DIR}/paper.py" run --source yahoo --every 30 --symbols RELIANCE --max-polls 1
python3 "${CLAUDE_SKILL_DIR}/paper.py" status --now "2026-10-19 10:30"
python3 "${CLAUDE_SKILL_DIR}/paper.py" report --day 2026-10-19 --write
python3 "${CLAUDE_SKILL_DIR}/paper.py" report --week --day 2026-10-23 --write
python3 "${CLAUDE_SKILL_DIR}/paper.py" archive --day 2026-10-19
```

## Feed routines

### Option A: Claude loop with connected broker MCP (`/loop 1m`)

When live broker quotes are connected through Kite MCP:
1. Call `get_ltp` for open paper positions and active pending orders, saving the JSON response under `trader-in/broker/` (never type passwords or API secrets into chat).
2. Run `python3 "${CLAUDE_SKILL_DIR}/paper.py" tick --ltp trader-in/broker/<file>.json --source kite-mcp` every minute; quote age is checked automatically by preflight.
3. Snapshots are recorded under `trader-in/tape/<date>/` when `paper.record_tape` is enabled.

### Option B: Standalone Python feed (`yahoo` indicative or `kite-files`)

For unattended replays or delayed fallback:
- Run `paper.py run --source yahoo --every 30 --symbols RELIANCE,TCS` (never polls faster than `config/settings.json -> paper.poll_seconds`, minimum 30 s). Every price, ledger event, and report line from Yahoo carries `"indicative"`.
- Scheduled runs enforce the data-source permission gate (`india_core/data_sources.json`).

## What it reads and writes

| file | role |
| --- | --- |
| `config/settings.json` | reads `paper` (`enabled`, `price_feed`, `poll_seconds`, `fill_model`, `ledger_dir`, `record_tape`, `tape_dir`) |
| `trader-in/STOP` | kill switch: blocks new paper `submit` entries while exits (`tick`, `flat_by`) continue |
| `trader-in/paper/ledger.jsonl` | append-only event log (`signal`, `risk_decision`, `order_intent`, `acknowledgement`, `fill`, `cancel`, `replace`, `position`, `charges`, `exit`) |
| `trader-in/paper/portfolio.json` | cash, open/stuck positions, pending orders, closed trades; verified and rebuilt from the ledger on every event |
| `trader-in/paper/reports/<date>.md` | daily report (`data`, `signals`, `trades`, `day`, `incidents`) and weekly per-setup summary + equity curve |
| `trader-in/journal.csv` | generated trigger journal preserving manual `why`, `lesson`, `urge`, `override`, and `rule_adherence` columns |
| `trader-in/tape/<date>/` | recorded snapshots and candles compressed with gzip after close |
