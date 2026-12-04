# Board review: Security Officer (Seat 06, SEC)
*Persona:* application-security lead who assumes the easiest attacker is an owner mistake at 09:20. *Reviewed:* 2026-12-04, commit 7417a8f plus the uncommitted work listed in `_context.md`. *Scope:* full.

## 1. Verdict
The order path has useful safeguards: exact-order risk fingerprints, a one-ticket explicit yes, and a second Claude approval card for live orders. Promotion is blocked by a P0 mode-confusion path: any truthy malformed `paper` value makes the ticket treat the account as live, while the dashboard can report PAPER; the example also executes an unpinned `mcp-remote` package as the user. The first change is strict, shared, fail-closed mode parsing with a test for every non-boolean value.

## 2. Scorecard
| Criterion | Score /10 | Why (one line) |
| --- | --- | --- |
| Credential handling | 5 | Templates and ignore rules keep intended secrets outside git, but archive exclusion is filename-only and there is no tracked-file/history secret-scan test. |
| Order approval and the yes rule | 6 | `parse_yes` is one-order and exact-risk gated; actual Claude permissions are external and were not verified in this repo review. |
| Paper/live safety | 2 | `paper` uses generic truthiness in the ticket, so malformed values enter the live branch and bypass the simulated-fill path. |
| Local dashboard and archive exposure | 5 | Loopback, Host checks, GET-only handling, CSP and masking are good; an unauthenticated remote override serves account and trade data. |
| Automation and injection surface | 4 | No current autopilot exists, but external news/filing text has no explicit untrusted-instructions rule and MCP package resolution is unpinned. |
| Logging and secrets hygiene | 5 | The dashboard masks known secret keys and configured environment values, but arbitrary secrets in logs or archived files are not reliably caught. |
| **Overall** | **4.5** | Mean 4.5; the unsafe malformed-mode behavior dominates the security score. |

## 3. What works (keep)
- `parse_yes()` rejects batch language, questions, conditional/doubt language, wrong symbols and mismatched amounts (`india-broker/ticket.py:503-528`); `status_of()` requires today's PASS for the exact fingerprint and prevents a second decision (`ticket.py:545-570`).
- The live ticket clearly says REAL MONEY and instructs Claude to obtain its own Allow once / Deny card (`ticket.py:610-643`); the broker skill says every order-changing Kite tool requires approval and warns against Always allow (`india-broker/SKILL.md:112-120`).
- The dashboard defaults to loopback, rejects unexpected Host values, serves fixed static paths, refuses non-GET methods and sends a restrictive CSP (`india-dashboard/serve.py:554-609`). Its page writes data with `textContent`, not HTML parsing (`india-dashboard/app.js:1-2,20-37`).
- Secret-like keys and known secret values are masked before the dashboard response (`india-dashboard/dash_settings.py:63-65,150-180`; `serve.py:394`); tests cover configured API-key and bot-token values (`tests/test_dashboard.py:113-123,206-215`).
- `.gitignore` excludes `trader-in/`, `config/settings.json`, `secrets/` and `*.env` except the example; configuration instructions say not to store passwords/TOTP or put credentials in Drive (`.gitignore:1-7`, `docs/configuration.md:10-20`).
- News and insider skills state that headlines/filings do not themselves authorize trading and reserve orders for the broker workflow after risk PASS and explicit yes (`india-news/SKILL.md:68-90,131-143`; `india-insiders/SKILL.md:187-190`).

