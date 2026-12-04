---
name: india-board
description: The India day-trader review board. Nine seats (Market Practitioner, Quantitative Analyst, Risk Manager, Execution and Cost Analyst, Software and Reliability Engineer, Security Officer, Swing Trader, Trading Coach, Compliance and Tax) review the india-day-trader-skill pack, its paper results and its operations one after another, each through their own lens, and each writes a scored, evidence-backed review with testable findings and votes on setups and changes. The chair (seat 10, CHR) then merges them into BOARD-REPORT.md (scorecard, consensus, conflicts, approve/revise/reject decisions, Now/Next/Later), adds the accepted findings to docs/requirements.md as new REQ-BRD requirements, and keeps a running ACTION-TRACKER.md, all under docs/board-reviews/. Read-only on code and never touches a broker. Trigger with /india-board [--scope full|code|weekly|incident|gate] [--members a,b] [--focus "<area>"] [--date YYYY-MM-DD] [--resume].
---

# /india-board: nine lenses on the day-trader pack, one decision

The board asks one question from nine angles: *is this pack safe to run, is
its edge real after charges, and is it ready for the next step (more paper,
shadow, real money, more risk, swing)?* Each seat writes a review with
evidence and numbered findings. The chair (you) merges them into one
decision, one plan, new requirements and a tracker, so progress shows from
one review to the next. Roadmap section 9; requirements REQ-BOARD-01 to 06.

Run end to end without questions. Not financial advice: the board reviews a
tool, it does not tell anyone to trade.

## Paths and arguments

| Name | Default |
| --- | --- |
| `$REPO` | `c:\workArea\pandian\richmind-skills\india-day-trader-skill` |
| `$DOCS` | `$REPO\docs` |
| `$OUT` | `$DOCS\board-reviews\<date>` (`--date` overrides today, IST; if it already holds a finished `BOARD-REPORT.md`, add `-2`, `-3`) |
| `--scope` | `full` (default), or a preset that picks the seats, below |
| `--members` | overrides the scope: comma-separated codes (`rsk,eng`) or names |
| `--focus` | none; for example "india-risk changes", "November paper results". Every seat gives it extra depth |
| `--resume` | skip seats whose review file already exists in `$OUT` |

Shared format: `~/.claude/skills/india-board/references/member-report.md`.
Members and human reviewers: `$DOCS\board-reviews\MEMBERS.md`.

## The roster

| Seat | Skill | Code | Member | Lens |
| --- | --- | --- | --- | --- |
| 01 | `india-board-market` | MKT | NSE Market Practitioner | Session times, CAS, bands, ticks, order types, square-off, fill realism |
| 02 | `india-board-quant` | QNT | Quantitative Analyst | Is the edge real: sample size, out of sample, bias, multiple testing, confidence |
| 03 | `india-board-risk` | RSK | Risk Manager | Worst day and week, gaps, circuits, correlation, limits, kill switch |
| 04 | `india-board-execution` | EXE | Execution and Cost Analyst | Charges, slippage, cost share of risk, fill model vs real fills |
| 05 | `india-board-engineer` | ENG | Software and Reliability Engineer | Correctness, tests, restart, data freshness, paper/live separation, operations |
| 06 | `india-board-security` | SEC | Security Officer | Credentials, order approval, no order without a yes, secrets in logs, local dashboard |
| 07 | `india-board-swing` | SWG | Swing Trader | Overnight holding, events, gaps, GTT, swing rules (before swing goes live) |
| 08 | `india-board-coach` | PSY | Trading Coach (behaviour) | Rules followed, overrides, revenge trades, journal, autopilot vs human |
| 09 | `india-board-compliance` | CMP | Compliance and Tax | SEBI and exchange rules for retail algos, broker terms, tax, records; questions for a CA |
| 10 | `india-board` (you) | CHR | Chair | Merges, resolves conflicts, decides, updates requirements and tracker |

Each seat writes `$OUT\<NN>-<code>.md` (code in lower case: `01-mkt.md`).

### Scope presets (roadmap 9.6)

