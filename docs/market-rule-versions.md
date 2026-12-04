# Market rule versions

The cash equity calculations read two versioned tables. Each row has a
version ID, the first date the pack uses it, the date it was checked, and
its source.

| Table | File | How a row is selected |
| --- | --- | --- |
| Session, pre-open, and tick size fallback | `india_core/market_rules.json` | IST trading date |
| Zerodha cash equity charge estimates | `india_core/charges.json` | IST trade or simulation date |

The tables retain the pre-auction session, the August 2026 closing auction
schedule, and the December 7, 2026 schedule. Estimates from December 4,
2026 use the NSE cash transaction charge published by
[Zerodha](https://support.zerodha.com/category/account-opening/resident-individual/ri-charges/articles/exchange-transaction-charges).
December 4 is the pack's adoption date. The published page does not establish
when the exchange originally changed the rate. Earlier estimates retain the
pack's historical charge model. Broker contract notes provide actual charges.

## Scope of charge estimates (`zerodha-cash-2026-12-04`)

- **Exchange transaction charge:** NSE cash `0.00307%`, BSE cash `0.00375%`.
- **IPFT:** NSE equity cash `₹10 per crore` (`0.0001%`) plus 18% GST; BSE equity
  `0` in the cash model (not applicable under the current pack schedule).
- **SEBI turnover fee:** `₹10 per crore` (`0.0001%`) plus 18% GST.
- **Stamp duty (buy side):** MIS `0.003%`, CNC `0.015%`.
- **STT:** MIS `0.025%` on sell; CNC `0.1%` on buy and sell.
- **Depository (DP) charge (CNC sell):** `₹13.50` + 18% GST (`₹15.93`) applied
  when a CNC sell is modeled (`sell_value > 0`). Actual CDSL billing is once per
  ISIN per debit day.
- **Auto square-off fee (MIS):** `₹50` + 18% GST (`₹59`) per order when
  `square_off=True` (broker-initiated square-off); normal flat-by exits incur 0.

## Updating the tables

1. Verify the rate or rule with the exchange or broker and save its source.
2. Append a row with a new version ID and effective date. Keep previous
   rows, including their values and source.
3. Verify the date before the change and the effective date. Run
   `python tests/run_isolated.py`.

New records store the selected IDs under `rule_versions`. Time Machine
uses the plan date for the simulated outcomes and each historical trade's
date for its charges. Saved outputs keep the versions and computed values
already recorded in them. Older files can lack version IDs. The dashboard's
**Settings and connections** tab shows the active tables and **Candidates**
shows the recorded charge version for each saved replay.
