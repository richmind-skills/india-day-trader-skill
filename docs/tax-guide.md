# Tax-year record keeping and CA review (REQ-BRD-06)

Applies to: **Tax Year 2026-27** (1 April 2026 to 31 March 2027)  
Prepared: 2026-12-04  
Status: Record-keeping guide only; **not tax or legal advice**.

## Governing law and official references

- **Income-tax Act, 2025** (effective from 1 April 2026 for Tax Year 2026-27,
  replacing the **Income-tax Act, 1961** for income arising from 2026-27 onward
  while prior-year assessments and transitional provisions continue under the
  1961 Act).
- Official portal and statutory texts:
  - Income Tax Department of India: https://www.incometax.gov.in/
  - Central Board of Direct Taxes (CBDT) acts and rules: https://incometaxindia.gov.in/
  - Exchange/broker records: Zerodha Console tax P&L, contract notes, and
    DP/holdings statements.

## Annual export checklist (for your Chartered Accountant)

After 31 March (and quarterly ahead of advance-tax deadlines), export and
archive the following records for your CA:

1. Broker-issued contract notes for every live trading day.
2. Broker order book and trade book exports (CSV/JSON) with timestamps and
   order IDs.
3. Broker Tax P&L statement (intraday equity, delivery/swing equity, charges,
   STT, exchange fees, GST, DP charges) reconciled against the live ledger.
4. Bank / ledger pay-in and pay-out statements and closing holdings statement
   (ISIN-wise as on 31 March).
5. Advance-tax payment challans (for 15 June, 15 September, 15 December, and
   15 March instalments, if applicable).
6. Tax audit applicability summary and books of account exports (if required).

## CA-confirmation fields (owner and CA must confirm)

This pack never determines personal tax treatment. Confirm all of the
following directly with a qualified Chartered Accountant:

| Item | Owner / CA confirmation required | Pack role |
| --- | --- | --- |
| Income classification | Confirm whether intraday equity is speculative business income and delivery/swing gains are capital gains or business income | Record trade product (`MIS` vs `CNC`) and holding period only |
| Speculative vs non-speculative turnover | Confirm turnover computation method under current CBDT/ICAI guidance | Export raw buy/sell values and realised P&L |
| Tax audit applicability | Confirm audit thresholds and applicability under the Income-tax Act, 2025 / 1961 | Provide reconciled ledger and contract notes |
| Loss set-off and carry-forward | Confirm loss treatment (speculative losses vs STCG/LTCG/business losses) and ITR filing deadline | Preserve complete annual trade history |
| Advance tax and ITR form | Confirm applicable ITR form, advance-tax liability, and retention period (keep records for the CA-advised statutory period) | Archive verified daily packs |
