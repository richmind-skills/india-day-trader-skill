# Experiments and Variant Log

Every strategy, filter, exit, entry, interval, or cost variant tested out of
sample is logged here, one change at a time, with its date, setup, parameter
changed, sample size, and result (`REQ-EVAL-05`). Board context packs count
total variants tried per setup to guard against data snooping (`BR-2026-12-04-09`).

## Registry

| ID | Date | Setup | Category | Variant | Trades | Net Avg R | Profit Factor | Decision | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| EXP-001 | 2026-12-04 | orb | baseline | Default 15m ORB, 1R target, or-mid stop, 2s latency, 1-tick slip | 27 | -0.058 | 0.92 | baseline-only | Thin pre-cost edge (+0.047 R) turns negative after Zerodha MIS charges on 56-day fixture |
