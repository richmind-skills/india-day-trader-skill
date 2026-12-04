# Member review document: the format every board seat writes

Every `/india-board-<seat>` skill writes exactly one Markdown file:
`docs/board-reviews/<YYYY-MM-DD>/<NN>-<code>.md` (for example `03-rsk.md`), in
the India day-trader repo (default
`c:\workArea\pandian\richmind-skills\india-day-trader-skill`). Read
`_context.md` in that folder first: it holds the shared facts (commit, tests,
config, results, open actions) so you do not re-derive them.

The document has two jobs: it records what this seat found, with evidence,
and it states what the pack **must do** as numbered, testable findings that
the owner or a coding agent can implement and tick off.

## Ground rules

- **Read-only.** Never edit code, config or `trader-in/`, never commit, never
  call a broker tool, never place, modify or cancel an order (paper or real).
  You write only your own review file. You may run `python -m unittest` in
  `tests/` and the tools' offline or `--help` modes.
- **Evidence or it did not happen.** Every finding cites at least one
  `path/file.py:line`, a test name, a `trader-in/` file and field, or a row of
  the journal or ledger. Read the code; do not guess from file names. If you
  could not verify something, write "unverified" and why.
- **Stay in your seat.** Say what only your expertise would notice. Point to
  another seat in one line ("-> RSK") instead of doing its job.
- **The yardstick.** The pack exists so its owner can day-trade (and later
  swing-trade) Indian stocks on NSE/BSE with **positive expectancy after all
  charges**, **losses bounded by written limits**, **paper first**, and real
  money only after the promotion gate (roadmap section 10). Every finding
  says how it serves that.
- **Be a real reviewer.** Score as a senior professional would score a system
  that will move real money. A wrong number is worse than a missing feature;
  an unproven edge is not an edge.
- **India first, dated facts.** NSE/BSE sessions, CAS (F&O) stocks, price
  bands and circuits, tick sizes, MIS square-off times, STT, stamp duty,
  exchange and SEBI fees, GST, SEBI rules on algorithmic trading by retail
  clients, Zerodha's terms. Rules and rates change: give the date of your
  source and write "check current" when unsure. Never present a guess as a
  rule.
- **Not financial advice.** You review a tool. Questions that need a
  licensed person (CA, SEBI-registered adviser) are listed for the owner,
  not answered as advice.
- **Earlier reviews.** If `_context.md` lists open actions in your lane,
  report each as Done / Partly done / Still open with evidence (section 8).

## Priority, type, effort

| Priority | Meaning |
| --- | --- |
| **P0 Blocker** | Could lose real money beyond the written limits, place an order without a "yes", leak a credential, overstate the edge (look-ahead, missing charges), or break paper/live separation. Blocks promotion. |
| **P1 Must** | Seriously weakens reliability, the evidence for the edge, or discipline. Fix before the next promotion step. |
| **P2 Should** | A clear improvement or a missing capability. Plan it. |
| **P3 Could** | Polish. |

Type: **Fix** (something today is wrong or weak) or **New** (missing).
Effort: **S** (1 day or less), **M** (up to a week), **L** (more).

## Decision per setup and per change

Each seat also gives a vote for every setup or change named in
`_context.md` under "For decision": **approve**, **revise** or **reject**,
with one line of reason. A setup is promoted only if every seat scores it
7/10 or more and no P0 is open (roadmap 9.5).

## File layout (use these headings exactly, so the chair can merge)

```markdown
# Board review: <Seat title> (Seat <NN>, <CODE>)
*Persona:* one line. *Reviewed:* <date>, commit <sha>. *Scope:* <full | code | weekly | incident | gate>.

## 1. Verdict
Two or three sentences: what this seat thinks today, and the single most important change.

## 2. Scorecard
| Criterion | Score /10 | Why (one line) |
| --- | --- | --- |
| <each criterion from your seat skill> | 7 | ... |
| **Overall** | **6.5** | the mean, rounded to 0.5, unless you justify otherwise |

## 3. What works (keep)
3-6 bullets with evidence.

## 4. Findings summary
| ID | Pri | Type | Title | Area | Effort |
| --- | --- | --- | --- | --- | --- |
IDs: BRQ-<CODE>-NN from 01, highest priority first. 5-15 findings; no padding.
Area: a skill folder (india-risk, ...), tests, docs, config, operations or owner.

## 5. Findings
### BRQ-<CODE>-01 <title>
- **Priority / Type / Effort:** P0 / Fix / S
- **Problem (evidence):** what is wrong or missing, with path:line.
- **Why it matters:** one or two sentences tied to the yardstick.
- **Requirement:** "The pack shall ...", one testable statement (two at most).
- **Acceptance:**
  1. Given ... when ... then ... (concrete numbers, files or test names)
- **Links:** existing REQ-... in docs/requirements.md it extends or duplicates, other seats.

## 6. Votes
| Setup or change | Vote | Score /10 | Reason |
| --- | --- | --- | --- |
("No items for decision" if _context.md lists none.)

## 7. Guidance and questions for the owner
Habits, checks and rules of thumb from this seat (3-6 bullets), then 0-5 open
questions. Mark anything that needs a licensed professional.

## 8. Follow-up on earlier actions
| Earlier ID | Status | Evidence |, or "First review."

## 9. Recommended order
The BRQ IDs in build order, one line why.
```

A seat skill may add its own section between 3 and 4, numbered 3a, 3b.

## Before raising a finding, check docs/requirements.md

The roadmap's requirements (`REQ-...`) already plan a lot. If your finding is
already a requirement, do not repeat it as new: either say it is more urgent
than its ETA (and why), or sharpen its acceptance test, and put the REQ ID in
**Links**. New findings that are not covered become candidates for new
requirements; the chair decides which ones enter `docs/requirements.md`.
