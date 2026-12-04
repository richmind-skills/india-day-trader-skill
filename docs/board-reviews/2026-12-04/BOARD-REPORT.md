# India day-trader board review: 2026-12-04
Commit 7417a8f · Scope full · Seats present 9/9 · Focus full pack

## Decision
**Revise; remain paper-only. Do not promote ORB, increase risk, start swing holding, or submit a live order.** The replay gate currently uses best-case fills, the paper/live switch can fail open, and the risk counters can miss today's order records. First make the safety and evidence paths fail closed, then begin only a bounded paper observation routine with every trigger logged and permitted data sources. The dashboard/archive is useful as a local read-only tool, but remote access and archive secret scanning need controls before broader reliance.

| Setup or change | MKT | QNT | RSK | EXE | ENG | SEC | SWG | PSY | CMP | Decision |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ORB intraday setup (entry, exit and Time Machine gate) | revise 4 | revise 2 | revise 4 | revise 3 | revise 4 | revise 4 | revise 4 | revise 3 | revise 4 | **Revise, paper only.** No promotion; replay and order controls need the P0 fixes and the evidence is negative or incomplete. |
| Monday 2026-12-07 CIPLA and KOTAKBANK watches | approve 5 | approve 4 | approve 6 | approve 5 | approve 7 | approve 7 | approve 7 | approve 7 | approve 7 | **Approve as a scheduler observation only**, using a permitted data source. A trigger is not an entry signal, both candidates fail the gate, no order may follow, and the run is excluded from performance evidence. |
| Local dashboard and daily archive | revise 6 | approve 7 | approve 7 | approve 7 | approve 7 | revise 5 | approve 7 | approve 7 | approve 6 | **Revise for release; local loopback use only.** Keep remote mode off and add content scanning before archives can be relied on for secrets hygiene. |
| Roadmap sequencing | revise 6 | revise 5 | revise 6 | revise 6 | revise 6 | revise 5 | approve 7 | revise 5 | revise 5 | **Revise.** Pull safety, realistic replay, journal/runbook, data-source permission and broker-route decisions ahead of evidence collection or live use; retain swing's staged design and testing sequence. |

The board promotion rule is not met for any promotion decision: every present seat must score at least 7 and no P0 may remain open. No setup/change vote reaches that threshold across all nine seats.

## Readiness
| Pillar | Score /10 | From | Status |
| --- | ---: | --- | --- |
| Edge after costs | 3.75 | QNT 3.5, EXE 4.0 | red |
| Loss control | 5.0 | RSK 4.5, MKT 5.5 | amber |
| Safety | 4.75 | SEC 4.5, ENG 5.0 | red |
| Discipline | 3.0 | PSY 3.0 | red |
| Rules and records | 3.5 | CMP 3.5 | red |
| Swing | 3.0 | SWG 3.0 | red |

Status bands: green >= 7.5, amber 5-7.4, red < 5. The SWG overall score is based only on its one assessable roadmap criterion; five swing execution criteria are not assessable because no swing implementation or journal exists. It is not a vote to start swing.

## Scorecard
| Seat | Member | Overall | Change vs last | P0 | P1 | P2 | P3 |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| MKT | NSE Market Practitioner | 5.5 | First review | 1 | 2 | 6 | 2 |
| QNT | Quantitative Analyst | 3.5 | First review | 1 | 4 | 3 | 0 |
| RSK | Risk Manager | 4.5 | First review | 1 | 6 | 3 | 0 |
| EXE | Execution and Cost Analyst | 4.0 | First review | 1 | 5 | 4 | 0 |
| ENG | Software and Reliability Engineer | 5.0 | First review | 1 | 5 | 5 | 0 |
| SEC | Security Officer | 4.5 | First review | 1 | 3 | 1 | 0 |
| SWG | Swing Trader | 3.0 | First review | 0 | 0 | 5 | 0 |
| PSY | Trading Coach | 3.0 | First review | 0 | 3 | 2 | 0 |
| CMP | Compliance and Tax | 3.5 | First review | 0 | 4 | 1 | 0 |
| **Board mean** | **9 seats** | **4.0** | **First review** | **6 raw seat findings, 3 merged blockers** | **32** | **30** | **2** |

## Must fix now
The chair checked each merged P0 against the implementation:

