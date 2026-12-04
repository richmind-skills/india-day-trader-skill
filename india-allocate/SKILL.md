---
name: india-allocate
description: >-
  Risk-first portfolio allocator and candidate confidence scorer for Indian
  NSE/BSE equities. Scores every candidate with small-sample shrinkage,
  assigns an uncertainty-based confidence tier (`none`, `low`, `medium`,
  `high`), enforces downgrade-only agent judgement and calibration gating, and
  sizes multiple candidates sequentially inside per-stock, sector, open-risk,
  daily budget, cash-buffer, cost-share, and live limits (`allocation.json`).
  Never places orders or overrides your explicit yes in `/india-broker`;
  education and tooling, not financial advice. Use when ranking multiple trade
  candidates, scoring setup confidence, or allocating a day's risk budget.
argument-hint: "[allocate | score | downgrade | calibration]"
---

# india-allocate

**Safety rule:** Allocation only writes proposed allocations to
`trader-in/allocation.json` for `/india-budget` and `/india-risk`. It never
places orders, never raises limits automatically, and never bypasses your
explicit `yes` in `/india-broker`. Education and tooling, not financial advice.

Runs after setup scoring and before `/india-budget` and `/india-risk`: drops
`none` and `low` confidence tiers, sizes by `risk = base_risk * multiplier`
(`medium: 0.6`, `high: 1.2`), applies hard portfolio caps sequentially downward,
ranks candidates by expected net INR, and leaves unallocated budget in cash.

`${CLAUDE_SKILL_DIR}` below is this skill's folder.

```bash
python3 "${CLAUDE_SKILL_DIR}/allocate.py" allocate --candidates trader-in/candidates.json --write
python3 "${CLAUDE_SKILL_DIR}/allocate.py" downgrade --symbol RELIANCE --current-tier high --new-tier medium --reason "earnings tonight"
python3 "${CLAUDE_SKILL_DIR}/allocate.py" calibration --stats trader-in/paper/tier-stats.json
```

## Scoring and rules enforced in code

- Shrinkage: `adjusted = measured * n / (n + k)` (default `k = 50`), so small samples cannot outrank proven history.
- Confidence tier (`none`, `low`, `medium`, `high`) comes from the lower end of the 80% uncertainty range over setup expectancy, Time Machine history, regime match, stock quality, cost share, event risk, and data freshness.
- AI/agent adjustments may downgrade by one tier with a written reason (`trader-in/state/confidence-adjustments.jsonl`); upgrades are rejected.
- Calibration sizing turns ON only with >= 30 trades per tier (`high > medium > low`) and switches OFF automatically if ordering breaks.
- Sequential caps apply in order, each only able to reduce size: per-stock capital cap, sector and correlated-group limits, open/daily risk budget, cash buffer, minimum order / cost-share rule, and `live_limits`.
- Optional quarter-Kelly stays locked below 200 calibrated trades and is always capped at the max tier multiplier; full Kelly is forbidden.
- Autonomy levels `0` and `1` never emit live execution tickets; level `3` and target-chasing risk increases are refused.

## Evidence fields recorded per candidate

- `measured_net_r` and `trade_count` (with `shrunk_setup_r`)
- `tm_net_r` (Time Machine net R history)
- `regime_score`, `stock_quality_score`, `cost_share_pct`
- `event_risk` and `data_stale` penalty flags
- `expected_net_r`, `range_80`, `tier`, `multiplier`, `caps_that_bit`, and `skip_reason`

## What it reads and writes

| file | role |
| --- | --- |
| `trader-in/candidates.json` | scored setup candidates with stop distance and evidence fields |
| `trader-in/profile.json` | capital, risk budget, and autonomy level (`0`, `1`, or `2`) |
| `trader-in/allocation.json` | ranked allocations, evidence, tiers, binding caps, and skip reasons |
| `trader-in/state/confidence-adjustments.jsonl` | append-only log of downgrade-only tier overrides |