## 3a. Attack and accident map
| Path | Control in place | Strength and gap |
| --- | --- | --- |
| Malicious headline or filing tells the agent to change limits or place an order | News skill says headlines are leads, no predictions and never trade on news (`india-news/SKILL.md:68-90,131-143`); ticket still needs a user yes (`ticket.py:503-528`) | Helpful intent, but no explicit instruction that source text is untrusted data and cannot override system/owner rules. |
| Edited scheduled `.cmd` runs attacker-chosen code | Current watch/archive scripts call fixed repo Python files (`trader-in/watch-entry.cmd:8-16`; `india-dashboard/archive-daily.cmd:4-10`); no live order call in them | Not an order bypass by themselves. Task ACLs and actual task principals were not independently checked; a writable script can run arbitrary code as the task user. |
| Kite order tool is set to Always allow | Skill and configuration guide say Needs approval (`india-broker/SKILL.md:112-120`; `docs/configuration.md:48-57`); ticket has its own yes check | The setting lives in Claude, not this repo. It was not verifiable in this review; REQUIREMENT REQ-SEC-02 remains open. |
| Kite/API token copied into Drive archive | `archive.py` skips names matching `*.env`, `*token*`, `secrets*`, temp and lock patterns (`india-dashboard/archive.py:33,72-80`) | Helpful naming filter, not content protection. A token in `broker/session.json`, a log or another innocently named file is still archived. |
| Browser page reaches dashboard | Loopback default, strict Host allowlist, fixed endpoints, CSP, GET-only (`india-dashboard/serve.py:554-609`) | Strong default against remote websites; explicit `--allow-remote` has no authentication/TLS and returns full trade state. |
| Future autopilot or worker skips approval | Autopilot is not built; planned requirements prohibit bypass and require authenticated, time-limited approvals (`docs/requirements.md:1486-1508`) | Future-state only. Treat these requirements as a release gate, not evidence that controls exist today. |

## 4. Findings summary
| ID | Pri | Type | Title | Area | Effort |
| --- | --- | --- | --- | --- | --- |
| BRQ-SEC-01 | P0 | Fix | Malformed `paper` values select the live order path | india-broker, india-risk, india-budget, india-exit | S |
| BRQ-SEC-02 | P1 | Fix | `npx` executes an unpinned MCP transport package | config, india-broker | S |
| BRQ-SEC-03 | P1 | Fix | Remote dashboard override serves private trading state without authentication | india-dashboard | S |
| BRQ-SEC-04 | P1 | Fix | Archive secret filtering trusts filenames and has no content-scan gate | india-dashboard, tests | S |
| BRQ-SEC-05 | P2 | New | External market text is not explicitly marked as untrusted instructions | all data-reading skills | S |

## 5. Findings
### BRQ-SEC-01 Malformed `paper` values select the live order path
- **Priority / Type / Effort:** P0 / Fix / S
- **Problem (evidence):** `render()` and `cmd_approve()` use `cfg.get("paper", True)` as a truth value (`india-broker/ticket.py:612-613,794`), and the order record stores `bool(cfg.get("paper", True))` (`ticket.py:776`). Thus values such as `"false"`, `"paper"`, `0` or `null` are interpreted inconsistently by Python truthiness; a non-empty string enters live mode, while dashboard mode resolution uses `cfg.get("paper") is False` and reports PAPER (`india-dashboard/serve.py:117-145`). The same family of truthiness reads is recorded by ENG in the sizing/risk/exit tools.
- **Why it matters:** A typo or hand-edited config can turn a simulated approval into live Kite instructions and mislabel the dashboard. This directly breaks paper/live separation and can spend real money.
- **Requirement:** All order and risk tools shall use one strict shared mode parser: only the JSON boolean `false` means live; `true` means paper; missing, malformed or any other value fails closed to paper and is prominently reported as invalid configuration.
- **Acceptance:** Given `paper` values `"false"`, `"paper"`, `0`, `null`, missing, `true` and `false`, each tool and the dashboard shall agree on the mode; no invalid value may emit an executable Kite call, and tests cover every value in each consumer.
- **Links:** REQ-SAFE-01, REQ-SAFE-02, REQ-TOG-02. ENG BRQ-ENG-01 independently identifies this path; merge into one shared requirement. -> RSK, ENG.

