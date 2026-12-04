# Incident Register

Every trading, data, fill, reconciliation, and risk incident is logged here
and reviewed by `RSK`, `ENG`, and `MKT` within 2 trading days (REQ-BOARD-06).

Zero unresolved P0/P1 incidents is a hard requirement of the promotion gate
([promotion-gate.md](promotion-gate.md)).

## Severity levels

- **SEV-1 (Blocker):** Any live order discrepancy, missing risk pass, leaked secret,
  or broken kill switch. Live stays disarmed until root cause and fix are closed.
- **SEV-2 (Degraded):** Stale feed, stuck circuit position, reconciliation rebuild,
  missed scheduled run, or tape gap over 2 minutes. New entries blocked until cleared.
- **SEV-3 (Minor):** Non-blocking warning, fallback to indicative source during paper
  practice, or doc mismatch.

## Template

| ID | Date (IST) | Severity | Area | Summary | Detection | Impact | Root cause | Fix & preventive test | Owner | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| INC-000 | YYYY-MM-DD | SEV-2 | feed/paper/risk/broker | Short description | Tool / alert | Orders affected | Root cause | PR / test ID | ENG/RSK | open / closed |

## Register

| ID | Date (IST) | Severity | Area | Summary | Detection | Impact | Root cause | Fix & preventive test | Owner | Status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| INC-2026-12-04-01 | 2026-12-04 | SEV-2 | repo-tests | `test_no_us_pack_paths_left_in_the_skills` raised PermissionError opening `__pycache__` on Windows | Windows suite run | Blocked test verification | Directory walk did not skip `__pycache__` directories | Skip directories and `__pycache__` in `tests/test_repo.py` (`REQ-MAINT-01`) | ENG | closed |
| INC-2026-12-04-02 | 2026-12-04 | SEV-2 | console-encoding | Scanner crashed with `UnicodeEncodeError` on `cp1252` Windows console printing INR symbol | CLI manual run | Interrupted scan output | stdout/stderr defaulted to cp1252 on Windows | Reconfigure stdout/stderr to UTF-8 in all tools + `tests/test_console.py` (`REQ-MAINT-05`) | ENG | closed |