1. **BR-2026-12-04-01, replay realism:** MKT, QNT and EXE independently found that the promotion metric assumes ideal trigger-close entry and exact stop/target prices, omits slippage and treats a gap through the stop as a stop-price fill. This can change the sign of the measured edge. Raise REQ-EVAL-07 and land the conservative replay model before using its output as a gate.
2. **BR-2026-12-04-02, strict paper/live mode:** ENG and SEC independently confirmed generic truthiness for `paper` in the order path while the dashboard uses a different check. Only a JSON boolean `false` may select live; malformed values must not produce executable instructions.
3. **BR-2026-12-04-03, risk state fails closed:** RSK found daily counters only count records with `status == "placed"`, while other statuses and missing/unreadable state can reset the measured usage. Count all order states and stop new entries when today's risk state cannot be trusted.

## Consensus themes
- **The edge is not demonstrated.** All four replay candidates fail the owner's gate in `_context.md`; MKT, QNT and EXE show optimistic fills, while QNT flags selection noise, sample power and use of Monte Carlo outputs as evidence (BRQ-MKT-01, BRQ-QNT-01/04/05, BRQ-EXE-01).
- **The paper record cannot yet support a promotion decision.** Journal, idempotent fills, charges, reproducibility and restart recovery need work (BRQ-EXE-04/07/09, BRQ-ENG-02/03, BRQ-PSY-01/05, BRQ-CMP-05).
- **Risk is enforced less reliably than the config suggests.** State statuses, realised loss, PASS expiry, gap/circuit risk, stop-leg acknowledgement and kill paths need explicit enforcement (BRQ-RSK-01/02/03/04/05/07).
- **Operations can hide a missed or stale signal.** A crash resembles a quiet watch, late triggers look fresh, data age is loose and the first pilot lacks a complete runbook (BRQ-ENG-04/05/10, BRQ-PSY-02/03/04).
- **External dependencies and rules need dated evidence.** Current session/charges, NSE/Yahoo data terms, the Kite MCP order route, market-order restrictions and the tax-year transition are not fully documented (BRQ-MKT-02, BRQ-EXE-05, BRQ-SEC-02, BRQ-CMP-01/02/03/04).
- **Swing remains a future specification.** No swing implementation or journal exists; overnight gap, event, GTT and capital rules are still acceptance criteria, not controls (BRQ-SWG-01 through BRQ-SWG-05).

## Where the board disagrees
- **Dashboard/archive:** QNT, RSK, EXE, ENG, SWG and PSY approve the local tool; MKT, SEC and CMP ask for revision. The chair keeps the local loopback/read-only workflow available for paper operations, but the change is not approved as a release that enables remote access or claims complete secret protection. Fix the session display, add archive content checks and keep remote mode off.
- **Roadmap:** SWG approves the staged long-term sequence while the other eight seats want immediate foundations pulled forward. These are compatible: do not accelerate swing or live phases, but complete the urgent control, realistic-fill, journal and permission gates before collecting promotion evidence.
- **Monday watches:** all seats approve only bounded practice, with different descriptions of the purpose. The chair limits this to scheduler observation using permitted data; failed-gate triggers are not trades and are excluded from setup statistics.

## Plan: Now (2 weeks) / Next (this quarter) / Later
### Now
1. Fix strict mode parsing and prove malformed values cannot emit live calls (BR-2026-12-04-02; `india-broker`, shared config; S).
2. Make daily order/risk state fail closed and reconcile all order statuses (BR-2026-12-04-03; `india-risk`, `india-broker`; S).
3. Apply conservative slippage, latency and gap fills to replay; block its use as a promotion gate until validated (BR-2026-12-04-01; `india-timemachine`; M).
4. Create the manual journal and runbook before paper observations; distinguish no-trigger, failure and late-trigger outcomes (BR-2026-12-04-04/10/11; docs and operations; S).
5. Verify current automated data permissions and the precise Kite order route with the relevant providers/professionals before expanding repeated fetches or enabling live orders (BR-2026-12-04-14/15; owner and docs; M).
6. Restore a green, isolated test suite and record the current failure before merging code (BR-2026-12-04-08; tests; S).

