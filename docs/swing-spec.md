# Swing Trading Specification (`REQ-SWING-01`)

Status: Specification drafted for board (SWG, RSK, QNT, CMP) sign-off. Not financial advice.

## 1. Product separation

Swing trading (`CNC` delivery, multi-day holds with two-leg GTT bracket protection) is a separate product lane from intraday (`MIS` auto-square-off). Swing does not reuse intraday `flat_by` or intraday budgets. Risk allocations are partitioned strictly by `profile.json -> style_split` (`intraday` vs `swing`), and neither bucket can borrow risk capital from the other.

## 2. Quantified setup definitions (`BR-2026-12-04-30`)

Every swing candidate must satisfy base trend and liquidity gates (average 20-day daily turnover >= Rs 5 crore, closing price >= Rs 50, non-CAS surveillance clean, not within 3 trading sessions of scheduled results/split/ex-dividend unless explicitly allowed with written thesis):

1. **`swing_breakout_20d`**: daily close > max close of prior 20 sessions; close > SMA50 > SMA200; 20-day relative strength vs NIFTY 50 > 0; prior 5-day average volume contraction <= 0.90x 20-day average followed by breakout day volume >= 1.2x 20-day average.
2. **`swing_bull_flag`**: prior 15-session impulse >= +8%; pullback depth <= 38% of impulse over 3-10 sessions on declining volume; close > high of preceding flag bar; close > SMA20 and SMA50.
3. **`swing_reclaim_ma20`**: prior close < SMA20 within last 5 sessions; today's close reclaims SMA20 in top 35% of day range; close > SMA50; 60-day relative strength vs NIFTY >= 0.
4. **`swing_oversold_bounce`**: 2-day or 5-day RSI(5) < 25 inside an intact SMA200 uptrend (close > SMA200); reversal close > open and > prior day high.

## 3. Event blocking rules (`BR-2026-12-04-32`)

- **Quarterly results / board meetings:** Block new entries within 3 trading sessions before scheduled results (`days_to_event <= 3`), unless an explicit written event thesis is attached (`allow_event: true`).
- **Ex-dividend and corporate splits:** Block entry on ex-date - 1 through ex-date unless adjusted stops and prices are recomputed from official corporate-action ratios (`adjust_for_splits()`).
- Held swing positions approaching results trigger an explicit morning review notification: tighten stop, reduce size, or hold with recorded thesis.

## 4. Stops, trailing, and time stops

- **Initial stop:** `max(swing_low, close - 1.5 * ATR_14)`, rounded down to NSE/BSE tick (`round_to_tick(..., "down")`). Stops may NEVER move downward (`guard_stop_update()`).
- **Trailing exit:** Trail stop upward on daily close (`max(current_stop, close - 1.5 * ATR_14)`).
- **Time stop:** Close position on open of session `T + 10` if unrealized gain < +0.5R.

## 5. Gap-based stress sizing (`BR-2026-12-04-31`)

Overnight positions cannot exit mid-gap. Effective risk per share uses:

`stress_risk_per_share = max(entry - stop, (entry - stop) * gap_stress_multiplier, entry * empirical_p99_overnight_gap_pct)`

where default `gap_stress_multiplier = 1.5` (and empirically calibrated upward whenever the stock's trailing 2-year 99th-percentile adverse overnight gap exceeds `1.5 * stop_distance`).

## 6. Swing risk rules (`REQ-SWING-06`)

- Dedicated risk budget: `swing_budget = trading_capital * style_split["swing"]` (zero borrowing from intraday).
- Maximum concurrent open swing positions: 5 (configurable lower limit).
- Maximum per sector: 2 open positions (or stricter correlated group cap).
- Maximum total swing open risk across all held names: configurable % of swing capital (e.g. 5%).
- Averaging down: strictly forbidden (`ADD` to losing open swing position blocked).

## 7. Execution, charges, and GTT tracking

- Orders: `CNC` delivery with two-leg GTT (SL trigger/limit + target limit) placed only after explicit risk pass and `yes` confirmation when live is armed.
- Morning reconciliation (`REQ-SWING-05`): before market open (`08:45 IST`), reconcile local holdings + open GTT triggers against broker holdings/GTTs. Expired/triggered/mismatched GTTs halt new swing entries until resolved; gap-open past GTT trigger simulates fill at open minus slippage in paper mode (`REQ-SWING-07`).
- Charges & tax (`REQ-CORE-02`, `REQ-BRD-06`): computed via `india_core.market.charges(..., product="CNC")` (includes delivery STT 0.1% buy+sell and DP charge on sell); STCG short-term delivery tax classification flagged for Chartered Accountant review.

## 8. Evaluation and pilot gate

- Multi-year walk-forward backtest (`REQ-SWING-03`) using corporate-action adjusted, survivorship-free universe (`REQ-SWING-02`) + no-trade/random/NIFTY baselines.
- Minimum 12-week swing paper pilot (`REQ-SWING-09`) comparing simulated gap fills, GTT events, event skips, and weekly thesis adherence against `docs/promotion-gate.md` before live swing approval.
