# Direct Broker Data API Decision (`REQ-PILOT-13`)

Date: 2026-12-04
Status: Evaluated (deferred pending owner subscription decision before W18)

## Question

Should `/india-autopilot` use a direct broker market-data API (for example Zerodha Kite Connect REST/WebSocket) after morning login, instead of delegating intraday quote pulls through Claude MCP tools or Yahoo fallback?

## Trade-offs evaluated

1. **Cost and terms:**
   - Kite Connect personal/connect pricing and historical add-on fees apply per month.
   - Redistribution of raw exchange ticks to external cloud hosts is restricted under exchange terms; keeping quotes and tape on the local Windows machine complies cleanly with personal use.
2. **Token security:**
   - Daily `request_token` -> `access_token` exchange occurs once after morning login.
   - Tokens must be stored exclusively under `%LOCALAPPDATA%\india-trader\kite_token.json` (`default_token_file()`), outside the repository and outside Google Drive (`REQ-SET-02`, `REQ-SEC-01`).
3. **Reliability impact:**
   - Direct REST polling eliminates LLM turn latency (~5-15s per bar) and prevents Claude session quota exhaustion across 6.25-hour sessions.
   - Paper mode (`A1`) remains safely functional on Feed B (`yahoo` fallback, labelled `indicative`) whenever no broker login occurs by `09:25 IST`, while live mode (`A2`) remains blocked/disarmed without an authenticated session.

## Decision

- Keep the broker/feed adapter boundary inside `india-autopilot/autopilot.py` and `india-paper/paper.py` source-agnostic (`kite_mcp`, `kite_connect`, `yahoo`, `tape`) so switching to direct Kite Connect requires zero changes to risk, allocation, or fill logic.
- Defer paid Kite Connect activation until explicit owner approval at W18 (or before staging `A2`).
