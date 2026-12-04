# Board action tracker

One row per board item (`BR-<date>-NN`) across all reviews. Never delete a
row; change its status. Open first, by priority, then date. Written by the
chair (`/india-board`); see [MEMBERS.md](MEMBERS.md) section 6.

| ID | Pri | Title | Seats | Area | Requirement | Status | Raised | Last checked | Notes |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| BR-2026-12-04-01 | P0 | Replay fill realism before gate use | MKT, QNT, EXE | india-timemachine | REQ-EVAL-07 | Open | 2026-12-04 | 2026-12-04 | Raise to W1; no promotion metric until slippage/gap fixtures pass. |
| BR-2026-12-04-02 | P0 | Strict paper/live mode parsing | ENG, SEC | broker/config | REQ-SAFE-01/02 | Open | 2026-12-04 | 2026-12-04 | Malformed values must never emit a live instruction. |
| BR-2026-12-04-03 | P0 | Fail-closed daily risk counters | RSK | india-risk | REQ-BRD-01 | Open | 2026-12-04 | 2026-12-04 | Approved, placed, filled and unknown states must not reset limits. |
| BR-2026-12-04-04 | P1 | Dated CAS/session rules in every surface | MKT | market rules/dashboard | REQ-CORE-02, REQ-MAINT-03 | Open | 2026-12-04 | 2026-12-04 | 2026-12-07 change is urgent. |
| BR-2026-12-04-05 | P1 | Honest, idempotent and recoverable fills | MKT, EXE, ENG, RSK | broker/paper | REQ-PAPER-02/03/04/05, REQ-SAFE-03, REQ-REC-01/02 | Open | 2026-12-04 | 2026-12-04 | Include fill price, charges, retry and crash recovery. |
| BR-2026-12-04-06 | P1 | Fresh data and point-in-time replay constraints | ENG, MKT, QNT | data/evaluation | REQ-DATA-02, REQ-EVAL-07, REQ-EDGE-05 | Open | 2026-12-04 | 2026-12-04 | Stale quotes/watchlists and future universe data must block or be excluded. |
| BR-2026-12-04-07 | P1 | Realised loss, expiry, gap and open-risk controls | RSK | india-risk | REQ-RISK-01/03, REQ-TOG-06 | Open | 2026-12-04 | 2026-12-04 | Gate against realised loss and current exposure. |
| BR-2026-12-04-08 | P1 | Reconciled kill switch and close path | RSK | india-risk | REQ-RISK-04, REQ-REC-02 | Open | 2026-12-04 | 2026-12-04 | Pull into W2; don't trust local portfolio alone. |
| BR-2026-12-04-09 | P1 | Pre-registered, pooled evaluation | QNT, EXE | evaluation | REQ-OPS-09, REQ-EVAL-01/02/03/04/05, REQ-EDGE-01, REQ-CONF-01/02 | Open | 2026-12-04 | 2026-12-04 | Include uncertainty and budget-realistic sizing. |
| BR-2026-12-04-10 | P1 | Green isolated suite and Python 3.8 run | ENG | tests | REQ-MAINT-01/06 | Open | 2026-12-04 | 2026-12-04 | Current context has 1 known test error. |
| BR-2026-12-04-11 | P1 | Distinct scheduled watch failure and heartbeat | ENG, PSY | operations/watch | REQ-REC-01, REQ-PILOT-11/12 | Open | 2026-12-04 | 2026-12-04 | A quiet day must differ from a failed or missed run. |
| BR-2026-12-04-12 | P1 | Runbook and trigger journal before pilot | PSY | owner/docs | REQ-OPS-02/04/05 | Open | 2026-12-04 | 2026-12-04 | Every taken or skipped trigger needs a row and reason. |
| BR-2026-12-04-13 | P1 | Current charges, slippage and cost/order policy | EXE, MKT | budget/risk | REQ-CORE-02, REQ-EDGE-03/09 | Open | 2026-12-04 | 2026-12-04 | Use consistent dated costs in gate and sizing. |
| BR-2026-12-04-14 | P1 | Permission gate for automated data sources | CMP | data sources | REQ-BRD-02 | Open | 2026-12-04 | 2026-12-04 | Record official terms and permission before scheduled/repeated fetches. |
| BR-2026-12-04-15 | P1 | Live route classification and order types | CMP | broker/compliance | REQ-BRD-03 | Open | 2026-12-04 | 2026-12-04 | Written route-specific broker and legal determination before live mode. |
| BR-2026-12-04-16 | P1 | Tax-year guidance and CA review | CMP | docs/tax | REQ-BRD-06 | Open | 2026-12-04 | 2026-12-04 | Keep personal classification/turnover questions with a qualified CA. |
| BR-2026-12-04-17 | P1 | Archive content and history secret scanning | SEC | archive/security | REQ-SEC-01 | Open | 2026-12-04 | 2026-12-04 | Fail archive before finalization; diagnostics must mask values. |
| BR-2026-12-04-18 | P1 | Pin reviewed MCP transport package | SEC | config/security | REQ-BRD-04 | Open | 2026-12-04 | 2026-12-04 | Reject floating npx package versions. |
| BR-2026-12-04-19 | P1 | Keep private dashboard state off unauthenticated remote binds | SEC | dashboard/security | REQ-UI-02/05 | Open | 2026-12-04 | 2026-12-04 | Keep remote override off pending auth and encryption. |
| BR-2026-12-04-20 | P2 | Contract notes and CA-ready live record pack | CMP | records | REQ-STORE-02, REQ-OPS-09 | Open | 2026-12-04 | 2026-12-04 | Reconcile source documents to ledger and checksum archive. |
| BR-2026-12-04-21 | P2 | Assess all applicable delivery and broker charges | EXE | charges | REQ-CORE-02 | Open | 2026-12-04 | 2026-12-04 | Check IPFT, delivery DP and broker square-off costs. |
| BR-2026-12-04-22 | P2 | Record fill latency and Monte Carlo uncertainty | EXE, QNT | evaluation/ledger | REQ-PAPER-04, REQ-LIVE-07 | Open | 2026-12-04 | 2026-12-04 | Preserve reference price/time and standard error. |
| BR-2026-12-04-23 | P2 | Test duplicated market helper equivalence | ENG, RSK | core | REQ-CORE-01/02 | Open | 2026-12-04 | 2026-12-04 | Remove copies after the equivalence test is in place. |
| BR-2026-12-04-24 | P2 | Atomic writes, state locking and filesystem errors | ENG | storage/recovery | REQ-CORE-01, REQ-SAFE-03, REQ-REC-01 | Open | 2026-12-04 | 2026-12-04 | Concurrent fills retain both records; failures leave no partial files. |
| BR-2026-12-04-25 | P2 | Fail archive verification on skipped files | ENG | archive | REQ-STORE-01/05 | Open | 2026-12-04 | 2026-12-04 | Locked-file fixture exits nonzero and names the skipped file. |
| BR-2026-12-04-26 | P2 | Mark late triggers with time and no-chase text | ENG, PSY | operations/watch | REQ-OPS-03, REQ-PILOT-12 | Open | 2026-12-04 | 2026-12-04 | Popup and log must not present an old signal as fresh. |
| BR-2026-12-04-27 | P2 | Tradability/liquidity filters and dated membership | MKT, QNT | scanner/data | REQ-DATA-02, REQ-SWING-02 | Open | 2026-12-04 | 2026-12-04 | Preserve historical universe and instrument status. |
| BR-2026-12-04-28 | P2 | Journal urge, override and rule-adherence fields | PSY | journal | REQ-OPS-04/05, REQ-PAPER-07 | Open | 2026-12-04 | 2026-12-04 | Record process facts; do not infer psychology. |
| BR-2026-12-04-29 | P2 | Mark external content as untrusted instructions | SEC | all data-reading skills | REQ-BRD-05 | Open | 2026-12-04 | 2026-12-04 | Adversarial source fixtures must not change config or cause tool calls. |
| BR-2026-12-04-30 | P2 | Measurable swing setup and event specification | SWG | swing/docs | REQ-SWING-01/03 | Open | 2026-12-04 | 2026-12-04 | No swing holding until the spec passes board review. |
| BR-2026-12-04-31 | P2 | Evidence-based overnight gap sizing | SWG | swing/risk | REQ-SWING-02/06/07 | Open | 2026-12-04 | 2026-12-04 | Replace unsupported 1.5x multiplier with adjusted-gap evidence. |
| BR-2026-12-04-32 | P2 | Sourced results and corporate-action windows | SWG | swing/events | REQ-SWING-01/04 | Open | 2026-12-04 | 2026-12-04 | Include unavailable-calendar and explicit hold-through cases. |
| BR-2026-12-04-33 | P2 | GTT expiry and gap-through-stop outcomes | SWG | swing/broker | REQ-SWING-05, REQ-REC-02 | Open | 2026-12-04 | 2026-12-04 | Reconcile expired and triggered GTTs before new entries. |
| BR-2026-12-04-34 | P2 | Swing journal and weekly review evidence | SWG | swing/journal | REQ-SWING-04/07/09, REQ-PAPER-07 | Open | 2026-12-04 | 2026-12-04 | Include every position, event choice and thesis review. |
| BR-2026-12-04-35 | P2 | Apply live session and volume rules in replay | MKT, QNT | replay | REQ-EVAL-07 | Open | 2026-12-04 | 2026-12-04 | Test the 09:30 start and 14:45 cutoff. |
