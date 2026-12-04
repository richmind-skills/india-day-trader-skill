# Board review: Trading Coach (behaviour) (Seat 08, PSY)
*Persona:* trading-psychology coach who looks for process patterns in the journal and makes the rule-following action the easy one. *Reviewed:* 2026-12-04, commit 7417a8f plus the uncommitted work listed in `_context.md`. *Scope:* full.

## 1. Verdict
There is no journal, no paper trade and no record from which to judge adherence, emotional patterns or review quality; these are not evidence of good discipline. The proposed routine has a workable sequence, but its manual journal and runbook are still open while the first watches are scheduled for 2026-12-07. Before the pilot, make the routine a short checklist, record every trigger including skipped ones, and make missed or late watch outcomes visible without inviting a chase.

## 2. Scorecard
| Criterion | Score /10 | Why (one line) |
| --- | --- | --- |
| Journal completeness | 1 | `trader-in/journal.csv` is absent and there have been no paper trades, so no trigger can be audited. |
| Rule adherence | N/A | No trades or overrides exist to compare with the written rules. |
| Emotional patterns | N/A | No journal or sequence of trades exists from which to infer emotional behavior. |
| Decision load and timing | 4 | The intended 10-15 tool runs plus two watch loops place many sequential decisions in the 09:15-10:30 window. |
| Alerts and prompts design | 5 | The trigger message explains the next steps and says nothing was placed, but failures are silent and late triggers are not marked in the popup. |
| Review routine | 2 | Daily and weekly reviews are planned, but the runbook and journal that make them repeatable are not in place. |
| **Overall** | **3.0** | Mean 2.8 for the four assessable process-readiness scores, rounded to 3.0; behavior itself remains unassessed. |

## 3. What works (keep)
- The roadmap distinguishes information from an order, requires a broker-candle confirmation before a real order and says a background watch cannot call the broker (`india-entry/SKILL.md:1-4, safety block`; `trader-in/watch-entry.cmd:16`).
- The planned journal records taken and skipped triggers, the reason, the result and a lesson (`docs/reliability-and-paper-trading-roadmap.md:126-135`). Skipped rows can reveal whether the selection rules help.
- The proposed loop limits watching to 2-3 shortlisted names and stops at the trade limit or around 11:00 (`docs/reliability-and-paper-trading-roadmap.md:145-178`), a useful boundary against all-day screen watching.
- The watch popup says to confirm the candle and run the full plan/risk sequence, and explicitly says that nothing was placed (`trader-in/watch-entry.cmd:16`).
- The dashboard presents an empty journal as empty and says every trigger, taken or skipped, belongs in it (`india-dashboard/app.js:335,350`).

## 4. Findings summary
| ID | Pri | Type | Title | Area | Effort |
| --- | --- | --- | --- | --- | --- |
| BRQ-PSY-01 | P1 | Fix | No trigger journal exists before the scheduled paper pilot | owner, docs | S |
| BRQ-PSY-02 | P1 | Fix | Daily runbook is not ready for the first scheduled watches | docs, operations | S |
| BRQ-PSY-03 | P1 | Fix | Watch failures and quiet days are indistinguishable to the owner | operations, india-entry | S |
| BRQ-PSY-04 | P2 | Fix | Late trigger popup omits the trigger time and a no-chase instruction | operations, india-entry | S |
| BRQ-PSY-05 | P2 | New | Journal has no structured fields for urge, override and rule adherence | docs, operations | S |

## 5. Findings
### BRQ-PSY-01 No trigger journal exists before the scheduled paper pilot
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** The shared evidence pack says `trader-in/journal.csv` does not exist and there have been no paper trades (`_context.md`, sections 5-6). REQ-OPS-04 already requires one row for every trigger, taken or skipped, but is open with an ETA of 2026-12-13 (`docs/requirements.md:193-203`), after the first scheduled watches on 2026-12-07 (`_context.md`, section 5).
- **Why it matters:** Without a same-day record the owner cannot see whether a rule was followed, why a valid signal was skipped, or whether a paper result is representative. It also leaves no evidence for the edge or promotion gate.
- **Requirement:** Before the first scheduled watch, create the manual journal with the required columns and use one row for every trigger, including a skipped trigger and its reason.
- **Acceptance:** Given a paper watch produces one trigger that is skipped and one that is taken on a test day, when the owner closes the day, then the journal has exactly one row for each trigger with `taken` and `why` filled and the planned fields recorded.
- **Links:** REQ-OPS-04 is already this requirement; bring its acceptance ahead of the scheduled 2026-12-07 watches. REQ-PAPER-07 is the later generated journal. -> QNT.