| Scope | Seats | When |
| --- | --- | --- |
| `code` | ENG, SEC, RSK | Every merged change to risk, broker, paper or fill code |
| `weekly` | QNT, EXE, PSY | Weekly during the paper pilot (short review) |
| `incident` | RSK, ENG, MKT | After any incident or a loss beyond plan |
| `full` | all nine | Monthly |
| `gate` | all nine, then human sign-off | Before real money, before raising risk, before swing goes live |

SWG is skipped in `full` (and noted as "not convened") until a swing
setup or swing requirement exists in the repo, unless `--members` names it.

## 1. Prepare the evidence pack (you)

Create `$OUT` and write `$OUT\_context.md` so the seats share facts (keep an
existing one with `--resume`). Factual, no opinions, under about 300 lines.

1. **Snapshot:** branch, `git rev-parse --short HEAD`, `git status --short`,
   the last 15 commit subjects; the diff summary (`git diff --stat`) since the
   commit in the latest earlier `BOARD-REPORT.md`, if any.
2. **Tests:** run `python -m unittest discover -p "test_*.py"` in
   `$REPO\tests`; record passed, failed and errors with the names of the
   failing tests.
3. **Map:** the 11 skills with their tool files and line counts, the
   dashboard and archive (`india-dashboard/`), the docs, `config/` templates.
4. **Config in use:** `trader-in/config.json` if present (else say the
   example defaults apply), the `paper` flag or `mode.json`, the settings
   file (`config/settings.json`) without any secret values.
5. **Results since the last review:** `trader-in/journal.csv` (count of
   triggers, taken, skipped, net after charges, win rate, average R),
   paper ledger and reports when they exist, Time Machine verdicts in
   `trader-in/timemachine*.json` and `trader-in/eval/`, the daily archive
   status (`python india-dashboard\archive.py status`). Say "none yet" when
   a source does not exist.
6. **Incidents and overrides:** `docs/incidents.md` and any override log, if
   present; otherwise "no register yet (REQ-BOARD-06)".
7. **Requirements state:** the progress line and the done/partial items
   from `docs/requirements.md` section 18.
8. **Open actions:** every row of `$DOCS\board-reviews\ACTION-TRACKER.md`
   not `Done` or `Won't do`, grouped by seat code.
9. **For decision:** the setups and changes the board must vote on this
   time (from `--focus`, the scope, and the tracker). "None" is allowed.

## 2. Convene the seats, one at a time, in seat order

Run the seats **sequentially, never in parallel** (nine heavy reviews at
once exhaust the usage limit). For each selected seat:

1. Start one `general-purpose` Agent with the prompt below and wait for it.
2. Check that `$OUT\<NN>-<code>.md` exists and has sections 1-9. If not,
   run that seat once more; if it fails again, record it as "absent".
3. On a usage or rate limit, stop and tell the user when it resets and the
   command to continue: `/india-board --resume --date <date>`.
4. Give the user one progress line per seat: seat, Overall, P0 count.

> You are seat <NN> (<CODE>) of the India day-trader review board. Read your
> seat skill `~/.claude/skills/<skill>/SKILL.md` and follow it exactly. Also
> read the shared format `~/.claude/skills/india-board/references/member-report.md`
> and the evidence pack `<OUT>\_context.md`. Repo: <REPO>. Scope: <scope>.
> Focus: <focus or "none">. Review date: <date>. Write your review to
> `<OUT>\<NN>-<code>.md` and nothing else. Do not modify code, config or
> trader-in, and never call a broker tool. When done, reply with your
> Overall score, your P0/P1 finding titles, your votes and the file path,
> in under 15 lines.

## 3. Chair's synthesis (you)

Read every seat's review in full, then write `$OUT\BOARD-REPORT.md`:

```markdown
# India day-trader board review: <date>
Commit <sha> · Scope <scope> · Seats present N/9 · Focus ...

## Decision
One paragraph: what the board decides (stay in paper / shadow / promote
to L1 / raise risk / start swing / ship the change), and the single
biggest lever. Then a table:
| Setup or change | MKT | QNT | RSK | EXE | ENG | SEC | SWG | PSY | CMP | Decision |
Decision rule: approve only if every present seat scores it 7/10 or more and
no P0 is open; otherwise revise (with what must change) or reject.

## Readiness
| Pillar | Score /10 | From | Status |
Pillars: Edge after costs (QNT, EXE), Loss control (RSK, MKT), Safety
(SEC, ENG), Discipline (PSY), Rules and records (CMP), Swing (SWG, when
convened). Each is the mean of the relevant seats' Overall. Status: green
>= 7.5, amber 5-7.4, red < 5, written as words, not only colours.

## Scorecard
| Seat | Member | Overall | Change vs last | P0 | P1 | P2 | P3 |
+ the board mean.

## Must fix now
All P0s (checked against the code by you), then P1s raised by two or more seats.

## Consensus themes
3-7 themes several seats raised independently, with BRQ IDs.

## Where the board disagrees
Conflicting advice, the chair's resolution and why.

## Plan: Now (2 weeks) / Next (this quarter) / Later
Each line: action, BR IDs, area, effort. Dependencies first; then impact per effort.

## Questions for the owner and for licensed professionals
## Progress since last review
## Seat reviews
Links to each NN-code.md.
```

Be the chair, not a stapler: merge duplicates, re-rank across seats, and
check every P0 against the code yourself before it goes into "Must fix now".
Downgrade a P0 that does not hold up, and say why.

## 4. Requirements grow from the review (you)

The board's accepted findings become part of the project plan:

1. Merge the seat findings into board items `BR-<date>-NN` (in
   `BOARD-REPORT.md`, appendix "Board items": ID, merged BRQ IDs, priority,
   area, effort, one "The pack shall ..." statement, merged acceptance).
2. For each P0-P2 board item **not already covered** by a `REQ-...` in
   `$DOCS\requirements.md`: add a new requirement `REQ-BRD-NN` (next free
   number) in section "Board-raised requirements" (create it before the
   master checklist if missing) in the document's usual format
   (Description, Tasks, Acceptance, Depends on, Priority, Effort, ETA,
   Roadmap: 9 and the BR ID). Add its checklist line `- [ ] REQ-BRD-NN ...`
   under a "**Board-raised**" group in section 18, and update the
   "**Count:**" line and the progress line at the top. Headings and
   checklist lines must stay one to one.
3. For a board item that **is** covered by an existing requirement: do not
   duplicate it. Add a line "**Board <date>:** <BR ID>, <what changed:
   priority raised / acceptance sharpened>" to that requirement, and change
   its priority or ETA only if the board says so.
4. P3 items stay in the board report only.
5. No em dashes in any file (repo test). Run `python -m unittest test_repo`
   in `tests/` afterwards.

## 5. Tracker and index (you)

- `$DOCS\board-reviews\ACTION-TRACKER.md`: one table across all reviews,
  one row per board item. Columns: `ID`, `Pri`, `Title`, `Seats`, `Area`,
  `Requirement` (REQ ID), `Status` (Open / In progress / Done / Won't do),
  `Raised`, `Last checked`, `Notes`. Add every new P0-P2; update earlier
  rows from the seats' follow-ups; never delete a row. Sort: open first, by
  priority, then date.
- `$DOCS\board-reviews\README.md`: add the review to the index (date,
  commit, scope, board mean, decision, link).

## 6. Report to the user

Give the decision, the board mean and pillar statuses, the must-fix-now
list, the new `REQ-BRD` requirements, the top five plan items and the owner
questions, with the paths of `BOARD-REPORT.md` and `ACTION-TRACKER.md`.
Commit only if the user asks.

## Running one seat

`/india-board-<seat>` runs a single seat into today's `$OUT` (writing a
minimal `_context.md` first if none exists). It does not update the report,
requirements or tracker; run `/india-board --resume` for that.

## Human reviewers

The AI board never replaces the human reviewers in `MEMBERS.md`. For
`--scope gate`, the report ends with a sign-off table (reviewer, role,
decision, date) that a person fills in; promotion to real money or higher
risk waits for it (roadmap 10.1, REQ-BOARD-05).
