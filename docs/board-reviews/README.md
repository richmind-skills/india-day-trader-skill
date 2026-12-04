# Board reviews

Reviews of the India day-trader pack by the review board. Members, roles
and rules: [MEMBERS.md](MEMBERS.md). Open actions:
[ACTION-TRACKER.md](ACTION-TRACKER.md).

## How to run

```text
/india-board                      # full board, all seats, today
/india-board --scope code         # ENG, SEC, RSK after a code change
/india-board --scope weekly       # QNT, EXE, PSY during the paper pilot
/india-board --scope gate         # all seats + human sign-off before real money
/india-board --resume --date D    # continue an interrupted review
/india-board-risk                 # one seat alone
```

Each review writes `docs/board-reviews/<date>/`: `_context.md`,
`01-mkt.md` ... `09-cmp.md`, `BOARD-REPORT.md`. The chair adds accepted
findings to `docs/requirements.md` as `REQ-BRD-NN` and to the tracker. Mark
a tracker row Done when its requirement's acceptance passes.

## Index

| Date | Commit | Scope | Board mean | Decision | Report |
| --- | --- | --- | --- | --- | --- |
| 2026-12-04 | 7417a8f | full | 4.0/10 | Revise; remain paper-only | [BOARD-REPORT.md](2026-12-04/BOARD-REPORT.md) |
