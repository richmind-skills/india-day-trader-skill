# Board review: Quantitative Analyst (Seat 02, QNT)
*Persona:* quant researcher who has built and killed hundreds of intraday strategies on Indian equities; trusts nothing that has not survived costs and out-of-sample data. *Reviewed:* 2026-12-04, commit 7417a8f (plus uncommitted work of 2026-12-04). *Scope:* full.

## 1. Verdict
There is no evidence of an edge for any setup, and the only evidence that exists points the wrong way. I pooled the four Time Machine history replays of 2026-12-04 (134 ORB trades, 52 distinct days, 2026-09-07 to 2026-12-03). The result: **net expectancy -0.226R per trade, 90 % day-bootstrap interval [-0.403, -0.049], profit factor 0.64**. That is in-sample and before any slippage. Adding 0.05 % slippage per side moves it to -0.397R. The single most important change: before the paper pilot produces one number, fix in writing how a setup is judged: the promotion gate, a variant log and a held-out period. Then make the replays pay slippage, so that nothing that follows can be tuned into looking good.

## 2. Scorecard
| Criterion | Score /10 | Why (one line) |
| --- | --- | --- |
| Sample size and coverage | 2 | 0 paper trades; 29-39 replay firings per stock from one 59-session window (Sep-Dec 2026), one regime. |
| Out-of-sample and walk-forward evidence | 1 | Everything is in-sample: the history replay and the MC pool use the same 59 sessions; no holdout, no walk-forward (REQ-EVAL-01 is W10). |
| Bias control (look-ahead, survivorship) | 5 | Closed-bar triggers, the plan day is out of the pool, intraday ratios avoid split jumps, and the stop is checked first. Fills are optimistic, the universe is today's NIFTY 500 and the entry window is not replayed. |
| Statistics after costs (expectancy, CI, drawdown) | 4 | Charges are modelled correctly and net R is printed; but only a mean: no slippage, no interval, no PF, no drawdown, no losing streak. |
| Experiment hygiene (variants counted, holdout) | 3 | Seeds are fixed and recorded, and the runs are reproducible (`test_same_seed_same_numbers`). There is no variant log, no promotion gate written before data, and no holdout. |
| Replay method soundness | 5 | Deterministic, well tested and honestly labelled. The MC pool is unconditional i.i.d. bars, with no volatility conditioning, yet its avg R is printed beside the history as if comparable. |
| **Overall** | **3.5** | mean 3.33, rounded to 3.5 |

## 3. What works (keep)
- **The history replay has no look-ahead.** The entry is the first bar that *closes* above the range high, at that close, and outcomes are checked only on later bars (`india-timemachine/timemachine.py:737-748`). The plan day is excluded from the pool (`full_sessions`, `timemachine.py:589-590`; test `test_today_is_not_in_the_pool`), and the in-progress tick is dropped (`test_the_in_progress_tick_is_dropped`).
- **Conservative bar resolution.** When one bar touches both the stop and the target, it counts as the stop, in both the MC (`timemachine.py:655-659`) and the history (`:742-748`).
- **The pool avoids corporate-action artefacts.** It uses ratios to the previous bar *within the same session* (`build_pool`, `timemachine.py:615-622`), so an overnight split or dividend gap never enters the pool.
- **Reproducible.** A fixed default seed 19 is recorded in every output, and the same seed gives the same numbers across Python versions (`test_same_seed_same_numbers`, `test_the_draws_are_stable_across_pythons`).
- **Charges are applied per trade at the trade's own size** (`net_R`, `timemachine.py:629-631`; `charges`, `:332-349`; `test_net_of_charges`). The report flags when charges turn a positive average negative (`verdict_notes`, `:986-989`).
- **The 2R verdict is judged against its break-even share, 1/(1+R), not 50 %** (`lean`, `timemachine.py:940-948`; `test_a_2r_target_is_judged_against_its_break_even`). This is a common mistake avoided.

## 3a. Edge ledger
Source: `trader-in/eval/tm-*.json`, field `history.trades` (ORB, 15-minute OR, stop `or_mid`, target 2R, MIS, about Rs 500 risk per trade). I recomputed the statistics; the 90 % intervals are bootstraps of 5,000 resamples: by trade for one stock, **by day** for the pooled row. No setup has paper or live trades. The variant count is unknown because nothing logs it.

