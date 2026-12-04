# Maintenance log (REQ-MAINT-07)

Record every daily, weekly, monthly, quarterly, yearly, and event maintenance
check from `docs/requirements.md` section 20.7.

## Recurring cadence summary

- **Daily (D1-D3):** check logs/heartbeat, confirm archive manifest verified,
  confirm `mode.json` expired to paper.
- **Weekly (W1-W6):** run `python tests/run_isolated.py`, check data sources,
  check disk/Drive usage (< 80%), review override/kill-switch log, clear stale
  `trader-in/` temp files after archiving, sync `docs/requirements.md`.
- **Monthly (M1-M8):** verify NSE tick/session/CAS/price-band/square-off rules,
  verify broker charges, verify MCP/order-tool approvals, run secret scan,
  calibrate fill model, review OS/Python updates, test archive restore, review
  experiments log.
- **Quarterly (Q1-Q6):** failure drill, SEBI/exchange/broker rule check,
  promotion-gate review, profile review, roadmap/requirements sync, dependency
  check.
- **Yearly (Y1-Y5):** load next year's NSE holiday list, export live records
  for CA after 31 March, full yearly board review, archive retention check,
  broker/data/cloud cost check.

## Log

| Date | ID | Task | Result | Follow-up |
| --- | --- | --- | --- | --- |
| 2026-12-04 | M1 | Verified NSE CAS/session rules and 2026-12-07 transition | Pass; `india_core/market_rules.json` updated (`cas-2026-12-07`) | Re-check NSE circulars monthly |
| 2026-12-04 | M2 | Verified Zerodha cash equity charges | Pass; `india_core/charges.json` updated (`zerodha-cash-2026-12-04`) | Verify IPFT/DP notes in `REQ-CORE-02` |
| 2026-12-04 | D2 | Initial daily archive run (`archive.py`) | Pass; `2026-12-04` archived locally | Connect Google Drive for `TRADER_ARCHIVE` (REQ-SET-04) |
| 2026-12-04 | W1 | Run isolated test suite (`python tests/run_isolated.py`) | Pass; 423 tests green (both absent and populated `trader-in/`) | Re-run after each requirement batch |
