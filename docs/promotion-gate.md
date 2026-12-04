# Promotion gate for any live trading

Status: draft, not approved for live use  
Prepared: 2026-12-04  
Applies to: each setup separately  
Source: `docs/reliability-and-paper-trading-roadmap.md`, section 10.1; board
review 2026-12-04, QNT recommendation

This gate must be dated and committed before simulated-fill evidence is
collected. After the first evidence session, thresholds stay fixed. Any
change requires a dated board decision and applies only to future data. A
paper result, a passing software check, or this draft does not authorize a
live order.

## Evidence thresholds

These are the proposed thresholds recorded before the pilot. The owner must
confirm them and fill the owner decisions below before this gate is frozen.

| Measure | Proposed threshold | How it is measured |
| --- | --- | --- |
| Paper trades | At least 100 taken trades for each setup | Taken trades only; skipped triggers stay in the journal and are reported separately |
| Observation period | At least 8 weeks, including at least 2 rising and 2 falling NIFTY weeks | Calendar and market regime labels are fixed in the evidence pack |
| Net expectancy | Greater than 0 R after conservative charges and slippage | Per setup, with the cost model version recorded |
| Expectancy uncertainty | Lower end of a 90% day-bootstrap interval at least -0.05 R | Bootstrap by trading day, not by treating correlated trades as independent |
| Net profit factor | At least 1.2 | Net wins divided by absolute net losses, after charges and slippage |
| Maximum drawdown | Owner decision required | Peak-to-trough cumulative net R and INR, measured on the same ledger |
| Unresolved incidents | Zero | Incident register reconciled and every incident closed or explicitly blocking promotion |
| Recent rule overrides | Zero in the four weeks before review | Compare journal and override log; unknown or missing records do not count as zero |
| Board review | Every member at least 7/10 and no open blocker | Full board report with an approve decision for the setup |

## Owner decisions required before freeze

1. **Maximum acceptable drawdown:** choose the peak-to-trough limit in both R
   and INR. The 2026-12-04 QNT review suggested 15R as an example, not an
   owner-approved tolerance. Record the chosen values and the account budget
   to which the INR value applies.
2. **Live-versus-paper tolerance:** specify the maximum acceptable difference
   for matched live and paper trades. Define whether the comparison uses net
   R, rupee slippage per share, total charges, or a combination, and which
   percentile or interval must remain inside the band.
3. **Step-back limit:** state the drawdown at which the system steps down one
   live stage. If it differs from the maximum drawdown, record both values
   and the measurement window.
4. **Owner sign-off:** record name, decision date, and the reason for any
   threshold selected away from the proposed evidence values above.

Until these decisions are filled and the file is committed, the gate is not
frozen and no live promotion can be considered.

## Data boundary and holdout

- Historical sessions dated before 2026-12-07 may be used for setup discovery
  and implementation checks.
- Sessions from 2026-12-07 onward are evaluation-only. Do not select or tune
  setup parameters on those sessions. Record the exact start date and data
  window in every report.
- Report all tested setup variants, including changes that were abandoned.
  Preserve each variant's parameters, evaluation window, costs, and result.
- Paper and portal results are not combined. Third-party simulator results
  never count toward this gate.

## Safety and route prerequisites

All of the following are required in addition to the statistical thresholds:

- The live route has a dated determination from the broker and qualified
  securities counsel for the exact account, API/MCP route, segment, order
  rate, tagging, static IP, and permitted order types.
- The current order-type policy is implemented. If the route or a permitted
  order type is unknown, live mode remains unavailable.
- Broker order tools require explicit per-order approval. No automated live
  mode or bypass is enabled by this document.
- Paper and live ledgers are separate, and live fills reconcile to broker
  order exports and contract notes.
- The archived live record pack contains broker-issued contract notes, order
  and trade exports, charges, and a reconciliation to the live ledger. The
  retention period is recorded after the owner's CA advises it.
- A qualified CA reviews the applicable tax-year record requirements. The
  pack does not decide the owner's tax classification, turnover, audit
  status, or liability.

## Step-back rule

Before any live stage, encode the approved drawdown limit and comparison band
as automatic disarm or step-back conditions. Step down one live stage when
the approved drawdown limit is breached. Return to paper and require a board
review if live results are worse than paper beyond the approved band for two
consecutive weeks. Any order sent without the complete risk and approval
path stops live use until the board reviews the incident.

## Freeze record

| Field | Value |
| --- | --- |
| Threshold owner | Pending |
| Owner decision date | Pending |
| Gate file commit SHA | Pending; record the commit containing this frozen file |
| First simulated-fill session | Not started |
| Board decision | Pending |
| Human reviewer and decision | Pending |