### BRQ-PSY-02 Daily runbook is not ready for the first scheduled watches
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** The roadmap describes a daily sequence (`docs/reliability-and-paper-trading-roadmap.md:91-178`), but REQ-OPS-02 still calls for `docs/RUNBOOK.md` and a five-day observed routine; that requirement is open and scheduled for W1 through 2026-12-13 (`docs/requirements.md:165-178`). The first scheduled watches are 2026-12-07 (`_context.md`, section 5). The actual local machine is set to sleep never only on AC, with lid-close behavior and five-day continuity still to confirm (`docs/requirements.md:239-244`).
- **Why it matters:** When the sequence is only spread across a roadmap, the owner must recall each step while a trigger is unfolding. Under time pressure, that makes skipped checks and impulsive decisions more likely.
- **Requirement:** Before the first watch, publish a one-page runbook with pre-open checks, no-action time, trigger decision sequence, stop conditions, after-close journaling and a clear fallback for a missed or failed watch.
- **Acceptance:** Given a fresh session and the runbook alone, the owner can prepare, respond to a replayed trigger, stop at the written limits and complete the journal without inventing a step; record five observed days and any deviation.
- **Links:** REQ-OPS-02 and REQ-OPS-05 already cover the runbook and habits; advance their human-use acceptance before the first pilot session. -> ENG.

### BRQ-PSY-03 Watch failures and quiet days are indistinguishable to the owner
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** `watch-entry.cmd` displays a popup only when `%RC%` is `0`; all other outcomes are written to the log without a popup (`trader-in/watch-entry.cmd:13-16`). The entry watcher uses exit code 1 for several non-trigger outcomes, while uncaught failures also appear as a nonzero exit (`india-entry/entry.py:1134,1153,1183,1186`; see ENG BRQ-ENG-05). The dashboard can show recent log tails but does not turn an unexplained absence of a successful watch into a missed-session prompt (`india-dashboard/serve.py:367-372,534-538`).
- **Why it matters:** A quiet market and a watch that never ran can look identical. The owner may record a false skipped day, creating a biased sample and weakening confidence in the rules.
- **Requirement:** Every scheduled watch shall leave a visible outcome for the owner: triggered, completed with no trigger, intentionally stopped, or failed; failures and a missing scheduled run must be surfaced before the journal is closed.
- **Acceptance:** Given a provider failure, a no-trigger session and a task that did not run, the dashboard or popup shows three distinct outcomes and the daily journal cannot silently mark the day complete.
- **Links:** REQ-OPS-02, REQ-OPS-07 and REQ-PILOT-11/12; aligns with ENG BRQ-ENG-05 on exit codes and notification behavior. -> ENG.

### BRQ-PSY-04 Late trigger popup omits the trigger time and a no-chase instruction
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** The watcher can report that a trigger happened minutes earlier and says in the log that a late entry is a different trade (`india-entry/entry.py:1034-1036`), but the popup only says `ENTRY TRIGGERED: %SYM%` and does not show its time or say not to chase (`trader-in/watch-entry.cmd:16`).
- **Why it matters:** The popup is the attention-grabbing prompt. If a laptop wakes late, a stale signal can feel urgent even though the log describes a different trade.
- **Requirement:** A late trigger shall be marked in the owner-facing alert with its actual trigger time and the instruction `LATE, do not chase`; it must not be phrased as a current entry opportunity.
- **Acceptance:** Given a replay started at 10:30 for a 09:40 trigger, the popup shows `09:40` and `LATE, do not chase`, and the journal records it as late rather than a current entry.
- **Links:** REQ-OPS-03 and REQ-PILOT-12; overlaps ENG BRQ-ENG-10, merge at chair synthesis. -> ENG.

