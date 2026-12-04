---
name: india-profile
description: >-
  Personal capital, goals, risk-limit generator, and monthly calibration
  progress tracker (`profile.json`) for NSE and BSE trading. Computes
  bootstrap realism checks from measured setup expectancy, enforces autonomy
  levels 0-2 (never raises risk to chase a return target and never modifies
  hard risk caps without explicit confirmation), and writes monthly progress
  and setup-demotion reports under `trader-in/reports/`. Always confirms
  changes with your explicit yes; education and tooling, not financial advice.
  Use when setting your trading profile, checking target realism, generating
  risk limits, or building monthly progress reports.
argument-hint: "[init | apply-draft | realism | limits | progress]"
---

# india-profile

**Safety rule:** A profile or return target can never raise risk limits
automatically, raise base risk to chase a shortfall, bypass your explicit `yes`
in `/india-broker`, or arm live trading. Education and tooling, not financial
advice.

Captures your capital, goals, drawdown limits, trading style split, and
autonomy level in `trader-in/profile.json`, evaluates realistic monthly profit
bands from your own measured net R history, and proposes safe candidate config
limits and `live_limits` for confirmation before saving.

`${CLAUDE_SKILL_DIR}` below is this skill's folder.

```bash
python3 "${CLAUDE_SKILL_DIR}/profile.py" init --capital-total 100000 --capital-trading 50000 --autonomy 1 --write
python3 "${CLAUDE_SKILL_DIR}/profile.py" realism --trades-per-month 40 --avg-risk 400 --target-inr 1600
python3 "${CLAUDE_SKILL_DIR}/profile.py" limits --confirm
python3 "${CLAUDE_SKILL_DIR}/profile.py" progress --month 2026-10 --write
```

## Interview fields (`profile.json`)

- `capital_total_inr`: total investment capital in INR
- `capital_trading_inr`: active risk capital allocated to equity trading
- `target_return_pct`: aspirational monthly return percentage (never forces higher risk)
- `max_drawdown_pct`: maximum tolerated equity drawdown percentage
- `loss_limits`: hard `day`, `week`, and `month` INR caps
- `style` and `style_split`: intraday vs swing capital share (`{"intraday": 1.0, "swing": 0.0}`)
- `attention`, `experience`, `exclusions`: schedule capacity, experience level, and excluded symbols
- `autonomy`: `0` (advise only), `1` (allocate paper, default), or `2` (live confirm with explicit yes)

## Rules enforced in code

- Missing answers fall back to the safest conservative defaults (`autonomy: 1`, paper only).
- Autonomy level `3` (unattended live auto-execution) is out of scope and refused.
- Candidate limits looser than current `config.json` or `live_limits` require explicit confirmation (`--confirm`).
- Fewer than ~30 closed trades prints `"not enough data"` and shows only worst-case risk exposure.
- Being behind a return target never increases base risk per trade or tier multipliers.
- Re-running with the same inputs produces identical sorted JSON output.

## Workflow integration

1. Run `init` once to establish `trader-in/profile.json`.
2. Run `limits` to generate `config.json` and `live_limits` proposals for review.
3. Run `realism` monthly and `progress` after close to track drawdown and demote negative-expectancy setups to tier `none`.

The local dashboard can download a profile draft. Preview it with
`profile.py apply-draft <path-to-profile-draft.json>`, then rerun the
command with `--confirm` to apply the previewed profile. A draft is valid
only for the active profile revision it was based on. Generate and review
any hard-limit proposals separately with `limits`.

## What it reads and writes

| file | role |
| --- | --- |
| `trader-in/profile.json` | deterministic user capital, goal, drawdown, style split, and autonomy config |
| `trader-in/config.json` | hard limits compared before proposing generated risk/live limits |
| `trader-in/paper/portfolio.json` | realised R multiples used by `realism` and `progress` |
| `trader-in/reports/<YYYY-MM>.md` | weekly calibration & monthly progress report with demoted negative-R setups |