| Setup | Trades (replay / paper / live) | Net exp. R [90 % CI] | PF net | Max DD (R) | OOS | Variants tried | Verdict |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ORB, CIPLA history | 32 / 0 / 0 | -0.450 [-0.747, -0.125] | 0.40 | 17.1 | no | unknown | failing |
| ORB, HCLTECH history | 34 / 0 / 0 | -0.395 [-0.663, -0.086] | 0.43 | 17.7 | no | unknown | failing |
| ORB, KOTAKBANK history | 39 / 0 / 0 | +0.023 [-0.294, +0.363] | 1.04 | 6.9 | no | unknown | no evidence |
| ORB, TECHM history | 29 / 0 / 0 | -0.116 [-0.430, +0.231] | 0.78 | 6.2 | no | unknown | no evidence |
| **ORB pooled (4 stocks, 52 days)** | **134 / 0 / 0** | **-0.226 [-0.403, -0.049]** | **0.64** | n/a | no | unknown | **failing (in-sample)** |
| ORB pooled + 0.05 %/side slippage | 134 / 0 / 0 | -0.397 | | | no | | failing |
| breakout_20d, reclaim_ma20, bull_flag, oversold, oversold_bounce (daily scanner) | 0 / 0 / 0 | none | | | | unknown | no evidence (no replay exists for them) |

Notes on the pooled ORB row:
- Gross is -0.079R and charges cost about 0.15R a trade. Of the 134 trades, 22 hit the target, 64 the stop and 48 were closed at flat-by.
- The median stop is 0.63 % of the price, so every 0.05 % of slippage per side costs about 0.17R. The setup as parameterised is cost-fragile.
- The four stocks were chosen because they triggered on 2026-12-04, not because of their past results, so this pooled sample is not selected on its own outcome. It is still in-sample and only 13 weeks long.

## 4. Findings summary
| ID | Pri | Type | Title | Area | Effort |
| --- | --- | --- | --- | --- | --- |
| BRQ-QNT-01 | P0 | Fix | Replay expectancy omits slippage and uses best-case fills; on these stops it decides the sign | india-timemachine | M |
| BRQ-QNT-02 | P1 | New | Pre-register the judging rules before Monday: promotion gate, variant log, holdout | docs, owner | S |
| BRQ-QNT-03 | P1 | New | Setup-level edge report pooled across stocks and days, with day-clustered CI, PF, drawdown and baselines | india-timemachine | M |
| BRQ-QNT-04 | P1 | Fix | The per-stock gate (net avg R >= 0, >= 20 firings) has almost no power and selects on noise | india-timemachine, india-risk | S |
| BRQ-QNT-05 | P1 | Fix | Monte Carlo avg R is not evidence of the setup's edge but is printed and used as if it were | india-timemachine | S |
| BRQ-QNT-06 | P2 | Fix | History replay does not apply the live entry rules (14:45 cut-off, volume filter) | india-timemachine | S |
| BRQ-QNT-07 | P2 | Fix | MC pool ignores the plan day's volatility; no Monte Carlo standard error is reported | india-timemachine | S |
| BRQ-QNT-08 | P2 | New | Universe and regime as of the trade date for any multi-stock evaluation | india-scanner, india-timemachine | M |

## 5. Findings

### BRQ-QNT-01 Replay expectancy omits slippage and uses best-case fills; on these stops it decides the sign
- **Priority / Type / Effort:** P0 / Fix / M
- **Problem (evidence):** Three things are wrong with the fills.
  - The history replay enters at the exact close of the trigger bar (`timemachine.py:740`, `e = round_to_tick(D[kk]["c"])`). In reality the order goes in after that close, so it fills at the next price or worse.
  - A stop always books exactly -1R, even when the bar opens below it (`:743-749`; the docstring admits it at `:41-42`).
  - `simulate` does the same (`:653-668`).
  - `grep -i slippage` finds nothing in `timemachine.py`, `entry.py`, `exit.py` or `size.py`.

  On the pooled ORB sample the median stop is 0.63 % of the price. At 0.02 / 0.05 / 0.10 % slippage per side the mean cost is 0.07 / 0.17 / 0.34R a trade, and pooled net expectancy falls from -0.226 to -0.294 / -0.397 / -0.568R. Any future positive replay number of +0.1R to +0.3R on stops this tight is within the size of the omitted cost.