### Next (this quarter)
1. Build the paper event ledger, realistic fill model, costs and restart/idempotency controls (BR-2026-12-04-05; `india-paper`, broker; M).
2. Implement daily realised-loss limits, kill switch, circuit/gap handling, fresh-data preflight and acknowledged stop legs (BR-2026-12-04-07/08/09; risk and broker; M).
3. Pre-register thresholds and variants, then produce pooled setup-level evaluation with confidence intervals and out-of-sample evidence (BR-2026-12-04-09; evaluation; M).
4. Complete broker tool approval checks, pin/review the MCP transport, restrict dashboard access and scan archives for secret material (BR-2026-12-04-18/19/20; security; S).
5. Review tax-year and broker records with a CA and route-specific compliance advice with Zerodha and a securities lawyer (BR-2026-12-04-16/17/18; owner; M).

### Later
1. Build swing specification, adjusted history, walk-forward tests, gap-based paper lane and a 12-week gate before any overnight holding (BR-2026-12-04-30 through BR-2026-12-34; swing; M/L).
2. Build autopilot only after a validated manual routine, idempotent worker handoffs, authenticated approvals and an exercised kill path (existing REQ-PILOT-04/06/08; automation; L).

## Questions for the owner and for licensed professionals
- Which Claude surfaces are used with Kite order tools? The user must verify every order-changing tool is set to Needs approval in each one; this could not be read from the repository.
- Is phone/remote dashboard access a requirement? If yes, choose an authenticated and encrypted design before enabling any non-loopback bind.
- Will the archive sync to Drive, and who can access that account/folder? Verify permissions before moving private account records there.
- Ask Zerodha and a qualified securities lawyer whether this agent-mediated Kite MCP route is an API/algo order, and which tagging, static-IP, registration, account and order-type rules apply.
- Ask NSE/NSE Data and Yahoo, with legal review, which automated requests and retention of returned data are permitted for this personal tool and region.
- Ask a qualified CA how the owner's intraday, delivery and any derivatives activity should be classified for each tax year, how turnover/audit/returns/losses/advance tax apply, and which retention period is appropriate.

## Progress since last review
First full board review. The board was formed on 2026-12-04; no earlier Board Report or open action tracker items existed. The context records 407 tests run with one known `PermissionError` in `test_repo.Repo.test_no_us_pack_paths_left_in_the_skills`, no paper trades, no journal, and four replay candidates failing the current gate. Tests were not rerun during this synthesis.

## Seat reviews
- [01 MKT: NSE Market Practitioner](01-mkt.md)
- [02 QNT: Quantitative Analyst](02-qnt.md)
- [03 RSK: Risk Manager](03-rsk.md)
- [04 EXE: Execution and Cost Analyst](04-exe.md)
- [05 ENG: Software and Reliability Engineer](05-eng.md)
- [06 SEC: Security Officer](06-sec.md)
- [07 SWG: Swing Trader](07-swg.md)
- [08 PSY: Trading Coach](08-psy.md)
- [09 CMP: Compliance and Tax](09-cmp.md)

## Board items
The tracker contains one row per item below. Existing requirements are sharpened in place; only uncovered controls receive `REQ-BRD` numbers.

