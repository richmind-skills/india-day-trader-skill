# Board review: Swing Trader (Seat 07, SWG)
*Persona:* swing trader who plans for overnight gaps and never holds through results by accident. *Reviewed:* 2026-12-04, commit 7417a8f plus the uncommitted work listed in `_context.md`. *Scope:* full.

## 1. Verdict
Swing is a plan, not a runnable strategy: no `india-swing` code, swing journal or swing paper lane exists. The roadmap identifies the right risks, but requirements still need precise event-block windows, evidence-based gap sizing and GTT gap/expiry behavior before a specification can pass a vote. Do not start swing paper or live holding until those rules and adjusted-history evaluation exist.

## 2. Scorecard
| Criterion | Score /10 | Why (one line) |
| --- | --- | --- |
| Setup rules and evidence | 3 | Four daily scan patterns are named, but swing-specific filters, precise triggers/exits and evidence requirements remain to be specified. |
| Gap and overnight risk | Not assessable yet | No swing implementation or swing-specific risk evidence exists. |
| Event handling | Not assessable yet | No implemented event calendar or swing event rules exist. |
| GTT and order management | Not assessable yet | No implemented multi-day swing order flow exists. |
| Capital split with intraday | Not assessable yet | No implemented swing allocation or combined-limit enforcement exists. |
| Review routine and journal | Not assessable yet | No swing journal or paper record exists to evaluate. |
| **Overall** | **3.0** | Only “Setup rules and evidence” is assessable from roadmap text; Overall equals that sole score (3.0), with the other five criteria not assessable yet. |

## 3. What works (keep)
- The roadmap treats swing as a separate product rather than changing the intraday `flat_by` (`docs/reliability-and-paper-trading-roadmap.md:737-742`).
- Planned setups reuse daily-close patterns from the scanner and add relative strength, weekly trend, moving-average distance and volume contraction filters (`docs/reliability-and-paper-trading-roadmap.md:744-757`).
- The roadmap explicitly warns that stops cannot guarantee an overnight exit, requires adjusted history, and says not to reuse intraday statistics or fill assumptions (`docs/reliability-and-paper-trading-roadmap.md:769-775`).
- The planned morning routine includes a gap check and GTT update, and the weekly routine reviews each thesis (`docs/reliability-and-paper-trading-roadmap.md:759-767`).
- Requirements sequence specification, history, walk-forward evaluation, GTT reconciliation, risk, gap-aware paper trading, allocation and a 12-week paper gate (`docs/requirements.md:1534-1612`).

## 3a. Event and gap table
| Current daily candidates | Next results date | Next ex-date | 1-year worst overnight gap | Offline evidence available |
| --- | --- | --- | --- | --- |
| 81 scan hits in `trader-in/watchlist.json`, as of 2026-12-04 close (`_context.md`, section 5) | Not available in the evidence pack | Not available in the evidence pack | Not available in the evidence pack | `_context.md` contains only ORB replay results; no offline results/ex-date calendar or one-year daily open/close history for these candidates is listed. |

To fill this table, collect a dated corporate-action/event calendar with next results and ex-dates for each candidate, plus at least one year of adjusted daily OHLC including prior close and next open. Record the source, retrieval date and license; calculate gap as next-session open versus prior-session close. Do not infer missing event dates or gaps.

## 4. Findings summary
| ID | Pri | Type | Title | Area | Effort |
| --- | --- | --- | --- | --- | --- |
| BRQ-SWG-01 | P2 | Fix | Swing setup specification lacks measurable entry, exit and selection rules | docs | S |
| BRQ-SWG-02 | P2 | Fix | The illustrative 1.5x gap factor has no data basis or stress boundary | docs, india-risk | S |
| BRQ-SWG-03 | P2 | Fix | Results and ex-date blocking window and source are underspecified | docs, india-news | S |
| BRQ-SWG-04 | P2 | Fix | GTT requirements do not define expiry and gap-through-stop outcomes | docs, india-broker | S |
| BRQ-SWG-05 | P2 | Fix | Swing review and journal acceptance does not define the evidence fields | docs, operations | S |

