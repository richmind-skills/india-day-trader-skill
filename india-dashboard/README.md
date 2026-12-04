# india-dashboard: local dashboard and daily archive

A read-only web page over what the eleven skills write to `trader-in/`, plus
the after-close archive. Not a skill (no `SKILL.md`): it never trades, it
only shows and keeps. Standard library only, Python 3.8+.

## Start the dashboard

```powershell
python india-dashboard\serve.py --open      # http://127.0.0.1:8765
india-dashboard\start.cmd                   # same, double-click
python india-dashboard\serve.py --once      # the data as JSON, for a check
```

In VS Code: Command Palette, "Simple Browser: Show", `http://127.0.0.1:8765`.

| Tab | Shows | Read from |
| --- | --- | --- |
| Today | Session, watchlist, entry signals, open holdings and their latest saved values | `watchlist.json`, `entry*.json`, `eval/entry-*.json`, `portfolio.json`, `prices.json`, `logs/*.log` |
| Candidates | Time Machine gate per stock (pass/fail with reasons), outcome split, replay fan chart, plans, watchlist | `timemachine*.json`, `eval/tm-*.json`, `plan*.json` |
| Orders and risk | Open holdings, order tickets, fills, risk verdicts, alert rules | `portfolio.json`, `prices.json`, `orders.json`, `state/broker.json`, `state/risk.json`, `alerts.json` |
| Performance | Net after charges, win rate, average R, profit factor, drawdown, equity curve | `journal.csv` |
| Journal | Last 200 journal rows | `journal.csv` |
| Data health | Every data file: present, fresh or stale (tighter limits while the market is open) | file times |
| Settings and connections | Mode, Kite MCP, Kite Connect, order-tool approval, paper, rules, Drive/archive, secrets set or not, scheduled tasks, data health | see `docs/configuration.md` 3.7 |
| Storage | Working folder, local archive, Drive target, archive days and checks, the migrate command | archive manifests |
| Roadmap | Counts by phase and a filterable list of individual requirements with status and notes, plus board reviews | `docs/requirements.md` checklist and requirement status notes |

Charts have hover tooltips and a table view; dark mode follows the system.

Entry checks record whether the entry rule matched. A buy fill belongs in
the broker log or simulated trade log. Open holdings shows the shares still
held, the cost of those shares, and their value at the most recent quote
saved for the same exchange and symbol. The value and unrealized gain or
loss are blank when the required quote or cost is unavailable. Each quote
shows its time, source, and stale status. With recorded holdings, run
`python india-alerts/alerts.py quote --holdings --write` to update the local
quote cache. The dashboard reads the cache on its next refresh.

### Safety

- Listens on `127.0.0.1` only; another address needs `--allow-remote`.
- Answers `GET` only (others get 405); a request whose `Host` is not
  loopback gets 403 (blocks DNS-rebinding pages).
- Serves only `index.html`, `app.js`, `style.css` and `/api/state`; never a
  file by path.
- Never writes a file, never calls the broker, never arms live, never shows
  a secret: keys that look like secrets and the values of `KITE_API_KEY`,
  `KITE_API_SECRET`, `TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID` are masked.
- Strict Content-Security-Policy; the page builds text with `textContent`.

## Where the data is kept

| Layer | Where | When |
| --- | --- | --- |
| Working data | `trader-in/` on the local disk (never in a synced folder) | All day, written by the skills |
| Daily archive | `~/india-trader/archive/<YYYY-MM-DD>/` (local disk) with `trader-in.zip` and `manifest.json` (SHA-256 of every file) | Mon-Fri 16:00, task `\india-trader\archive-daily` |
| Google Drive | `G:/My Drive/india-trader/archive` (target, not connected yet) | After `migrate` |

Secrets (`*.env`, `*token*`, `secrets*`) and temp/lock files are never
archived. A day is built under a temporary name and renamed only when
complete, so an interrupted run never leaves half a day.

```powershell
python india-dashboard\archive.py run           # archive today now
python india-dashboard\archive.py status        # days, size, last check
python india-dashboard\archive.py verify        # re-check every checksum
```

### Moving the archive to Google Drive (once Drive is installed)

```powershell
python india-dashboard\archive.py migrate --to "G:/My Drive/india-trader/archive"
[Environment]::SetEnvironmentVariable("TRADER_ARCHIVE", "G:\My Drive\india-trader\archive", "User")
```

`migrate` copies each verified day, verifies the copy, and skips days that
are already there. Add `--remove-source` to delete each local day once its
copy verifies. From then on the daily task writes straight to Drive.

## Settings

`config/settings.json` (copy of `config/settings.example.json`):
`dashboard` (host, port, refresh) and `storage` (working_dir, archive_dir,
drive_archive_dir). `TRADER_IN` and `TRADER_ARCHIVE` environment variables
win over the file.

## Tests

`cd tests; python -m unittest test_dashboard`. They use temporary folders
only, never the repo's `trader-in/`.
