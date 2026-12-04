# Configuration: broker connection, paper trading and Google Drive

> Where every setting, connection and secret goes. Companion to
> [requirements.md](requirements.md) (REQ-SET-01 to 04) and the
> [roadmap](reliability-and-paper-trading-roadmap.md). Version 1.0, 2026-12-04.

## 1. The one rule for credentials

**Your Zerodha password and TOTP are never stored anywhere and never typed
into the chat.** You log in on Zerodha's own page in your browser. API keys
and tokens (only needed for optional features) live **outside the repo** and
**outside Google Drive**: in Windows user environment variables or in a file
under your user profile that only you can read.

## 2. Where everything goes

| What | Where it lives | In git? | On Drive? | Needed today? |
| --- | --- | --- | --- | --- |
| Zerodha password, TOTP | Nowhere. Typed only on Zerodha's login page | No | No | At each daily login |
| Kite MCP connection (broker data, order tickets) | Claude's MCP settings: `claude mcp add ... kite https://mcp.kite.trade/mcp` (or Claude Desktop config, see `india-broker/claude_desktop_config.example.json`) | No (Claude's own config) | No | Yes |
| Kite order tools approval | Claude's tool permissions: every order tool on **"Needs approval"** | No | No | Yes |
| Kite Connect API key and secret (optional, later) | Windows user environment variables `KITE_API_KEY`, `KITE_API_SECRET`, or `%USERPROFILE%\.india-trader\secrets.env` | No | No | No |
| Kite Connect daily access token (optional, later) | `%LOCALAPPDATA%\india-trader\kite_token.json` (expires every day) | No | No | No |
| Telegram bot token, chat ID (optional) | Environment variables `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` | No | No | No |
| Trading rules (budget, max loss, trades a day, entry window, `paper`) | `trader-in/config.json` (copy of `india-budget/config.example.json`) | No (`trader-in/` is ignored) | Archive copy only | Yes |
| Paper/live switch | Today: `"paper": true` in `trader-in/config.json`. Later: `trader-in/mode.json`, written only by `mode.py` | No | No | Yes |
| Paper (dummy) trading connection: engine, price feed, fill model, ledger | `config/settings.json` → `paper` (copy of `config/settings.example.json`) | No | No | From W4 (`/india-paper`) |
| Daily archive folder | Today: `~/india-trader/archive` on the local disk (`storage.archive_dir`). After Drive is connected: `TRADER_ARCHIVE` environment variable pointing at the Drive folder (`storage.drive_archive_dir`) | No | Local now, Drive after `migrate` | Yes (built, runs Mon-Fri 16:00) |
| Working data (watchlist, plans, orders, ledgers, tape) | `trader-in/` on local disk | No | Archived after the close (local now) | Yes |
| Notification channel | `config/settings.json` → `notifications` | No | No | Windows pop-up today |

Templates in the repo (safe to commit, no real values):

- [config/settings.example.json](../config/settings.example.json): broker,
  paper, storage and notification settings.
- [config/secrets.example.env](../config/secrets.example.env): the names of
  the optional secret variables, with instructions. Do not fill it in inside
  the repo.
- [india-budget/config.example.json](../india-budget/config.example.json):
  trading rules.

Git ignores `trader-in/`, `config/settings.json`, `secrets/` and every
`*.env` file except the template.

## 3. Setup, step by step

### 3.1 Trading rules (today)

```powershell
New-Item -ItemType Directory -Force trader-in | Out-Null
Copy-Item india-budget\config.example.json trader-in\config.json
```

Edit `trader-in/config.json`: budget, `max_loss_per_trade_inr`,
`max_daily_loss_inr`, `max_trades_per_day` (2 while learning), and keep
`"paper": true`.

### 3.2 Broker connection: Kite MCP (today)

1. Add the connector once:

   ```bash
   claude mcp add --transport http --scope user kite https://mcp.kite.trade/mcp
   ```

   (Claude Desktop: Settings, Connectors, Add custom connector, same URL.)
2. Set every Kite order tool (`place_order`, `modify_order`, `cancel_order`,
   `place_gtt_order`, ...) to **"Needs approval"**, never "Always allow".
3. Each trading day, before 09:00: say "login to kite" in Claude, open the
   link, and sign in on Zerodha's page. The session ends early the next
   morning.
4. Claude saves broker answers under `trader-in/broker/` and passes them to
   the tools with `--broker-bars`, `--broker-ltp`, `--broker-instrument`.