## 5. Findings
### BRQ-SWG-01 Swing setup specification lacks measurable entry, exit and selection rules
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** The roadmap lists four scanner setups and proposed additions (relative strength, weekly trend, 50/200-day distance, volume contraction), but does not specify numeric thresholds or a complete entry, initial stop, target/trail and time stop for each (`docs/reliability-and-paper-trading-roadmap.md:744-757`). REQ-SWING-01 asks for those elements but accepts the specification once the board approves it, without a per-setup completeness checklist (`docs/requirements.md:1534-1549`).
- **Why it matters:** Without fixed definitions, candidates and exits can change by judgment after observing the price path, making the evidence for positive expectancy unreliable.
- **Requirement:** The swing specification shall define each included setup with reproducible daily-bar predicates, entry timing, initial stop, target/trailing rule, time stop, invalidation and exclusion rules before backtesting.
- **Acceptance:** Given the same adjusted daily bars and frozen specification version, two runs produce identical eligible candidates and plans; a test covers each setup's boundary bars and invalidation.
- **Links:** REQ-SWING-01; REQ-SWING-03. -> QNT.

### BRQ-SWG-02 The illustrative 1.5x gap factor has no data basis or stress boundary
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** Gap sizing is described as an example assumption of 1.5 times stop distance (`docs/reliability-and-paper-trading-roadmap.md:752-755`), while REQ-SWING-06 repeats it as an example without specifying how the factor is estimated or what happens when historical tails exceed it (`docs/requirements.md:1582-1589`). No swing gap dataset or implementation exists in the evidence pack (`_context.md`, sections 3 and 5).
- **Why it matters:** A fixed multiplier may understate losses around results, weekends, circuits or illiquid names, so the stated per-position risk can exceed the owner's written limits.
- **Requirement:** The swing risk specification shall define a gap-loss estimate from dated, out-of-sample overnight-gap data, a conservative stress case, and a fail-closed sizing rule when the required history is unavailable.
- **Acceptance:** Given historical gap scenarios including the observed 99th-percentile and worst gap for the tested universe, sizing stays within the separate swing cap under the predeclared stress case; missing data blocks the entry.
- **Links:** REQ-SWING-02, REQ-SWING-06, REQ-SWING-07. -> RSK, QNT.

### BRQ-SWG-03 Results and ex-date blocking window and source are underspecified
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** The roadmap says to block entries "a few sessions" before results unless planned and mentions ex-dividend and split dates (`docs/reliability-and-paper-trading-roadmap.md:750-752`); REQ-SWING-01 repeats this wording but sets no number of sessions, source freshness, missing-calendar behavior or treatment of index rebalances and macro events (`docs/requirements.md:1537-1546`). The shared context has no results/ex-date calendar for the current watchlist candidates (`_context.md`, section 5).
- **Why it matters:** An overnight holder can be exposed to a known price discontinuity without an explicit decision, and stale or missing calendar data can silently defeat the rule.
- **Requirement:** The swing specification shall set dated event sources and explicit block windows for results, corporate-action ex-dates and named macro/index events; missing or stale required event data shall block new entries.
- **Acceptance:** Given a result date five sessions ahead, an ex-date three sessions ahead, and a missing or stale calendar, the event check produces the predeclared block/explicit-override outcome for each case and logs its source/as-of time.
- **Links:** REQ-SWING-01, REQ-SWING-04; REQ-DATA-01/02 for provenance and freshness. -> CMP.

### BRQ-SWG-04 GTT requirements do not define expiry and gap-through-stop outcomes
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** The roadmap proposes two-leg GTT plus state tracking and morning reconciliation (`docs/reliability-and-paper-trading-roadmap.md:753-755`); REQ-SWING-05 requires mismatch to block new entries, but does not define GTT expiry/renewal or the response when the market opens through a stop (`docs/requirements.md:1575-1580`). A GTT is not a guaranteed stop execution; the current broker skill describes its triggered leg as a LIMIT order (`india-broker/SKILL.md:142-145`).
- **Why it matters:** A gap can leave a stop-limit order unfilled while the portfolio still appears protected, exposing more capital than the stop-distance budget assumes.
- **Requirement:** Swing order handling shall reconcile GTT status and expiry daily, identify an open position with no valid protective order, and require an explicit, risk-checked recovery action when a stop triggers through a gap or remains unfilled.
- **Acceptance:** Given an expired GTT, a broker/local holding mismatch, and an opening price beyond the stop trigger, morning reconciliation blocks new swing entries, flags the unprotected position and records the required recovery decision without silently assuming a fill.
- **Links:** REQ-SWING-05, REQ-REC-02; order recovery details -> RSK, ENG.

