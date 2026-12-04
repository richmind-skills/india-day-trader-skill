# Automated data source inventory and permission gate (REQ-BRD-02)

Every repeated fetch or archive source is recorded in
[`india_core/data_sources.json`](../india_core/data_sources.json) with a dated
check (`checked_on`), permission status, attribution, and retention rule.

| Source ID | Fetchers | Status (2026-12-04) | Attribution | Notes |
| --- | --- | --- | --- | --- |
| `broker_mcp` | Connected Broker MCP | `approved` | `broker` | User-authenticated daily session |
| `offline_fixture` | `--offline` / recorded tape | `approved` | `offline` | Local user files and recorded tape |
| `yahoo_chart` | `scan.py`, `entry.py`, `exit.py`, `timemachine.py`, `alerts.py`, `news.py` | `pending_terms_review` | `Yahoo Finance (indicative, delayed)` | Blocked from `--scheduled` / `--evaluation` until terms approved |
| `nse_archives` | `scan.py`, `exit.py`, `alerts.py`, `insiders.py` | `pending_terms_review` | `NSE India` | Blocked from unattended scheduled fetches until terms approved |
| `nse_api_filings` | `news.py`, `results.py`, `insiders.py` | `pending_terms_review` | `NSE India corporate filings` | Blocked from unattended scheduled fetches until terms approved |
| `google_news_rss` | `news.py` | `pending_terms_review` | Publisher source | Blocked from unattended scheduled fetches until terms approved |

## Enforcement

- `india_core/data_sources.py` (`check_source_permission`) blocks any source
  that is `unknown`, `prohibited`, or `pending_terms_review` on `scheduled`
  and `evaluation` paths.
- To approve a source after legal/terms review, record the written terms basis
  and update its `status` to `"approved"` and `checked_on` date in
  `india_core/data_sources.json`.