### BRQ-PSY-05 Journal has no structured fields for urge, override and rule adherence
- **Priority / Type / Effort:** P2 / New / S
- **Problem (evidence):** The proposed manual journal columns include `taken`, `why` and `lesson`, but no field for whether the owner felt an urge to chase, overrode a rule or followed the planned size (`docs/reliability-and-paper-trading-roadmap.md:128-135`; `docs/requirements.md:193-203`). There is no journal yet to establish any such pattern (`_context.md`, section 5).
- **Why it matters:** The coach can judge process without judging the person only if the record can distinguish an intentional skip from an override or a hurried decision. A free-text lesson alone is hard to count consistently.
- **Requirement:** The journal shall capture a small, non-judgmental process record for each trigger: rule followed (yes/no), override (yes/no and rule), and a short optional emotion/urge tag.
- **Acceptance:** Given a taken trigger with a rule followed, a skipped valid trigger and an override in replay, the journal shows distinct values for each case and the weekly review can count overrides without inferring from prose.
- **Links:** REQ-OPS-04 and REQ-RISK-05 (override log); REQ-PAPER-07 should preserve these fields when the generated journal replaces the manual one. New requirement candidate. -> RSK.

## 6. Votes
| Setup or change | Vote | Score /10 | Reason |
| --- | --- | --- | --- |
| ORB intraday setup (entry + exit + Time Machine gate) | revise (paper only) | 3 | All four candidates fail the stated replay gate; there is no journal evidence yet and there have been no paper trades. |
| Monday 2026-12-07 paper watches on CIPLA and KOTAKBANK | approve (scheduler practice only) | 7 | The watch scripts place no orders, so they can test the scheduled process; both setups failed the gate, so a trigger is not a reason to enter. |
| Local dashboard and daily archive (uncommitted) | approve | 7 | The dashboard is read-only and transparently shows an empty journal; use it to make missing evidence visible, not to certify discipline. |
| Roadmap sequencing | revise | 5 | The runbook and journal are due after the first scheduled pilot watches; complete these human-process foundations first. |

## 7. Guidance and questions for the owner
### Daily routine
- **Before 09:00:** Check the session calendar and broker login; read the watchlist and current event/news notes; confirm paper mode, machine power and the two allowed watch symbols; write the day's hard limits and planned stop time where visible. If any check fails, record no watch and do not improvise.
- **09:15-10:30:** Do nothing from 09:15 to 09:30. Around 09:35, shortlist only names that pass the written replay/event gate. Let the scheduled watcher check completed candles. For each trigger, pause and use the same sequence: confirm the broker candle, review the exit plan and replay, run budget and risk, then decide one ticket or skip. Record the trigger and reason immediately. Stop on the trade limit, daily loss limit, failed data or the written watch end time.
- **Afternoon:** If a position exists, follow the written alert and exit schedule; do not add a new entry outside the allowed process. Reconcile any open position and flatten by the configured time. Record any failure or override when it happens.
- **After 15:30:** Enter all taken and skipped triggers, fill and charge details, reason and lesson; verify every watch has an outcome; read the day's log once; note deviations without rewriting the plan. On Friday, review the per-setup paper report and choose one process change for the following week, recording its reason.

### Three rules for the card
1. A trigger is a prompt to check the plan, not an order. If any check is missing, skip it.
2. Never chase a late trigger, widen risk, or increase size to recover a loss.
3. Every trigger gets a journal row, even when the decision is no.

Open questions:
1. Can the owner reserve ten minutes after close for journal completion on every scheduled paper day?
2. If the watcher fails, is the preferred response to retry manually, or to record a missed day and stop? Write one choice in the runbook.
3. What two or three emotion/urge labels would be useful and comfortable to record, without turning the journal into a judgment?

## 8. Follow-up on earlier actions
First review.

## 9. Recommended order
1. BRQ-PSY-01: start a journal before the scheduled paper watches so missed and skipped signals remain evidence.
2. BRQ-PSY-02: put the full manual sequence and stop conditions in a runbook before asking the owner to make decisions quickly.
3. BRQ-PSY-03: make a failed or absent watch visible so a quiet day is not misrecorded.
4. BRQ-PSY-04: make stale prompts explicitly non-actionable.
5. BRQ-PSY-05: add structured process fields so future reviews can discuss patterns from evidence.
