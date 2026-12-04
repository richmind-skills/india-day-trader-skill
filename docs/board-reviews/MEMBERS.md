# Review board: members and roles

> Who reviews the India day-trader pack, what each member is responsible
> for, and when they sit. Roadmap section 9; requirements REQ-BOARD-01
> (AI seats) and REQ-BOARD-05 (human reviewers). Formed 2026-12-04.
> Not financial advice: the board reviews a tool, it does not tell anyone
> to trade.

## 1. Purpose

The person who writes a strategy is the worst judge of it. The board
reviews both the **software** (is it correct and safe?) and the
**results** (is the edge real after costs and out of sample?), records a
decision, and turns its findings into requirements. Nothing moves from
paper to real money, to more risk, or to swing trading without it.

## 2. The AI board (Claude skills)

Installed from `board/` with `board/install.ps1` into `~/.claude/skills/`.
Run with `/india-board`; one seat alone with `/india-board-<seat>`.

| Seat | Code | Member | Skill | Responsible for | Scorecard criteria |
| --- | --- | --- | --- | --- | --- |
| 01 | MKT | NSE Market Practitioner | `/india-board-market` | Market mechanics are right today: sessions, CAS, square-off, bands and circuits, ticks, order types, fill realism | Session and square-off timing; bands, circuits and ticks; order types and products; opening-range mechanics; fill realism; universe and liquidity |
| 02 | QNT | Quantitative Analyst | `/india-board-quant` | Whether each setup's edge is real: sample, out of sample, bias, multiple testing, confidence after costs. Main vote on promotion | Sample size; out-of-sample evidence; bias control; statistics after costs; experiment hygiene; replay method |
| 03 | RSK | Risk Manager | `/india-board-risk` | Losses stay inside written limits: per trade, per day, open risk, gaps, circuits, correlation, kill switch, failures | Limits single-sourced; pre-trade enforcement; worst-case loss; portfolio risk; kill switch and failures; evidence limits were respected |
| 04 | EXE | Execution and Cost Analyst | `/india-board-execution` | Every rupee between signal and result: charges current, slippage, cost share of risk, paper vs real fills | Charges correct; single cost source; slippage realism; cost share of risk; paper vs real fills; cost levers |
| 05 | ENG | Software and Reliability Engineer | `/india-board-engineer` | Code does what it claims every day: tests, duplication, idempotency, restart, freshness, paper/live separation, scheduling | Money-path correctness; tests and isolation; duplication; idempotency and recovery; freshness and separation; operations |
| 06 | SEC | Security Officer | `/india-board-security` | Nothing can place an unapproved order or leak access: credentials, approval, yes rule, dashboard, automation, injection | Credentials; order approval; paper/live safety; dashboard and archive exposure; automation and injection; secrets hygiene |
| 07 | SWG | Swing Trader | `/india-board-swing` | The move to overnight holding: swing rules, gap sizing, events, GTT, capital split. Convened before swing goes live | Setup rules; gap risk; events; GTT; capital split; review routine |
| 08 | PSY | Trading Coach (behaviour) | `/india-board-coach` | Discipline and the human loop: rules followed, overrides, revenge trades, journal, decision load, alerts | Journal completeness; rule adherence; emotional patterns; decision load; alerts design; review routine |
| 09 | CMP | Compliance and Tax | `/india-board-compliance` | Rules and records: SEBI and exchange rules for retail algos, broker terms, advice boundary, tax questions, retention. Questions go to a qualified CA | Regulatory fit; broker terms; advice boundary; tax clarity; record keeping; data terms |
| 10 | CHR | Chair | `/india-board` | Prepares the evidence pack, convenes the seats one by one, checks every blocker against the code, decides approve / revise / reject, adds accepted findings to `docs/requirements.md` as `REQ-BRD-NN`, keeps the tracker | Board mean and pillar scores (Edge after costs, Loss control, Safety, Discipline, Rules and records, Swing) |

Every seat writes `docs/board-reviews/<date>/<NN>-<code>.md` in one shared
format (`board/india-board/references/member-report.md`): verdict,
scorecard, what works, findings `BRQ-<CODE>-NN` with evidence and
acceptance tests, votes, guidance, follow-up, build order.

### Rules every seat follows

- Read-only: no code or config edits, no broker calls, no orders, paper or
  real.
- Evidence for every finding (file and line, test, journal row).
- Stay in its own lens; point to another seat in one line.
- Rules and rates are dated; anything uncertain says "check current".
- Tax and legal points are questions for a qualified professional, never
  advice.

## 3. Human reviewers

The AI board never signs off real money alone. These people are needed
before the promotion gate (roadmap 10.1, planned W19). Names are for the
owner to fill in; leave "to be named" until a person has agreed.

| Role | Why needed | Name | Agreed on | Conflicts of interest |
| --- | --- | --- | --- | --- |
| Owner (strategy author) | Runs the pack, answers the board's questions, accepts or rejects decisions | Owner | 2026-12-04 | Author of the strategy: cannot be the only reviewer |
| Independent reviewer | At least one person who did not build the strategy reads the gate pack and signs the decision | to be named | | |
| Chartered Accountant (tax) | Tax treatment of intraday and swing income, turnover, audit, advance tax, records | to be named | | |
| SEBI-registered adviser (only if advice is wanted) | Any question that is investment advice rather than tool review | not needed yet | | |

Record any change of person here with the date.

## 4. When the board sits (roadmap 9.6)

| When | Scope (`/india-board --scope`) | Seats | Human sign-off |
| --- | --- | --- | --- |
| Every merged change to risk, broker, paper or fill code | `code` | ENG, SEC, RSK | No |
| Weekly during the paper pilot | `weekly` | QNT, EXE, PSY | No |
| Monthly | `full` | All nine (SWG once swing work exists) | No |
| Before real money, before raising risk, before swing goes live | `gate` | All nine | Yes: independent reviewer, and CA for tax questions |
| After an incident or a loss beyond plan | `incident` | RSK, ENG, MKT | No |

## 5. Decision rule

For each setup and each change put to the board: **approve**, **revise**
or **reject**, with reasons. A setup is promoted only when every present
seat scores it 7/10 or more and no P0 (blocker) is open. At the gate, the
human sign-off table must also say approve.

## 6. How the board's feedback becomes work

1. Seats raise findings `BRQ-<CODE>-NN`.
2. The chair merges them into board items `BR-<date>-NN`.
3. A P0-P2 item not already planned becomes a new requirement `REQ-BRD-NN`
   in [requirements.md](../requirements.md) (with a checklist line, and the
   count updated); one already planned gets a dated note on its existing
   requirement instead.
4. Every P0-P2 item gets a row in [ACTION-TRACKER.md](ACTION-TRACKER.md)
   until it is Done or Won't do.

So the requirements list grows with each review; that is expected.