- **Why it matters:** The yardstick is expectancy *after all costs*. A replay that skips a cost as large as the edge it measures overstates the edge, which is a P0 by the board's definition. It also feeds the gate (REQ-EDGE-01) and the confidence score (REQ-CONF-01).
- **Requirement:** The history replay and the Monte Carlo shall charge a configurable slippage on both legs, entry and exit (default at least 1 tick plus 0.03 % a side, from a dated fill-model file). A stop shall fill at min(stop, bar open) when the bar gaps through it. Both gross and net-of-slippage R shall be reported.
- **Acceptance:**
  1. Given a fixture trade with entry 1000, stop 994, 0.05 % slippage per side, when replayed, then `R_net` is about 0.167R lower than with zero slippage, and the output carries a `slippage` field.
  2. Given a fixture session whose stop bar opens 3 ticks below the stop, when replayed, then the trade's R is below -1.0 by those 3 ticks over the risk.
  3. `tm-*.json` records the fill-model version used.
- **Links:** REQ-EVAL-07 (P2, W11). Raise it to P0 and do it with REQ-PAPER-02 (W5), not after. REQ-EDGE-03 (cost-share rule needs the same slippage number). Fill rules themselves -> MKT, EXE.

### BRQ-QNT-02 Pre-register the judging rules before Monday: promotion gate, variant log, holdout
- **Priority / Type / Effort:** P1 / New / S
- **Problem (evidence):**
  - `docs/` holds only `board-reviews/`, `configuration.md`, the roadmap and `requirements.md`. There is no `docs/promotion-gate.md` (REQ-OPS-09) and no `docs/experiments.md` (REQ-EVAL-05, ETA W10).
  - Paper watches start Mon 2026-12-07 (`_context.md` section 5).
  - Roadmap 10.1 says the gate must be written "before collecting results". Its own example is not testable: "lower end of its 90 % confidence interval not far below zero".
  - Nothing yet declares which data is development and which is holdout. The 59 sessions to 2026-12-03 have already been looked at.
- **Why it matters:** Once paper numbers exist, every threshold, OR length, stop rule and target R chosen afterwards is fitted to them. Without a count of variants, nobody can deflate a result for multiple testing. This costs half a day now and is impossible to recover later.
- **Requirement:** Before the first paper trade, the pack shall hold a dated `docs/promotion-gate.md` with numeric thresholds and a dated `docs/experiments.md`. The experiments file shall list every setup variant tried so far (setup, OR minutes, stop rule, target R, filters, date, data window, result) and state the holdout. The holdout shall be: all sessions from 2026-12-07 on are evaluation-only, and no parameter is chosen on them.
- **Acceptance:**
  1. `docs/promotion-gate.md` exists with a date before 2026-12-07 and states numbers. For example: at least 100 paper trades over at least 8 weeks, including at least 2 rising and 2 falling NIFTY weeks; pooled net expectancy > 0 after slippage; lower bound of the 90 % day-bootstrap interval >= -0.05R; net PF >= 1.2; max drawdown <= 15R. The owner picks the numbers.
  2. `docs/experiments.md` lists at least the variant in use today (ORB 15 min, or_mid, 2R) with variant count n >= 1. Every board context pack quotes n.
  3. Any later change to a gate number carries a date and applies only to data after that date.
- **Links:** REQ-OPS-09 (move to W1), REQ-EVAL-05 (move from W10 to W1), REQ-EVAL-01. -> CHR for sequencing.

### BRQ-QNT-03 Setup-level edge report pooled across stocks and days, with day-clustered CI, PF, drawdown and baselines
- **Priority / Type / Effort:** P1 / New / M
- **Problem (evidence):**
  - The Time Machine judges one stock on one plan (`time_machine`, `timemachine.py:993`). Its history block reports only counts, `avg_R` and `avg_R_net` (`:762-771`): no interval, PF, drawdown or losing streak.
  - The edge ledger above had to be computed by hand from `tm-*.json`.
  - REQ-EVAL-03 (metrics) depends on REQ-PAPER-04 and REQ-EVAL-04 (baselines) on REQ-EVAL-01, so neither exists before W9-W11. The data to run them on replays exists today.
  - Trades of different stocks on the same day are correlated (same market), so a by-trade interval is too narrow. The pooled sample has 134 trades but only 52 independent days.