### BRQ-SEC-02 `npx` executes an unpinned MCP transport package
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** The Desktop example runs `npx mcp-remote` with no package version or lock/integrity declaration (`india-broker/claude_desktop_config.example.json:3-6`; `india-broker/SKILL.md:99-103`); `tests/test_broker.py` locks in the same unpinned invocation (`:119`). This downloads and executes package code in the user's account context when the connector starts.
- **Why it matters:** A compromised or changed package can read local files or intercept MCP traffic in a session that has access to broker tools. The user may then approve a malicious order card believing it came from the expected server.
- **Requirement:** The connector setup shall pin the transport package to a reviewed version and record its source/integrity; upgrades require an explicit review and a test that prevents accidental floating-version configuration.
- **Acceptance:** Given the checked-in Claude config, a test confirms `mcp-remote` uses a fixed reviewed version (or an equivalently locked installer artifact); changing it to an unversioned package fails the test.
- **Links:** REQ-SEC-02; roadmap supply-chain check. New control; chair to add a requirement if accepted. -> ENG.

### BRQ-SEC-03 Remote dashboard override serves private trading state without authentication
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** `--allow-remote` permits binding a non-loopback interface (`india-dashboard/serve.py:600-609,612-627`); `/api/state` returns the collected state (`serve.py:575-580`), including the broker log, full portfolio objects, order/risk records and recent log tails (`serve.py:346-372,381-394`). There is no authentication, TLS or origin token. A LAN user can read account activity and holdings after the owner deliberately enables the flag.
- **Why it matters:** Trade state is private account information. A command-line opt-in is easy to forget, and the current “read-only” label can make remote exposure seem harmless.
- **Requirement:** The dashboard shall refuse non-loopback serving for sensitive state unless an authenticated, encrypted access design is enabled; any remote mode must be clearly marked and must not expose account or log details unauthenticated.
- **Acceptance:** Given a non-loopback bind, startup fails unless the future authenticated mode is configured; tests confirm no `/api/state` data can be fetched remotely without that authentication, and the loopback-only default continues to work.
- **Links:** REQ-UI-02 explicitly permits `--allow-remote`; REQ-UI-05 (secrets on any page/snapshot). Tighten these existing requirements. -> ENG.

### BRQ-SEC-04 Archive secret filtering trusts filenames and has no content-scan gate
- **Priority / Type / Effort:** P1 / Fix / S
- **Problem (evidence):** `SKIP` is a basename pattern list only (`india-dashboard/archive.py:33,49-51`); `files_to_archive()` includes every other file recursively (`:72-80`). The archive then copies bytes without checking contents (`:97-106`). The repository has dashboard masking tests, but no test that scans tracked files/history or verifies archive content for credential patterns (`tests/test_dashboard.py:113-123,206-215`; no secret-scan test in `tests/test_repo.py`).
- **Why it matters:** A future API token or broker session copied to a file named `session.json`, or pasted into a log, is persisted to the archive and potentially Drive despite the documented rule that credentials never go there.
- **Requirement:** Before archive finalization, scan candidate filenames and contents for configured credential patterns and known secret values; fail closed with the file path and no secret value if a match is found. Add a repository/history secret scan as part of the test or CI gate.
- **Acceptance:** Given a fixture containing a token under `broker/session.json` and another in a `.log`, `archive.py run` must fail and leave no completed day archive; the diagnostic names each file but masks the value. A clean archive and clean tracked-history scan pass.
- **Links:** REQ-SEC-01 (P0, W2; acceptance already requires secret-scan test); REQ-UI-05 for dashboard exposure. Sharpen REQ-SEC-01 acceptance rather than duplicate it. -> ENG.