Nothing is stored in the repo or in any file you edit.

### 3.3 Broker connection: Kite Connect API (optional, later)

Only if the board approves the direct data API (REQ-PILOT-13) or the
streaming feed (REQ-FEEDS-04). It needs a Kite Connect subscription; check
current pricing and terms.

```powershell
# once, values from the Kite Connect developer console
[Environment]::SetEnvironmentVariable("KITE_API_KEY", "<your key>", "User")
[Environment]::SetEnvironmentVariable("KITE_API_SECRET", "<your secret>", "User")
```

Then set `broker.kite_connect.enabled` to `true` in `config/settings.json`.
Each morning you still log in on Zerodha's page; the tool stores that day's
access token in `%LOCALAPPDATA%\india-trader\kite_token.json` (outside the
repo). If you prefer a file to environment variables, put a filled copy of
`config/secrets.example.env` at `%USERPROFILE%\.india-trader\secrets.env`
and restrict it to your user:

```powershell
icacls "$env:USERPROFILE\.india-trader\secrets.env" /inheritance:r /grant:r "$($env:USERNAME):(R,W)"
```

### 3.4 Dummy (paper) trading connection

| Stage | What to set | Where |
| --- | --- | --- |
| Today | `"paper": true` | `trader-in/config.json`. `/india-broker` records simulated fills locally and never calls Kite. Pass `--fill-price` from a Kite `get_ltp` for a realistic price. |
| From W4-W6 (`/india-paper`) | `paper.enabled: true`, `paper.price_feed`: `kite-mcp` (feed A, recommended), `yahoo` (feed B, indicative), later `kite-ticker` (feed C); `poll_seconds`; `fill_model`; `record_tape: true` | `config/settings.json` |
| From W7-W8 (toggle) | Paper is always on; `mode.py arm shadow` / `arm live` adds the live lane without touching paper | `trader-in/mode.json` (written by `mode.py` only) |

Paper results and live results are kept apart: `trader-in/paper/` and
`trader-in/live/`.

Third-party practice portals (NSE Paathshala, Neostox) need no settings
here; they are used in a browser and do not feed the journal (roadmap 7.7).

### 3.5 Persisting the data: local archive now, Google Drive later

Google Drive for desktop is **not installed** on this machine yet
(checked 2026-12-04: no `G:` drive). Until it is, the data is persisted on
the local disk:

| Layer | Where | Written by |
| --- | --- | --- |
| Working data | `trader-in/` (repo folder, git-ignored) | The skills, all day |
| Daily archive | `C:\Users\<you>\india-trader\archive\<YYYY-MM-DD>\` with `trader-in.zip` and `manifest.json` (SHA-256 per file) | `india-dashboard/archive.py run`, scheduled task `\india-trader\archive-daily`, Mon-Fri 16:00 (first day archived 2026-12-04) |

Check it any time: `python india-dashboard\archive.py status` (or the
dashboard's Storage tab). Secrets, tokens and lock files are never archived.

**Moving to Google Drive** once it is installed:

1. Install **Google Drive for desktop**, sign in with your Google account.
2. In its Preferences, choose **Stream files** and the drive letter **G**
   (any letter works; use it consistently below).
3. Create the folders:

   ```powershell
   New-Item -ItemType Directory -Force "G:\My Drive\india-trader\archive", "G:\My Drive\india-trader\colab" | Out-Null
   ```

4. Copy the local archive to Drive (each day is verified after the copy;
   days already there are skipped):

   ```powershell
   python india-dashboard\archive.py migrate --to "G:/My Drive/india-trader/archive"
   ```

5. Point the daily archive at Drive (environment variable wins over
   `settings.json`), then check:

   ```powershell
   [Environment]::SetEnvironmentVariable("TRADER_ARCHIVE", "G:\My Drive\india-trader\archive", "User")
   python india-dashboard\archive.py status      # says "synced folder"
   ```

   Optionally free the local copies later with
   `archive.py migrate --to ... --remove-source`.

6. Leave `trader-in/` on the local disk. The tools refuse a working folder
   inside Drive, OneDrive or Dropbox (REQ-STORE-01), because sync can lag or
   create conflicted copies while risk limits are being read.

What goes to Drive after the close (REQ-STORE-02): the journal, paper and
live ledgers, daily and weekly reports, the zipped tape, board packs, with a
checksum manifest per day. What never goes to Drive: tokens, keys, account
numbers, `mode.json`, live risk state.

### 3.6 Check the setup

| Check | How | Expected |
| --- | --- | --- |
| Rules file | `python india-risk/check.py` with a plan present | Reads limits, `paper` is true |
| Broker | In Claude: "kite get_profile" after login | Your name, no password asked |
| Order tools | Claude's permissions list | Every order tool "Needs approval" |
| Archive | `python india-dashboard\archive.py status` | Last day verified; "local disk" until Drive, then "synced folder" |
| Secrets not in git | `git status` and `git check-ignore -v config/settings.json` | Ignored |
| Secrets not on Drive | Search the Drive folder for `KITE_`, `token` | Nothing found |

### 3.7 The UI (dashboard)

The dashboard is a local web page that **shows** everything above; it is
not where credentials go. Built 2026-12-04 (version U1, read-only); see
[india-dashboard/README.md](../india-dashboard/README.md).

**Start it:**

```powershell
python india-dashboard\serve.py --open   # http://127.0.0.1:8765
india-dashboard\start.cmd                # same, double-click
```

In VS Code: Command Palette, "Simple Browser: Show", same address, so it
sits next to Claude Code. Its own settings are in `config/settings.json` →
`dashboard` (host, port, refresh, controls, phone snapshot).

**Settings and connections page** (REQ-UI-11): one screen that answers "is
everything connected?" before the market opens.

| Panel | Shows | Source |
| --- | --- | --- |
| Mode | `PAPER` / `SHADOW` / `LIVE, REAL MONEY`, armed by, expires | `mode.json` (today: `paper` in `config.json`) |
| Broker | Kite MCP: logged in today or not, time of the last broker answer; Kite Connect: enabled, token present and expiry (never the token itself) | `trader-in/broker/`, token file metadata |
| Order tools | Reminder that every order tool must be "Needs approval", with the date it was last confirmed | Maintenance log (M3) |
| Paper trading | Engine status, price feed in use, last tick age, fill model version, ledger size today | `config/settings.json` → `paper`, paper ledger |
| Trading rules | Budget, max loss per trade and per day, trades per day, entry window, flat-by, live limits | `trader-in/config.json`, `mode.json` |
| Google Drive | `TRADER_ARCHIVE` path, reachable or not, last archive day and its manifest check, space used | Environment, archive manifest |
| Secrets | Which optional secrets are **set** (yes / no), never their values | Environment variable names only |
| Schedule | Scheduled tasks (Task Scheduler) and their next run, last heartbeat | Task list, autopilot heartbeat |
| Data health | Last quote age per feed, preflight result | Preflight log |

Every panel turns red with the reason when something is missing or stale,
for example "Kite not logged in today", "Drive not reachable", "fill model
older than 35 days".

**What the UI can change, and what it never can:**

| Version | Can change | Never |
| --- | --- | --- |
| U1 (W8-W9) | Nothing: view only | |
| U2 (W14) | Create the `STOP` kill switch, disarm live to paper, mark an alert as seen | |
| U3 (W24, optional) | Edit the trading rules and profile in a form; takes effect only after confirmation in Claude or the command line | |
| All versions | | Enter or show passwords, TOTP, API keys or tokens; log in to the broker; arm live; approve an order; raise a limit without confirmation |

Credentials stay where section 2 puts them. The UI only says whether they
are present.

## 4. Status of these settings in the code

As of 2026-12-04 the eleven skills read only `trader-in/config.json` and
their command-line flags. The dashboard and the archive
(`india-dashboard/`) already read `config/settings.json`, `TRADER_IN` and
`TRADER_ARCHIVE`. The rest is read once these requirements are built:

| Setting | Read by | Requirement |
| --- | --- | --- |
| `config/settings.json` loader, environment overrides | `india_core` | REQ-SET-01, REQ-CORE-03 |
| Secrets from environment or user-profile file, never logged | `india_core` | REQ-SET-02, REQ-SEC-01 |
| `paper` section | `/india-paper`, feeds | REQ-SET-03, REQ-PAPER-01, REQ-FEEDS-01 to 04 |
| `storage` section, `TRADER_ARCHIVE` | `india-dashboard/archive.py` (built) | REQ-SET-04, REQ-STORE-01, REQ-STORE-02 |
| `mode.json` | `mode.py`, risk, broker | REQ-TOG-02 |
| `dashboard` section, Settings and connections page | `india-dashboard/serve.py` (built) | REQ-UI-01, REQ-UI-11 |