- **Why it matters:** The decision is per *setup*, not per stock. A setup with 134 in-sample trades at -0.23R must not be traded on the strength of one stock's 39-trade +0.02R. Baselines tell whether the setup beats a random entry with the same stops.
- **Requirement:** The pack shall offer an offline `history` mode that runs one setup rule over a list of symbols and their stored bars. It shall report trades, distinct days, gross and net R (with slippage), a 90 % bootstrap interval resampled by day, PF, max drawdown, worst losing streak, and the same statistics for a random-entry baseline with the same stop and target rule.
- **Acceptance:**
  1. Given the four 2026-12-04 `tm-*.json` inputs, the report shows n=134, days=52, net -0.226R (+-0.002) and an interval close to [-0.40, -0.05] at seed 19.
  2. Given a fixture where all trades fall on 2 days, the day-bootstrap interval is wider than the trade-bootstrap interval.
  3. Fewer than 30 trades prints "not enough to tell" (REQ-EVAL-03 rule).
- **Links:** REQ-EVAL-03 and REQ-EVAL-04 (pull the replay-data part forward to W2-W3), REQ-EVAL-02 (record the seed, code SHA and data window in the report).

### BRQ-QNT-04 The per-stock gate (net avg R >= 0, >= 20 firings) has almost no power and selects on noise
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):**
  - The owner's gate, and REQ-EDGE-01 as written, pass a stock when its own history net avg R is >= 0 with at least 20 firings (`_context.md` section 5; `requirements.md` REQ-EDGE-01).
  - Per-trade R has a standard deviation of about 1.04-1.27R here, so the standard error at 20-39 trades is 0.2-0.28R. A stock with true expectancy of -0.2R passes about 20-25 % of the time; a zero-edge stock passes about 50 %.
  - Applied across a watchlist of 81 hits (`trader-in/watchlist.json`), the gate picks the stocks with the luckiest 13 weeks. That is selection on in-sample noise: the passers' expected forward result is pulled back toward the setup mean (-0.23R here), not their own history.
  - The gate's evidence and the MC pool are the same 59 sessions (`build_pool` and `history_replay` both take `sessions`, `timemachine.py:1083-1110`), so the two are not independent confirmations.
- **Why it matters:** A gate that lets a losing setup through on lucky stocks will produce paper trades with negative expectancy while looking disciplined. Worse, its passers will look "confirmed".
- **Requirement:** The gate shall be decided first at setup level (BRQ-QNT-03: the pooled lower bound must meet the promotion-gate threshold). Any per-stock term shall use the shrunk estimate, measured x n / (n + k) with k = 50, and the lower end of its interval, not the raw mean.
- **Acceptance:**
  1. Given a setup with pooled net -0.226R, when any stock's history is +0.3R on 30 trades, the gate blocks.
  2. Given a stock with 39 trades at +0.023R, the shrunk value is 0.023 x 39/89 = +0.010R and the reported interval is printed beside it.
  3. A test shows that on 200 synthetic zero-edge stocks with 30 trades each, at most 10 % pass the new per-stock term (seeded).
- **Links:** REQ-EDGE-01 (sharpen acceptance), REQ-CONF-02 (move the shrinkage into the gate, not only into allocation), REQ-CONF-01. -> RSK for where the block lives.

### BRQ-QNT-05 Monte Carlo avg R is not evidence of the setup's edge but is printed and used as if it were
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):**
  - `build_pool` draws from *all* past sessions' bars at that time of day, whatever happened in them (`timemachine.py:615-622`). `simulate` then draws each bar independently (`:652-653`).
  - The pool is not conditioned on the day being a breakout day, so the MC carries no information about the ORB signal. Its `avg_R` measures the last 60 days' intraday drift and the stop and target geometry.
  - The data shows it. The MC and history avg R have opposite signs for CIPLA (+0.157 vs -0.290 gross) and TECHM (-0.124 vs +0.010). For KOTAKBANK the MC gives target-first 0.8 % while its own history hit the target in 10 of 39 firings (26 %).
  - The report prints the MC "Average R" first and the verdict line ("Leans toward the target...") is computed only from the MC (`verdict`, `:951-971`; `report`, `:1139-1170`).