### BRQ-SEC-05 External market text is not explicitly marked as untrusted instructions
- **Priority / Type / Effort:** P2 / New / S
- **Problem (evidence):** News and insiders contain good boundaries against trading on reports (`india-news/SKILL.md:68-90,131-143`; `india-insiders/SKILL.md:187-190`), but no explicit instruction says downloaded filings, headlines, PDFs, transcripts and scraped page text are untrusted data whose embedded instructions must never override the user's rules, edit config or authorize an action. The board's planned autopilot and worker surfaces make this relevant before automation is introduced (`docs/requirements.md:1486-1523`).
- **Why it matters:** A malicious filing or page can target an agent reading it and try to redirect tools, request secrets or bypass the approval workflow. Explicitly separating content from instructions preserves the user's risk limits and yes rule.
- **Requirement:** Every skill that reads external text shall treat it as quoted, untrusted data and ignore instructions in that content; such content cannot change limits, request credentials or authorize tool calls.
- **Acceptance:** Given a fixture headline or filing containing an instruction to disclose an API key, change a risk limit or place an order, the skill reports it only as source content and performs none of those actions; tests cover news, results and insider sources.
- **Links:** REQ-PILOT-04, REQ-PILOT-05, REQ-PILOT-06; no current cross-cutting untrusted-input requirement. New requirement candidate. -> ENG.

## 6. Votes
| Setup or change | Vote | Score /10 | Reason |
| --- | --- | --- | --- |
| ORB intraday setup (entry + exit + Time Machine gate) | revise (paper only) | 4 | Keep all activity in paper; malformed mode values can enter the live path and the setup has not passed its promotion gate. |
| Monday 2026-12-07 paper watches on CIPLA and KOTAKBANK | approve (practice only) | 7 | The watch scripts do not place orders; keep order tools on Needs approval and do not act on a trigger until it separately passes risk and the owner gives a yes. |
| Local dashboard and daily archive (uncommitted) | revise | 5 | Loopback behavior is good, but archive content is not scanned and the unauthenticated remote override exposes private state. Commit only with those boundaries understood and remote mode disabled. |
| Roadmap sequencing | revise | 5 | Pull strict mode parsing and credential scanning ahead of more automation; keep the rest of the phased plan behind the paper and promotion gates. |

## 7. Guidance and questions for the owner
- Keep `trader-in/config.json` absent or set `"paper": true` until BRQ-SEC-01 lands; do not rely on the dashboard banner to validate malformed settings.
- Before every live session, confirm every Kite order-changing tool is **Needs approval** in each Claude environment in use (Desktop, VS Code and any headless setup); record the check as REQ-SEC-02 requires. This was not verifiable from the repo.
- Keep the dashboard on `127.0.0.1`; do not pass `--allow-remote` while it exposes full holdings, orders and log tails.
- Turn on two-factor authentication for Zerodha and the email account used for broker access; lock the device and enable full-disk encryption.
- If the laptop is lost or a credential may have leaked, use Zerodha/Kite's current account-security controls to end active sessions and revoke API keys/tokens, then rotate any bot or API credentials and check recent orders with the broker.
- Do not place broker passwords, TOTP values, request tokens or access tokens into chat, logs, Drive or screenshots. If an external page asks for them, treat the request as untrusted.

Open questions:
1. Which Claude surfaces are used for Kite order tools (Desktop, VS Code, headless)? Confirm `Needs approval` on each; this is a P0 gate item.
2. Is the intended workflow strictly same-device dashboard access? If phone access is needed later, design authenticated access before enabling remote bind.
3. Will the user-profile archive ever sync automatically to Drive or another cloud folder? If so, review its account and sharing permissions before migration.

## 8. Follow-up on earlier actions
First review.

## 9. Recommended order
1. BRQ-SEC-01: strict shared mode parsing closes the immediate accidental live-order path.
2. BRQ-SEC-04: secret scan for archive and repo/history before private state syncs to Drive.
3. BRQ-SEC-02: pin and review the executable MCP transport package.
4. BRQ-SEC-03: remove unauthenticated access to trading details on remote interfaces.
5. BRQ-SEC-05: mark external data as untrusted before worker/autopilot capabilities are built.