### BRQ-SWG-05 Swing review and journal acceptance does not define the evidence fields
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** The roadmap asks the owner to write plans with entry, stop, target, thesis and invalidation, then review open positions weekly (`docs/reliability-and-paper-trading-roadmap.md:759-767`). REQ-SWING-04 repeats those plan fields, but there is no defined swing journal schema for planned versus realized gap loss, event exposure, GTT state, thesis changes or skipped candidates (`docs/requirements.md:1567-1573`). The evidence pack has no journal or swing trade history yet (`_context.md`, section 5).
- **Why it matters:** Without records that separate the plan from the fill, the paper gate cannot show whether gap risk, event rules and thesis discipline were followed.
- **Requirement:** Each swing trade and eligible skipped candidate shall record a versioned plan, data/event provenance, overnight exposure, expected and actual gap/fill, GTT lifecycle, charges, thesis invalidation and weekly review decision.
- **Acceptance:** A golden paper trade with a weekend gap and a skipped result-window candidate produces journal rows containing every field and can be reconstructed from the archived source data and broker/GTT state.
- **Links:** REQ-SWING-04, REQ-SWING-07, REQ-SWING-09, REQ-PAPER-07. -> PSY, ENG.

## 6. Votes
| Setup or change | Vote | Score /10 | Reason |
| --- | --- | --- | --- |
| ORB intraday setup (entry + exit + Time Machine gate) | revise (paper only) | 4 | Swing review does not change the evidence: the four setups fail the current net-R/firing gate in `_context.md`, section 5. |
| Monday 2026-12-07 paper entry watches on CIPLA and KOTAKBANK | approve (paper-only practice) | 7 | The scheduled watches are intraday, paper-only and place no order; keep them separate from any overnight holding. |
| Local dashboard and daily archive (uncommitted) | approve for local paper operations | 7 | A local archive and read-only view are useful for preserving future swing plans; a swing portfolio panel must wait for a defined swing data schema. |
| Roadmap sequencing | approve | 7 | Keeping swing specification, adjusted history, walk-forward, risk, paper and a 12-week gate in sequence is appropriate; do not accelerate holding before those dependencies pass. |

## 7. Guidance and questions for the owner
- Do not carry an intraday stop-distance risk figure into a multi-day position; gaps can pass the stop, and a GTT stop leg can be a limit order.
- Keep swing exposure separate from intraday cash, per-trade caps and open-risk counts; do not average down.
- Before a swing entry, record the next results date, ex-date, event source and explicit decision to hold or avoid the event window.
- Build the swing universe and history with delisted securities and corporate-action adjustments before evaluating a historical edge.
- At the morning review, reconcile actual holdings and every protective GTT before considering a new entry.

**Before swing is convened for a vote:**
- [ ] Approve a complete swing specification with measurable setups and exits.
- [ ] Obtain corporate-action-adjusted, survivorship-free daily history and record its source and license.
- [ ] Produce out-of-sample walk-forward evidence with overnight gaps and delivery costs.
- [ ] Define gap-based sizing and a conservative stress case that fits a separate swing risk cap.
- [ ] Set explicit results, ex-date, index and macro event rules, including stale or missing calendar behavior.
- [ ] Implement GTT expiry, morning reconciliation and gap-through-stop recovery handling.
- [ ] Enforce a separate swing risk budget and combined portfolio limits.
- [ ] Start the swing paper journal and complete the required paper pilot before a promotion decision.

Open questions:
1. What maximum overnight loss as a fraction of the total budget is acceptable, including the tested gap stress case? -> RSK.
2. Which paid or permitted data source will provide corporate-action-adjusted, survivorship-free daily history and dated event calendars? -> QNT, CMP.
3. Should any result-window hold be allowed only through a separately logged owner override, or excluded entirely during the initial pilot?

## 8. Follow-up on earlier actions
First review.

## 9. Recommended order
1. BRQ-SWG-01: freeze measurable setup definitions before collecting strategy results.
2. BRQ-SWG-02: define a gap stress model and fail-closed size before any overnight exposure.
3. BRQ-SWG-03: make event blocks explicit and fail closed on missing/stale calendars.
4. BRQ-SWG-04: establish GTT expiry, gap and reconciliation behavior before orders.
5. BRQ-SWG-05: capture the complete swing evidence chain before the paper gate begins.