| ID | Merged findings | Pri | Area | Effort | Requirement | The pack shall ... | Merged acceptance |
| --- | --- | --- | --- | --- | --- | --- | --- |
| BR-2026-12-04-01 | MKT-01, QNT-01, EXE-01 | P0 | india-timemachine | M | REQ-EVAL-07 | apply dated entry/exit slippage and gap-aware stop fills to replay output used by the gate | the KOTAKBANK gap fixture fills below the open by configured slip and net R is lower than zero-slip results |
| BR-2026-12-04-02 | ENG-01, SEC-01 | P0 | broker/config | S | REQ-SAFE-01/02 | parse mode strictly and fail closed on invalid values | tests for true, false, missing, string, number and null show all tools agree; invalid never emits live calls |
| BR-2026-12-04-03 | RSK-01 | P0 | india-risk | S | REQ-BRD-01 | count all same-day order states and block when risk state is absent or unreadable after activity | approved, placed and filled fixtures consume limits; unreadable state blocks an entry |
| BR-2026-12-04-04 | MKT-02, MKT-09 | P1 | market rules/dashboard | S | REQ-CORE-02, REQ-MAINT-03 | date and apply the next CAS/session rules consistently in tools and dashboard | boundary fixtures on 2026-12-07 agree across entry, exit, risk, replay and dashboard |
| BR-2026-12-04-05 | MKT-03, EXE-04, ENG-02/03, MKT-06, RSK-07 | P1 | broker/paper | M | REQ-PAPER-02/03/04/05, REQ-SAFE-03, REQ-REC-01/02 | record paper fills at valid observed prices, charge them, make them idempotent and recoverable, and record live protection legs | duplicate/crash/gap fixtures rebuild one matching ledger, portfolio and order state without a plan-price fallback |
| BR-2026-12-04-06 | ENG-04, MKT-04/05/08, QNT-06/08 | P1 | data/evaluation | M | REQ-DATA-02, REQ-EVAL-07, REQ-EDGE-05 | enforce quote freshness, live entry timing and point-in-time universe/instrument constraints | stale price, late entry, wrong tick, disallowed instrument and future-universe fixtures block or reproduce the expected historical set |
| BR-2026-12-04-07 | RSK-02/03/04/06/08 | P1 | india-risk | M | REQ-RISK-01/03, REQ-TOG-06 | enforce realised loss, PASS expiry, gap/circuit, weekly/monthly and open-risk limits | boundary tests block entries after each limit while allowing exits and producing a loss ledger |
| BR-2026-12-04-08 | RSK-05 | P1 | india-risk | M | REQ-RISK-04, REQ-REC-02 | provide a kill switch and flatten workflow that reconciles with the broker instead of trusting only local portfolio state | mismatch fixture blocks entries and still presents a safe, auditable close path |
| BR-2026-12-04-09 | QNT-02/03/04/05, EXE-02 | P1 | evaluation | M | REQ-OPS-09, REQ-EVAL-01/02/03/04/05, REQ-EDGE-01, REQ-CONF-01/02 | pre-register thresholds and variants and report pooled, out-of-sample evidence with uncertainty and budget-realistic sizing | fixed fixtures disclose sample size, holdout, variant count, baseline, CI and correct budget-capped quantity |
| BR-2026-12-04-10 | ENG-06 | P1 | tests | S | REQ-MAINT-01/06 | run the suite green, isolated from trader-in, on current Python and the promised Python 3.8 runtime | clean Windows suite has zero errors/failures, leaves trader-in unchanged, and runs in CI or local 3.8 |
| BR-2026-12-04-11 | ENG-05, PSY-03 | P1 | operations/watch | S | REQ-REC-01, REQ-PILOT-11/12 | distinguish no signal from failure and alert on failures with a dashboard heartbeat | provider failure returns its documented distinct code, alerts, and turns the task health panel red |
| BR-2026-12-04-12 | PSY-01/02 | P1 | owner/docs | S | REQ-OPS-02/04/05 | have a usable daily runbook and one journal row for each trigger before the pilot | five consecutive paper-observation days have a runbook checklist and taken/skipped reason for every trigger |
| BR-2026-12-04-13 | EXE-03/05/06, MKT-07, EXE-08/10 | P1 | budget/risk | S | REQ-CORE-02, REQ-EDGE-03/09 | use current sourced charges, realistic slippage and the agreed cost-share/order-type rules before READY | dated rate fixture and a trade whose costs exceed the threshold are rejected or accurately priced |
| BR-2026-12-04-14 | CMP-01 | P1 | data sources | M | REQ-BRD-02 | document permission or an authorized interface for each repeated external data source before scheduling or evaluating it | fetcher inventory has dated terms and permission; unknown/prohibited feeds are disabled in scheduled/evaluation paths |
| BR-2026-12-04-15 | CMP-02/03 | P1 | broker/compliance | S | REQ-BRD-03 | determine and enforce the exact live route's retail-algo classification and permitted order types before live enablement | dated broker/legal determination is recorded and MARKET is blocked where the route's rules prohibit it |
| BR-2026-12-04-16 | CMP-04 | P1 | docs/tax | S | REQ-BRD-06 | date tax statements by tax year and governing Act and route personal classification to a CA | docs identify current official references and require CA confirmation for individual classification, turnover, audit and tax |
| BR-2026-12-04-17 | SEC-04 | P1 | archive/security | S | REQ-SEC-01 | scan archive candidate contents and tracked history for credential patterns and fail without persisting a match | secret fixtures in innocently named JSON and log files fail archive creation with values masked |
| BR-2026-12-04-18 | SEC-02 | P1 | config/security | S | REQ-BRD-04 | pin and review executable MCP transport packages | config test rejects a floating package version and the reviewed package version is recorded |
| BR-2026-12-04-19 | SEC-03 | P1 | dashboard/security | S | REQ-UI-02/05 | keep sensitive trading state inaccessible over unauthenticated remote interfaces | non-loopback startup fails unless an authenticated encrypted mode is configured; loopback remains functional |
| BR-2026-12-04-20 | CMP-05 | P2 | records | M | REQ-STORE-02, REQ-OPS-09 | retain broker contract notes, order/trade exports, charges and reconciliation for the CA-advised period | sample contract note matches the live ledger and survives archive restore with a checksum |
| BR-2026-12-04-21 | EXE-05, EXE-08 | P2 | charges | S | REQ-CORE-02 | assess all applicable exchange, IPFT, delivery, square-off and broker charges from dated sources | CNC and dealer/intraday fixtures match the current published schedule or explicitly state not applicable |
| BR-2026-12-04-22 | EXE-09, QNT-07 | P2 | evaluation/ledger | S | REQ-PAPER-04, REQ-LIVE-07 | record decision latency and fill slippage and report Monte Carlo uncertainty | each fill stores reference time/price and slip; report includes plan-volatility matching and MC standard error |
| BR-2026-12-04-23 | ENG-07, RSK-09 | P2 | core | S | REQ-CORE-01/02 | consolidate duplicated rules and prove existing copies agree until removed | tick/rounding/holiday equivalence sweep passes before shared-core migration |
| BR-2026-12-04-24 | ENG-08/11 | P2 | storage/recovery | S | REQ-CORE-01, REQ-SAFE-03, REQ-REC-01 | use unique atomic writes and serialized state updates and report filesystem errors clearly | concurrent fills preserve both records; injected write failure leaves no partial state or temp files |
| BR-2026-12-04-25 | ENG-09 | P2 | archive | S | REQ-STORE-01/05 | fail archive verification when any source file was skipped | locked-file fixture yields nonzero result and names the skipped path |
| BR-2026-12-04-26 | ENG-10, PSY-04 | P2 | operations/watch | S | REQ-OPS-03, REQ-PILOT-12 | label late triggers with their original time and a no-chase instruction | replayed stale trigger is marked LATE with its time in log and popup |
| BR-2026-12-04-27 | MKT-05/08, QNT-08 | P2 | scanner/data | M | REQ-DATA-02, REQ-SWING-02 | screen for current tradability/liquidity and preserve point-in-time membership for tests | instrument fixture rejects non-MIS/ASM/GSM or low-turnover symbols; historical membership is dated |
| BR-2026-12-04-28 | PSY-05 | P2 | journal | S | REQ-OPS-04/05, REQ-PAPER-07 | record urge, override and rule-adherence fields without inferring psychology | empty, skipped and taken examples have explicit fields and survive generated-journal migration |
| BR-2026-12-04-29 | SEC-05 | P2 | all data-reading skills | S | REQ-BRD-05 | treat external content as untrusted data that cannot override user rules or authorize tools | malicious filing fixture cannot change limits, disclose secrets or trigger tool calls |
| BR-2026-12-04-30 | SWG-01 | P2 | swing specification | S | REQ-SWING-01/03 | specify measurable swing entry, selection, exit, trail and time-stop rules | board approves a versioned spec with exact criteria and out-of-sample evaluation plan |
| BR-2026-12-04-31 | SWG-02 | P2 | swing risk | S | REQ-SWING-02/06/07 | estimate overnight loss from adjusted gap data and stress boundaries, not an unsupported multiplier | gap scenarios and worst observed gap fixture determine size and a maximum overnight risk |
| BR-2026-12-04-32 | SWG-03 | P2 | swing/events | S | REQ-SWING-01/04 | define sourced result and corporate-action event windows and explicit hold-through choices | result, ex-date and unavailable-calendar fixtures block or mark an explicit owner decision |
| BR-2026-12-04-33 | SWG-04 | P2 | swing/broker | S | REQ-SWING-05, REQ-REC-02 | define GTT expiry, morning reconciliation and gap-through-stop handling | expired, triggered and gapped GTT fixtures reconcile before a new swing entry |
| BR-2026-12-04-34 | SWG-05 | P2 | swing/journal | M | REQ-SWING-04/07/09, REQ-PAPER-07 | define swing thesis, gap, event, GTT and weekly-review journal evidence | sample 12-week paper report reproduces every position, event decision and review note |
| BR-2026-12-04-35 | MKT-04, QNT-06 | P2 | replay | S | REQ-EVAL-07 | apply live session, volume and entry-cutoff rules to historical replay | 09:29 and after-14:45 signals fail the same checks as live entry |
