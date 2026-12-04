# Longer History Data Decision (REQ-EVAL-06)

**Date:** 2026-12-04  
**Status:** Tape-first; paid intraday feed deferred pending W10 coverage review.

## Context

Yahoo Finance free 5-minute charts provide roughly 60 calendar days (~40-56
sessions) of unadjusted history and lack reliable 09:15 bar volumes and
historical corporate-action/survivorship metadata (`BR-2026-12-04-01/14`).

## Decision

1. **Primary long-history build (W5 onward):** Record every paper session via
   `india-paper` tape recorder (`trader-in/tape/<date>/`) and archive compressed
   tapes after close (`REQ-FEEDS-03`). Track weekly tape coverage in `paper.py
   report --week` and board context packs.
2. **Paid historical intraday source criteria (for W10 / swing evaluation):**
   Only adopt a licensed vendor dataset (e.g., authorized exchange vendor or
   Kite Connect historical + survivorship-adjusted universe list) if:
   - Tape coverage gaps exceed 5% of NIFTY 50 target sessions by W10, OR
   - Walk-forward and swing (`REQ-SWING-02`) require >= 2 years of split-adjusted
     history before recorded tape accumulates.
   - Written terms permit offline walk-forward and archive storage, with total
     monthly fee fitting within research budget caps.