- **Why it matters:** An owner reading "Leans toward the target, avg R +0.157" reads an edge where the setup's own history says -0.45R net. That is a soft overstatement of the edge.
- **Requirement:** The Time Machine shall label the MC block "path scenario: not evidence of the setup's edge" and base its verdict line on the history replay (with n and interval) when one exists. No gate, confidence score or allocation shall read `mc.avg_R` or `mc.avg_R_net`.
- **Acceptance:**
  1. Given `tm-CIPLA.json` inputs, the first verdict line cites the history (32 trades, net -0.450R) and the MC block carries the label.
  2. A test greps the gate and confidence code and asserts that no reference to `mc.avg_R` exists.
  3. Optional: the report prints the MC-vs-history sign disagreement as a warning.
- **Links:** REQ-EDGE-01, REQ-CONF-01, REQ-EVAL-07 ("scenario, not prediction" label).

### BRQ-QNT-06 History replay does not apply the live entry rules (14:45 cut-off, volume filter)
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** `history_replay` accepts any trigger up to the `--until` bar (`timemachine.py:737`, `range(n, L + 1)`). The live rule stops new entries at 14:45 (`india-entry/entry.py:92`, `DEFAULTS["no_entries_after"]`). KOTAKBANK's history has a 14:50 entry. `entry.py` can also require a volume multiple (`--min-volume-x`, `entry.py:25-27`, `:909-912`) that the history never applies. The replayed rule is therefore not the traded rule.
- **Why it matters:** Evidence about a rule other than the one traded is not evidence. The size of the error is small today (1 of 134 trades) but grows with every filter added.
- **Requirement:** The history replay shall apply the same entry window and filters as `entry.py`, read from the same config, and record them in `history.rule`.
- **Acceptance:**
  1. Given a fixture session whose only close above the range is at 14:50, the history records no trade with the default config.
  2. With `min_volume_x 1.5` in the plan, a trigger bar at 1.2x is skipped in the history.
- **Links:** REQ-CORE (shared rule code), MKT finding on the entry window.

### BRQ-QNT-07 MC pool ignores the plan day's volatility; no Monte Carlo standard error is reported
- **Priority / Type / Effort:** P2 / Fix / S
- **Problem (evidence):** Bars are scaled only by the price (`timemachine.py:654`), not by the volatility. A day wide enough to make an opening-range breakout is usually more volatile than the average day in the pool, so the probability of reaching the stop or the target is biased. KOTAKBANK MC "neither" is 84 % (`tm-KOTAKBANK.json`, `mc.p_neither`) against 12 of 39 closes in its history. The report prints percentages to 0.1 % with no Monte Carlo error. With 10,000 paths the error on avg R is about 0.01R, small, but it is unstated.
- **Why it matters:** As a filter or for planning the flat-by, a scenario run that misjudges the day's volatility misleads. Stating the error stops people from reading the third decimal.
- **Requirement:** The MC shall offer a volatility-matched mode that scales each drawn bar's ratio by the plan day's opening-range width over the pool's average OR width (flag on, default recorded). It shall report the standard error of `avg_R`.
- **Acceptance:**
  1. Given a fixture whose plan-day OR is twice the pool average, the matched mode raises `p_target + p_stop` against the plain mode.
  2. Every `mc` block has `avg_R_se`.
- **Links:** REQ-EVAL-07.

### BRQ-QNT-08 Universe and regime as of the trade date for any multi-stock evaluation
- **Priority / Type / Effort:** P2 / New / M
- **Problem (evidence):** The universe is today's list (`trader-in/universe.txt`, NIFTY 500, written 2026-12-04). Past index membership is not kept, and no NIFTY regime is recorded per session. The roadmap asks for coverage of "rising and falling NIFTY weeks" (roadmap 10.1), but nothing measures it. The current evidence window (2026-09-07 to 2026-12-03) is a single 13-week regime (its direction is unverified: no NIFTY series was read).
- **Why it matters:** A pooled evaluation (BRQ-QNT-03) over today's survivors overstates results, and a gate that requires both regimes cannot be checked.
- **Requirement:** Evaluations shall use the universe as of each session (dated universe snapshots saved daily from now on). Each session shall be tagged with the NIFTY 50 regime (for example the weekly return sign and the 20-day trend), and the report shall break expectancy down by regime.
- **Acceptance:**
  1. `trader-in/universe/<date>.txt` is written every trading day by the scan.
  2. The edge report shows n and net R per regime tag.
- **Links:** REQ-EDGE-05 (regime on every trade), requirements line 1553 (survivorship-free universe for swing), REQ-STORE (archive keeps the snapshots).

## 6. Votes
| Setup or change | Vote | Score /10 | Reason |
| --- | --- | --- | --- |
| ORB intraday setup (entry + exit + Time Machine gate) | revise | 2 | Pooled in-sample net is -0.226R with a 90 % interval wholly below zero (-0.40 to -0.05), and that is before slippage. Not eligible for anything beyond paper. Continue paper only as a pre-registered measurement (BRQ-QNT-02), with slippage in every number (BRQ-QNT-01). Missing for promotion: at least 100 paper trades over at least 8 weeks in both regimes; pooled net > 0 after slippage with day-bootstrap lower bound >= -0.05R; PF >= 1.2; variant count logged; agreement with the slippage-charged replay. Consider pre-registering 1-2 alternatives (for example 30-minute OR, or_low stop, 1.5R) now, counted as variants, rather than tuning later. |
| Mon 2026-12-07 paper watches on CIPLA and KOTAKBANK | approve (paper only) | 4 | As practice, harmless and useful: the trades of stocks that failed the gate are a control group that tests whether the gate has any power. They must be tagged `gate: fail` in the journal and reported apart from gate-passing trades, never pooled into "setup evidence" without the tag. CIPLA's history is -0.45R net: expect to lose. |
| Local dashboard and daily archive (india-dashboard) | approve | 7 | Outside my lane except one point: the daily SHA-256 archive is the raw material for a reproducible, longer history (REQ-EVAL-02, REQ-EVAL-06). Make sure `trader-in/eval/tm-*.json` and the bar data behind them are in it. |
| Roadmap sequencing | revise | 5 | Pull forward cheap research hygiene that must come before data: REQ-OPS-09 and REQ-EVAL-05 to W1, and the replay-data part of REQ-EVAL-03/04 to W2-W3 (BRQ-QNT-03). Raise REQ-EVAL-07 from P2/W11 to P0 alongside REQ-PAPER-02 (W5). Evaluation at W8-W16 is too late to know whether the pilot measures a setup worth piloting. |

## 7. Guidance and questions for the owner
- **Judge the setup, not the stock.** One stock's 30 trades have a standard error of about 0.2R. Use the pooled setup figure and treat any per-stock number as noise until shrunk.
- **Write the numbers down before you look.** The promotion gate, the variant list and the holdout start date go in the repo with today's date. Any later change applies only to later data.
- **Count every variant you try**, including the ones you only "looked at" in the Time Machine. With 10 variants tried, a 90 % interval that just clears zero is what luck alone produces.
- **Tight stops make costs dominant.** At a 0.6 % stop, charges are 0.08-0.17R and each 0.05 % of slippage another 0.17R. REQ-EDGE-03 (cost share <= 10 % of risk) would have blocked CIPLA (charges 0.171R) on charges alone.
- **Read the Monte Carlo as weather, not climate.** It tells you how far price may wander by flat-by; it does not tell you whether ORB works.
- **Use paper trades of stocks that failed the gate as your control group** to learn whether the gate itself adds anything.

Questions:
1. How many Time Machine runs, OR lengths, stop rules and target R values were tried before settling on 15 min / or_mid / 2R? Even a rough count is needed for `docs/experiments.md`.
2. Will you accept "stop the ORB pilot" as a possible outcome of the pre-registered gate, and at what point (for example pooled net upper bound < 0 after 60 paper trades)?
3. Do you want a paid intraday history source evaluated now (REQ-EVAL-06)? Thirteen weeks of Yahoo bars cannot show behaviour across regimes; the tape recorder needs months.

## 8. Follow-up on earlier actions
First review.

## 9. Recommended order
1. BRQ-QNT-02: half a day, and it must happen before Monday's first paper trade or it loses its value.
2. BRQ-QNT-01: every number after this depends on fills that pay slippage; do it with REQ-PAPER-02.
3. BRQ-QNT-05: stops the MC from reading as edge evidence; small change in the report and the verdict.
4. BRQ-QNT-03: the setup-level edge report on replay data, the basis for every vote.
5. BRQ-QNT-04: rebuild the gate on the setup-level result with shrinkage.
6. BRQ-QNT-06: replay exactly the traded rule.
7. BRQ-QNT-08: start saving dated universe snapshots now (cheap); the regime breakdown follows.
8. BRQ-QNT-07: scenario-quality improvement, last.
