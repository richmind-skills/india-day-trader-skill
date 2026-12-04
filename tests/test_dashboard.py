"""The local dashboard (india-dashboard/serve.py) and the archive (india-dashboard/archive.py).

Every test works in temporary folders: the repo's own trader-in/ is never read or written here.
"""

import contextlib
import datetime
import hashlib
import http.client
import io
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import unittest
import zipfile

from _load import ROOT

sys.path.insert(0, os.path.join(ROOT, "india-dashboard"))
import dash_settings as ds  # noqa: E402
import archive as arch  # noqa: E402
import serve  # noqa: E402

UTC = datetime.timezone.utc
# Friday 2026-12-04 10:30 IST, market open, inside the entry window
OPEN = datetime.datetime(2026, 12, 4, 5, 0, tzinfo=UTC)


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        if isinstance(data, str):
            fh.write(data)
        else:
            json.dump(data, fh)


def tree_hash(folder):
    h = hashlib.sha256()
    for base, dirs, files in sorted(os.walk(folder)):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(base, f)
            h.update(os.path.relpath(p, folder).encode())
            with open(p, "rb") as fh:
                h.update(fh.read())
            h.update(str(os.path.getmtime(p)).encode())
    return h.hexdigest()


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="dash-")
        self.work = os.path.join(self.tmp, "work")
        self.arch = os.path.join(self.tmp, "archive")
        os.makedirs(self.work)
        self.env = {"TRADER_IN": self.work, "TRADER_ARCHIVE": self.arch, "USERPROFILE": self.tmp, "HOME": self.tmp}
        # no Task Scheduler query in tests
        serve._TASKS.update(at=time.time() + 3600, data={"available": False, "tasks": [], "note": "test"})

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def settings(self, extra_env=None):
        env = dict(self.env, **(extra_env or {}))
        return ds.load(root=ROOT, env=env, path=os.path.join(self.tmp, "no-settings.json")), env

    def collect(self, now=OPEN, extra_env=None):
        s, env = self.settings(extra_env)
        return serve.collect(s, now, env)


class Settings(Base):
    def test_defaults_keep_the_archive_on_the_local_disk(self):
        s = ds.load(root=ROOT, env={"USERPROFILE": self.tmp}, path=os.path.join(self.tmp, "none.json"))
        self.assertEqual(s["_paths"]["archive"], os.path.normpath(os.path.join(self.tmp, "india-trader", "archive")))
        self.assertFalse(ds.is_sync_folder(s["_paths"]["archive"]))
        self.assertTrue(ds.is_sync_folder(s["_paths"]["drive"]))
        self.assertEqual(s["_paths"]["working"], os.path.join(ROOT, "trader-in"))
        self.assertEqual(s["dashboard"]["host"], "127.0.0.1")

    def test_environment_wins_and_mode_file_follows_the_working_folder(self):
        s, _ = self.settings()
        self.assertEqual(s["_paths"]["working"], os.path.normpath(self.work))
        self.assertEqual(s["_paths"]["archive"], os.path.normpath(self.arch))
        self.assertEqual(s["_paths"]["mode_file"], os.path.join(os.path.normpath(self.work), "mode.json"))
        self.assertEqual(s["_archive_from"], "TRADER_ARCHIVE")

    def test_settings_file_merges_and_notes_are_ignored(self):
        p = os.path.join(self.tmp, "settings.json")
        write(p, {"_note": "x", "dashboard": {"port": 9999, "_note": "y"}, "storage": {"archive_dir": "D:/arc"}})
        s = ds.load(root=ROOT, env={}, path=p)
        self.assertEqual(s["dashboard"]["port"], 9999)
        self.assertEqual(s["dashboard"]["host"], "127.0.0.1")
        self.assertNotIn("_note", s["dashboard"])
        self.assertEqual(s["_paths"]["archive"], os.path.normpath("D:/arc"))

    def test_broken_settings_file_falls_back_to_safe_defaults(self):
        p = os.path.join(self.tmp, "settings.json")
        write(p, "{ not json")
        s = ds.load(root=ROOT, env={}, path=p)
        self.assertTrue(s["_problems"])
        self.assertTrue(s["paper"]["enabled"])

    def test_working_folder_in_a_synced_folder_is_flagged(self):
        s = ds.load(root=ROOT, env={"TRADER_IN": "G:/My Drive/trader-in"}, path=os.path.join(self.tmp, "x.json"))
        self.assertTrue(any("synced folder" in p for p in s["_problems"]))

    def test_mask_hides_secret_keys_and_values(self):
        env = {"KITE_API_KEY": "abcd1234zz", "TELEGRAM_BOT_TOKEN": "999:SECRETSECRET"}
        doc = {"api_key": "abcd1234zz", "access_token": "tok", "api_key_env": "KITE_API_KEY",
               "note": "key abcd1234zz in text", "nested": [{"password": "p"}], "token_count": 3}
        out = ds.mask(doc, ds.secret_values(env))
        text = json.dumps(out)
        self.assertNotIn("abcd1234zz", text)
        self.assertNotIn("\"tok\"", text)
        self.assertEqual(out["api_key_env"], "KITE_API_KEY")
        self.assertEqual(out["nested"][0]["password"], "***masked***")
        self.assertEqual(ds.secret_status(env)["KITE_API_KEY"], True)
        self.assertEqual(ds.secret_status(env)["KITE_API_SECRET"], False)

    def test_stale_flag(self):
        p = os.path.join(self.work, "a.json")
        write(p, {})
        old = time.time() - 3600
        os.utime(p, (old, old))
        self.assertTrue(ds.file_info(p, stale_minutes=15)["stale"])
        self.assertFalse(ds.file_info(p, stale_minutes=120)["stale"])
        self.assertFalse(ds.file_info(os.path.join(self.work, "none"))["exists"])


class Collect(Base):
    def test_empty_working_folder_still_renders(self):
        st = self.collect()
        self.assertEqual(st["mode"]["mode"], "paper")
        self.assertIsNone(st["watchlist"])
        self.assertEqual(st["entries"], [])
        self.assertEqual(st["meta"]["controls"], "read-only")
        names = [p["name"] for p in st["connections"]]
        for n in ("Mode", "Broker (Kite MCP)", "Order tools approval", "Paper trading", "Trading rules",
                  "Google Drive / archive", "Secrets (optional)", "Scheduled tasks", "Data health"):
            self.assertIn(n, names)
        json.dumps(st)

    def test_session_clock(self):
        self.assertEqual(serve.session(OPEN, {})["state"], "open (entry window)")
        pre = datetime.datetime(2026, 12, 4, 3, 35, tzinfo=UTC)          # 09:05 IST
        self.assertEqual(serve.session(pre, {})["state"], "pre-open")
        sat = datetime.datetime(2026, 12, 5, 5, 0, tzinfo=UTC)
        self.assertTrue(serve.session(sat, {})["state"].startswith("closed"))
        orf = datetime.datetime(2026, 12, 4, 3, 50, tzinfo=UTC)          # 09:20 IST
        self.assertEqual(serve.session(orf, {})["state"], "open (opening range forming)")

    def test_dashboard_views_use_lane_records_and_saved_observations(self):
        write(os.path.join(self.work, "config.json"), {"paper": True, "max_trades_per_day": 3,
              "max_weekly_loss_inr": 300, "max_monthly_loss_inr": 600, "max_open_risk_inr": 90})
        write(os.path.join(self.work, "STOP"), "test stop\n")
        write(os.path.join(self.work, "state", "risk.json"), {"date": "2026-12-04", "paper": True,
              "today": {"entries_placed": 2, "loss_at_risk": 50}, "results": [{"symbol": "ABC", "verdict": "BLOCK"}]})
        paper_trade = {"symbol": "CIPLA", "date": "2026-12-02", "setup": "ORB", "net_inr": 90, "r_multiple": 1.5,
                       "intent_id": "paired", "entry_price": 150, "exit_price": 165}
        paper_loss = {**paper_trade, "date": "2026-12-04", "net_inr": -30, "r_multiple": -0.5, "intent_id": "paper-only"}
        live_trade = {**paper_trade, "net_inr": 75, "entry_price": 153, "entry_slippage_ticks": 2}
        write(os.path.join(self.work, "paper", "portfolio.json"), {
            "positions": [{"symbol": "CIPLA", "qty": 3, "avg_entry": 150, "stop": 140},
                          {"symbol": "ABC", "qty": 1, "avg_entry": 10}],
            "closed_trades": [paper_loss, paper_trade],
        })
        write(os.path.join(self.work, "live", "portfolio.json"), {"closed_trades": [live_trade]})
        write(os.path.join(self.work, "profile.json"), {"capital_trading_inr": 25000, "target_return_pct": 2})
        write(os.path.join(self.work, "allocation.json"), {"allocations": [{"symbol": "CIPLA", "tier": "high", "qty": 3}]})
        write(os.path.join(self.work, "paper", "tier-stats.json"), {
            "as_of": "2026-12-04",
            "high": {"trades": 30, "avg_r": .5}, "medium": {"trades": 30, "avg_r": .2}, "low": {"trades": 30, "avg_r": -.1},
        })
        write(os.path.join(self.work, "state", "preflight.jsonl"),
              '{"symbol":"CIPLA","verdict":"BLOCK","reasons":["stale quote"]}\ncorrupt partial record\n')
        write(os.path.join(self.work, "swing", "portfolio.json"), {"positions": [{"symbol": "TCS", "gtt_status": "active"}]})
        write(os.path.join(self.work, "journal.csv"),
              "date,symbol,setup,taken,why\n2026-12-04,CIPLA,ORB,yes,Entry fired\n2026-12-04,TCS,ORB,,Pending review\n")

        state = self.collect()
        overview = state["risk_overview"]
        used = {limit["label"]: limit["used"] for limit in overview["limits"]}
        self.assertTrue(overview["stop_active"])
        self.assertEqual(overview["risk_positions_missing"], 1)
        self.assertEqual((used["Daily entries"], used["Weekly realized losses"], used["Open risk with known stops"]), (2, 30, 30))
        self.assertEqual(state["performance"]["paper"]["stats"]["max_drawdown_inr"], -30)
        self.assertEqual(state["performance"]["paper"]["monthly"], [{"month": "2026-12", "net_inr": 60}])
        self.assertEqual(state["performance"]["live"]["setups"][0]["count"], 1)
        self.assertEqual(state["monthly_target_inr"], 500)
        self.assertEqual(len(state["trade_comparison"]), 1)
        self.assertEqual(state["trade_comparison"][0]["net_difference"], -15)
        self.assertEqual(state["allocation"]["allocations"][0]["tier"], "high")
        self.assertEqual(state["tier_stats"]["as_of"], "2026-12-04")
        self.assertTrue(state["calibration_gate"]["active"])
        self.assertEqual([row["verdict"] for row in state["preflights"]], ["BLOCK"])
        self.assertEqual(state["swing"]["positions"][0]["gtt_status"], "active")
        self.assertEqual(state["journal"]["stats"]["unrecorded"], 1)
        self.assertTrue(any(row["seat"] == "QNT" for row in state["board"]["scores"]))
        self.assertTrue(any(row["id"] == "BR-2026-12-04-01" for row in state["board"]["actions"]))

    def test_autopilot_notifications_hide_live_approval_details(self):
        stamp = "2026-12-04T10:05:00+05:30"
        write(os.path.join(self.work, "autopilot", "state.json"), {
            "step": "POSITION_MONITOR", "pending_approvals": {"ticket": {"code": "test-only-code"}},
        })
        notices = [{"ts_ist": stamp, "kind": "late_trigger", "message": "[source_time=10:00] LATE TRIGGER - no chase: CIPLA"},
                   {"ts_ist": stamp, "kind": "live_approval_waiting", "message": "summary | code=test-only-code"}]
        write(os.path.join(self.work, "autopilot", "notifications.jsonl"), "\n".join(map(json.dumps, notices)) + "\ninvalid\n")

        autopilot = self.collect()["autopilot"]
        self.assertEqual(autopilot["step"], "POSITION_MONITOR")
        self.assertNotIn("test-only-code", json.dumps(autopilot))
        self.assertEqual(autopilot["notifications"][0]["message"], "Live ticket is waiting for approval.")
        self.assertEqual(autopilot["notifications"][1]["message"], notices[0]["message"])

    def test_session_reads_holiday_cache_from_working_folder(self):
        write(os.path.join(self.work, "holidays.json"), {"holidays": {"2026-12-04": "Fixture holiday"}})
        state = self.collect()
        self.assertEqual(state["session"]["state"], "closed: Fixture holiday")

    def test_values_only_open_holdings_and_matches_quote_exchange(self):
        write(os.path.join(self.work, "portfolio.json"), {"cash": 2000, "positions": [
            {"ticker": "CIPLA", "exchange": "NSE", "shares": 10, "lots": [
                {"shares": 4, "cost": 600}, {"shares": 6, "cost": 960}]},
            {"ticker": "CIPLA", "exchange": "BSE", "shares": 3, "avg_price": 150},
            {"ticker": "TCS", "shares": 2, "lots": [{"shares": 1, "cost": 400}]},
            {"ticker": "CLOSED", "shares": 0},
        ]})
        write(os.path.join(self.work, "paper", "portfolio.json"), {"positions": [
            {"symbol": "CIPLA", "exchange": "NSE", "qty": 4, "cost_basis": 600, "avg_entry": 150,
             "stop": 140, "target": 170, "flat_by": "15:00"},
            {"symbol": "TCS", "exchange": "NSE", "qty": 1, "avg_entry": 390, "stop": 390},
        ]})
        write(os.path.join(self.work, "prices.json"), {
            "currency": "INR", "as_of": "2026-12-04T05:00:00Z",
            "prices": {"CIPLA": 165, "TCS": 400, "CLOSED": 110, "SIGNALONLY": 300},
            "detail": {"CIPLA": {"exchange": "NSE", "source": "broker", "time": "2026-12-04T10:25:00+05:30"},
                       "TCS": {"exchange": "NSE", "source": "yahoo", "time": "2026-12-04T04:20:00Z"}},
        })
        write(os.path.join(self.work, "entry-SIGNALONLY.json"), {
            "symbol": "SIGNALONLY", "status": "triggered", "time": "10:25 AM",
            "checked_at": "2026-12-04T04:55:02Z",
        })
        state = self.collect()
        book = state["holdings"]["current"]
        cipla, bse, tcs = book["positions"]
        self.assertEqual((book["priced_count"], book["quoted_value_inr"]), (2, 2450))
        self.assertEqual((cipla["average_buy_price"], cipla["value_inr"], cipla["unrealized_inr"]), (156, 1650, 90))
        self.assertEqual(cipla["quote"]["as_of_ist"], "2026-12-04 10:25:00 IST")
        self.assertFalse(cipla["quote"]["stale"])
        self.assertIsNone(bse["value_inr"])
        self.assertIsNone(bse["quote"])
        self.assertTrue(tcs["quote"]["stale"])
        self.assertIsNone(tcs["unrealized_inr"])
        self.assertIsNone(cipla["unrealized_r"])
        paper_cipla, paper_tcs = state["holdings"]["paper"]["positions"]
        self.assertEqual((paper_cipla["cost_inr"], paper_cipla["value_inr"], paper_cipla["unrealized_inr"]),
                         (600, 660, 60))
        self.assertEqual((paper_cipla["stop"], paper_cipla["target"], paper_cipla["flat_by"], paper_cipla["unrealized_r"]),
                         (140, 170, "15:00", 1.5))
        self.assertEqual(paper_tcs["cost_inr"], 390)
        self.assertIsNone(paper_tcs["unrealized_r"])
        self.assertEqual(state["entries"][0]["checked_at_ist"], "2026-12-04 10:25:02 IST")

    def test_cache_timestamp_does_not_refresh_another_stocks_quote(self):
        quotes = serve.saved_quotes(
            {"prices": {"NSE:CIPLA": 165, "TCS": 400}, "as_of": "2026-12-04T05:00:00Z",
             "detail": {"CIPLA": {"fetched": "2026-12-04T05:00:00Z"}}}, OPEN, True)
        self.assertEqual(quotes[("NSE", "CIPLA")]["as_of_ist"], "2026-12-04 10:30:00 IST")
        self.assertIsNone(quotes[("NSE", "TCS")]["as_of_ist"])

    def test_mode_resolution(self):
        s, env = self.settings()
        self.assertEqual(serve.resolve_mode(s, {"paper": True}, None, OPEN)["mode"], "paper")
        self.assertEqual(serve.resolve_mode(s, {"paper": False}, None, OPEN)["mode"], "live")
        self.assertEqual(serve.resolve_mode(s, None, "unreadable: x", OPEN)["mode"], "paper")
        mf = s["_paths"]["mode_file"]
        write(mf, {"mode": "shadow", "expires": "2026-12-04T15:30:00+05:30"})
        self.assertEqual(serve.resolve_mode(s, {"paper": False}, None, OPEN)["mode"], "shadow")
        write(mf, {"mode": "live", "expires": "2026-12-03T15:30:00+05:30"})
        self.assertEqual(serve.resolve_mode(s, None, None, OPEN)["mode"], "paper")       # expired
        write(mf, "{broken")
        self.assertEqual(serve.resolve_mode(s, {"paper": False}, None, OPEN)["mode"], "paper")
        write(mf, {"mode": "yolo"})
        self.assertEqual(serve.resolve_mode(s, None, None, OPEN)["mode"], "paper")

    def test_reads_what_the_skills_write(self):
        write(os.path.join(self.work, "watchlist.json"), {"mode": "daily", "as_of": "2026-12-04",
              "hits": [{"symbol": "CIPLA", "setups": ["orb", "volume"], "price": 1500.5}]})
        write(os.path.join(self.work, "entry-CIPLA.json"), {"symbol": "CIPLA", "status": "WAITING", "date": "2026-12-04"})
        write(os.path.join(self.work, "plan-CIPLA.json"), {"symbol": "CIPLA", "entry": 1500, "stop": 1490, "target": 1520})
        write(os.path.join(self.work, "timemachine-CIPLA.json"), {
            "plan": {"symbol": "CIPLA", "entry": 1500, "stop": 1490, "target": 1520},
            "mc": {"p_target": .4, "p_stop": .35, "p_neither": .25, "avg_R": .1, "avg_R_net": .02,
                   "bands": [[1490, 1495, 1500, 1505, 1510]] * 200},
            "history": {"sessions": 60, "triggered": 25, "avg_R_net": .05}})
        write(os.path.join(self.work, "timemachine-TECHM.json"), {
            "plan": {"symbol": "TECHM"}, "mc": {"avg_R_net": -.2}, "history": {"triggered": 12}})
        write(os.path.join(self.work, "journal.csv"),
              "date,symbol,taken,net_inr,r_multiple\n2026-12-01,CIPLA,yes,200,1\n2026-12-02,TECHM,yes,-100,-0.5\n"
              "2026-12-03,KOTAKBANK,no,,\n")
        write(os.path.join(self.work, "logs", "watch-CIPLA-2026-12-04.log"), "line1\nline2\n")
        st = self.collect()
        self.assertEqual(st["watchlist"]["hit_count"], 1)
        self.assertEqual(st["watchlist"]["setup_counts"], {"orb": 1, "volume": 1})
        self.assertEqual(st["entries"][0]["symbol"], "CIPLA")
        self.assertEqual(st["plans"][0]["target"], 1520)
        tm = {t["symbol"]: t for t in st["timemachine"]}
        self.assertTrue(tm["CIPLA"]["gate"]["pass"])
        self.assertLessEqual(len(tm["CIPLA"]["bands"]), 100)
        self.assertFalse(tm["TECHM"]["gate"]["pass"])
        self.assertEqual(len(tm["TECHM"]["gate"]["reasons"]), 2)
        js = st["journal"]["stats"]
        self.assertEqual((js["triggers"], js["taken"], js["skipped"]), (3, 2, 1))
        self.assertEqual(js["net_inr"], 100.0)
        self.assertEqual(js["max_drawdown_inr"], -100.0)
        self.assertEqual([p["cum"] for p in st["journal"]["curve"]], [200.0, 100.0])
        self.assertEqual(st["logs"][0]["tail"], ["line1", "line2"])

    def test_secrets_never_reach_the_page(self):
        write(os.path.join(self.work, "config.json"), {"paper": True, "budget": 50000, "api_key": "zzSECRETzz"})
        write(os.path.join(self.work, "watchlist.json"), {"mode": "daily", "hits": [], "note": "kite key zzVALUEzz"})
        st = self.collect(extra_env={"KITE_API_KEY": "zzVALUEzz"})
        text = json.dumps(st)
        self.assertNotIn("zzSECRETzz", text)
        self.assertNotIn("zzVALUEzz", text)
        sec = [p for p in st["connections"] if p["name"] == "Secrets (optional)"][0]
        self.assertIn("KITE_API_KEY set", sec["summary"])

    def test_live_config_shows_a_red_mode_panel(self):
        write(os.path.join(self.work, "config.json"), {"paper": False})
        st = self.collect()
        self.assertEqual(st["mode"]["mode"], "live")
        self.assertEqual([p for p in st["connections"] if p["name"] == "Mode"][0]["status"], "bad")

    def test_stale_entry_is_reported_during_market_hours(self):
        p = os.path.join(self.work, "entry-CIPLA.json")
        write(p, {"symbol": "CIPLA", "status": "WAITING"})
        old = OPEN.timestamp() - 3600
        os.utime(p, (old, old))
        st = self.collect()
        f = [x for x in st["files"] if x["name"].endswith("entry-CIPLA.json")][0]
        self.assertTrue(f["stale"])
        self.assertEqual([p for p in st["connections"] if p["name"] == "Data health"][0]["status"], "warn")

    def test_archive_panel_says_local_until_drive_is_connected(self):
        write(os.path.join(self.work, "watchlist.json"), {"hits": []})
        arch.run(self.work, self.arch, "2026-12-04")
        st = self.collect()
        panel = [p for p in st["connections"] if p["name"] == "Google Drive / archive"][0]
        self.assertIn("local disk", panel["summary"])
        self.assertEqual(st["storage"]["days"], 1)
        self.assertTrue(st["storage"]["last_ok"])

    def panel(self, st, name):
        return [p for p in st["connections"] if p["name"] == name][0]

    def test_panels_turn_green_and_red(self):
        st = self.collect(now=datetime.datetime.now(UTC))
        self.assertEqual(self.panel(st, "Broker (Kite MCP)")["status"], "warn")       # no broker data
        self.assertEqual(self.panel(st, "Trading rules")["status"], "warn")           # example rules only
        self.assertEqual(self.panel(st, "Google Drive / archive")["status"], "warn")  # no archive yet
        write(os.path.join(self.work, "broker", "ltp.json"), {"NSE:CIPLA": 1500})
        write(os.path.join(self.work, "config.json"), {"paper": True, "budget": 50000})
        arch.run(self.work, self.arch, "2026-12-04")
        st = self.collect(now=datetime.datetime.now(UTC))
        self.assertEqual(self.panel(st, "Broker (Kite MCP)")["status"], "ok")
        self.assertEqual(self.panel(st, "Trading rules")["status"], "ok")
        with open(os.path.join(self.arch, "2026-12-04", "trader-in.zip"), "ab") as fh:
            fh.write(b"x")
        st = self.collect(now=datetime.datetime.now(UTC))
        self.assertEqual(self.panel(st, "Google Drive / archive")["status"], "bad")
        st = self.collect(extra_env={"TRADER_ARCHIVE": os.path.join(self.tmp, "Google Drive", "archive")})
        self.assertIn("Drive target", " ".join(self.panel(st, "Google Drive / archive")["details"]))
        s, env = self.settings()
        s["broker"]["kite_connect"]["enabled"] = True
        st = serve.collect(s, OPEN, env)
        self.assertEqual(self.panel(st, "Broker (Kite Connect API)")["status"], "bad")  # no key, no token

    def test_scheduled_task_list_parsing(self):
        text = ("\r\nHostName:      PC\r\nTaskName:      \\india-trader\\archive-daily\r\nNext Run Time: 07-12-2026 16:00:00\r\n"
                "Status:        Ready\r\nTask To Run:   cmd.exe /c \"x.cmd\" A\r\nLast Run Time: N/A\r\nLast Result:   0\r\n"
                "Repeat: Every: Disabled\r\n\r\nHostName:      PC\r\nTaskName:      \\Other\\thing\r\nStatus: Ready\r\n")
        tasks = serve.parse_task_list(text)
        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0]["name"], "\\india-trader\\archive-daily")
        self.assertEqual(tasks[0]["next_run"], "07-12-2026 16:00:00")
        self.assertEqual(tasks[0]["last_result"], "0")

    def test_requirements_progress_parses_the_checklist(self):
        p = serve.requirements_progress(ROOT)
        self.assertIsNotNone(p)
        self.assertGreater(p["total"], 100)
        self.assertEqual(sum(ph["total"] for ph in p["phases"]), p["total"])
        self.assertEqual(p["done"], len(p["done_items"]))
        self.assertEqual(p["partial"], len(p["partial_items"]))
        self.assertEqual(p["pending"], len(p["pending_items"]))
        self.assertEqual(p["done"] + p["partial"] + p["pending"], p["total"])
        self.assertEqual(len({row["id"] for row in p["items"]}), p["total"])
        for status, total in (("completed", p["done"]), ("in_progress", p["partial"]), ("pending", p["pending"])):
            self.assertEqual(sum(row["status"] == status for row in p["items"]), total)

    def test_requirements_progress_reads_partial_notes_and_completed_items(self):
        write(os.path.join(self.tmp, "docs", "requirements.md"), """#### REQ-CORE-01 Shared core
- **Status:** done. Calendar helpers are shared.

#### REQ-CORE-02 Rule versions
- **Status:** partial. The session versions are recorded.
  Charge versions remain open.

## 18. Master checklist

**Phase 1**
- [x] REQ-CORE-01 Shared core
- [ ] REQ-CORE-02 Rule versions
- [ ] REQ-DATA-01 Provenance

## 19. Schedule risks and assumptions
""")
        progress = serve.requirements_progress(self.tmp)
        self.assertEqual([item["status"] for item in progress["items"]], ["completed", "in_progress", "pending"])
        self.assertEqual(progress["items"][1]["detail"],
                         "partial. The session versions are recorded. Charge versions remain open.")


class Server(Base):
    def setUp(self):
        super().setUp()
        s, _ = self.settings()
        self.srv = serve.make_server("127.0.0.1", 0, s)
        self.port = self.srv.server_address[1]
        self.th = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.th.start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        super().tearDown()

    def req(self, method, path, host=None):
        c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=30)
        c.putrequest(method, path, skip_host=True)
        c.putheader("Host", host or "127.0.0.1:%d" % self.port)
        c.endheaders()
        r = c.getresponse()
        body = r.read()
        c.close()
        return r.status, body, r

    def test_pages_and_state(self):
        for path in ("/", "/app.js", "/style.css", "/api/health"):
            self.assertEqual(self.req("GET", path)[0], 200, path)
        code, body, r = self.req("GET", "/api/state")
        self.assertEqual(code, 200)
        self.assertEqual(json.loads(body)["meta"]["controls"], "read-only")
        self.assertIn("default-src 'self'", r.getheader("Content-Security-Policy"))
        self.assertEqual(r.getheader("Cache-Control"), "no-store")

    def test_only_get(self):
        for m in ("POST", "PUT", "DELETE", "PATCH"):
            self.assertEqual(self.req(m, "/api/state")[0], 405, m)

    def test_unknown_path_and_no_file_serving(self):
        for path in ("/nope", "/serve.py", "/../config/settings.json", "/dash_settings.py", "/archive.py"):
            self.assertEqual(self.req("GET", path)[0], 404, path)

    def test_foreign_host_header_refused(self):
        self.assertEqual(self.req("GET", "/api/state", host="evil.example:%d" % self.port)[0], 403)
        self.assertEqual(self.req("GET", "/", host="localhost:%d" % self.port)[0], 200)

    def test_requests_do_not_change_the_working_folder(self):
        write(os.path.join(self.work, "watchlist.json"), {"hits": [{"symbol": "X", "setups": []}]})
        write(os.path.join(self.work, "journal.csv"), "date,symbol,taken,net_inr\n2026-12-01,X,yes,5\n")
        before = tree_hash(self.work)
        for _ in range(3):
            self.req("GET", "/api/state")
        self.assertEqual(tree_hash(self.work), before)

    def test_refuses_a_non_loopback_address(self):
        s, _ = self.settings()
        with self.assertRaises(ValueError):
            serve.make_server("0.0.0.0", 0, s)


class Archive(Base):
    def fill(self):
        write(os.path.join(self.work, "watchlist.json"), {"hits": [1, 2]})
        write(os.path.join(self.work, "eval", "plan-X.json"), {"entry": 1})
        write(os.path.join(self.work, "journal.csv"), "a,b\n1,2\n")
        write(os.path.join(self.work, "secrets.env"), "KITE_API_KEY=x")
        write(os.path.join(self.work, "kite_token.json"), {"t": 1})
        write(os.path.join(self.work, "x.tmp"), "")

    def test_run_verify_and_secrets_skipped(self):
        self.fill()
        before = tree_hash(self.work)
        man = arch.run(self.work, self.arch, "2026-12-04", OPEN)
        self.assertEqual(man["file_count"], 3)
        self.assertEqual(tree_hash(self.work), before)                    # the working folder is only read
        day = os.path.join(self.arch, "2026-12-04")
        self.assertEqual(arch.verify_day(day), (True, []))
        with zipfile.ZipFile(os.path.join(day, "trader-in.zip")) as z:
            names = set(z.namelist())
        self.assertIn("eval/plan-X.json", names)
        for secret in ("secrets.env", "kite_token.json", "x.tmp"):
            self.assertNotIn(secret, names)
        st = arch.status(self.arch)
        self.assertEqual((st["days"], st["last"], st["last_ok"]), (1, "2026-12-04", True))

    def test_rerun_replaces_the_day(self):
        self.fill()
        arch.run(self.work, self.arch, "2026-12-04")
        write(os.path.join(self.work, "new.json"), {})
        man = arch.run(self.work, self.arch, "2026-12-04")
        self.assertEqual(man["file_count"], 4)
        self.assertEqual(arch.days(self.arch), ["2026-12-04"])
        self.assertEqual(os.listdir(self.arch), ["2026-12-04"])

    def test_tampering_is_detected(self):
        self.fill()
        arch.run(self.work, self.arch, "2026-12-04")
        z = os.path.join(self.arch, "2026-12-04", "trader-in.zip")
        with open(z, "ab") as fh:
            fh.write(b"x")
        ok, problems = arch.verify_day(os.path.join(self.arch, "2026-12-04"))
        self.assertFalse(ok)
        self.assertTrue(any("checksum" in p for p in problems))

    def test_interrupted_run_leaves_no_half_day(self):
        self.fill()
        with self.assertRaises(arch.ArchiveError):
            arch.run(self.work, self.arch, "2026-12-04", _fail_before_rename=True)
        self.assertEqual(arch.days(self.arch), [])
        self.assertEqual([n for n in os.listdir(self.arch) if not n.startswith(".")], [])
        self.assertEqual(os.listdir(self.arch), [])

    def test_interrupted_rerun_keeps_the_old_day(self):
        self.fill()
        arch.run(self.work, self.arch, "2026-12-04")
        with self.assertRaises(arch.ArchiveError):
            arch.run(self.work, self.arch, "2026-12-04", _fail_before_rename=True)
        self.assertEqual(arch.verify_day(os.path.join(self.arch, "2026-12-04")), (True, []))

    def test_refuses_bad_folders(self):
        self.fill()
        with self.assertRaises(arch.ArchiveError):
            arch.run(self.work, os.path.join(self.work, "archive"), "2026-12-04")
        with self.assertRaises(arch.ArchiveError):
            arch.check_paths(os.path.join(self.tmp, "My Drive", "trader-in"), self.arch)
        with self.assertRaises(arch.ArchiveError):
            arch.check_paths(os.path.join(self.tmp, "missing"), self.arch)

    def test_migrate_to_drive_copies_and_verifies(self):
        self.fill()
        arch.run(self.work, self.arch, "2026-12-03")
        arch.run(self.work, self.arch, "2026-12-04")
        drive = os.path.join(self.tmp, "drive", "india-trader", "archive")
        report = arch.migrate(self.arch, drive)
        self.assertEqual(arch.days(drive), ["2026-12-03", "2026-12-04"])
        for d in arch.days(drive):
            self.assertTrue(arch.verify_day(os.path.join(drive, d))[0])
        self.assertEqual(len(report), 2)
        again = arch.migrate(self.arch, drive, remove_source=True)
        self.assertTrue(all("already there" in r[1] for r in again))
        self.assertEqual(arch.days(self.arch), [])

    def test_cli_status_and_run(self):
        self.fill()
        with contextlib.redirect_stdout(io.StringIO()):
            self._cli()

    def test_archive_aborts_on_embedded_secret_or_unreadable_file(self):
        self.fill()
        # 1. Secret planted in an innocently named JSON file aborts without creating archive
        write(os.path.join(self.work, "notes.json"), {"note": "account_number=ACC99887766", "k": "ghp_1234567890abcdefghij123456"})
        with self.assertRaisesRegex(arch.ArchiveError, "secret or account pattern"):
            arch.run(self.work, self.arch, "2026-12-04")
        self.assertEqual(arch.days(self.arch), [])
        self.assertEqual(os.listdir(self.arch), [])
        os.unlink(os.path.join(self.work, "notes.json"))

        # 2. Unreadable source file aborts instead of marking archive complete
        from unittest import mock
        real_open = open

        def failing_open(path, mode="r", *args, **kwargs):
            if str(path).endswith("watchlist.json") and "b" in mode:
                raise OSError("locked by another process")
            return real_open(path, mode, *args, **kwargs)

        with mock.patch("builtins.open", side_effect=failing_open):
            with self.assertRaisesRegex(arch.ArchiveError, "cannot read watchlist.json"):
                arch.run(self.work, self.arch, "2026-12-04")
        self.assertEqual(arch.days(self.arch), [])

    def _cli(self):
        self.assertEqual(arch.main(["run", "--day", "2026-12-04", "--working", self.work, "--archive", self.arch]), 0)
        self.assertEqual(arch.main(["verify", "--working", self.work, "--archive", self.arch]), 0)
        self.assertEqual(arch.main(["status", "--working", self.work, "--archive", self.arch]), 0)


class Repo(unittest.TestCase):
    def test_dashboard_is_not_a_skill_and_needs_no_third_party_packages(self):
        folder = os.path.join(ROOT, "india-dashboard")
        self.assertFalse(os.path.exists(os.path.join(folder, "SKILL.md")))
        allowed = {"argparse", "csv", "datetime", "glob", "importlib", "json", "math", "os", "re", "subprocess", "sys",
                   "threading", "time", "http", "copy", "fnmatch", "hashlib", "shutil", "zipfile", "webbrowser",
                   "dash_settings", "archive", "india_core"}
        import re
        for f in os.listdir(folder):
            if f.endswith(".py"):
                with open(os.path.join(folder, f), encoding="utf-8") as fh:
                    src = fh.read()
                for m in re.findall(r"(?m)^\s*(?:import|from) ([\w.]+)", src):
                    self.assertIn(m.split(".")[0], allowed, "%s imports %s" % (f, m))
                for bad in ("import zoneinfo", ".removeprefix(", "list[", "dict["):
                    self.assertNotIn(bad, src, f)

    def test_front_end_never_uses_inner_html_or_posts(self):
        with open(os.path.join(ROOT, "india-dashboard", "app.js"), encoding="utf-8") as fh:
            js = fh.read()
        self.assertNotIn("innerHTML", js)
        self.assertNotIn("POST", js)
        self.assertNotIn("eval(", js)


class Phase4ControlsAndSnapshots(Base):
    def test_snapshot_rejects_planted_secret_or_account_and_allows_clean_report(self):
        out = os.path.join(self.tmp, "snap.json")
        with self.assertRaises(ValueError):
            serve.publish_snapshot({"note": "account: ABCD123456"}, out, env=self.env)
        write(os.path.join(self.work, "paper", "reports", "2026-10-19.md"), "# Paper Report\nNet Rs 100\n")
        s, env = self.settings()
        snap_path = os.path.join(self.tmp, "private-report.json")
        serve.build_private_report_snapshot(self.work, snap_path, settings=s, env=env)
        with open(snap_path, encoding="utf-8") as fh:
            doc = json.load(fh)
        self.assertIn("2026-10-19.md", doc["reports"])

    def test_reduce_only_controls_create_stop_disarm_and_refuse_arm(self):
        s, _ = self.settings()
        s["dashboard"]["controls"] = "reduce-only"
        srv = serve.make_server("127.0.0.1", 0, s)
        port = srv.server_address[1]
        th = threading.Thread(target=srv.serve_forever, daemon=True)
        th.start()
        try:
            def post(path, payload):
                c = http.client.HTTPConnection("127.0.0.1", port, timeout=10)
                body = json.dumps(payload).encode("utf-8")
                c.request("POST", path, body=body, headers={"Host": "127.0.0.1:%d" % port, "Content-Type": "application/json"})
                r = c.getresponse()
                data = r.read()
                c.close()
                return r.status, data

            self.assertEqual(post("/api/controls/arm-live", {})[0], 405)
            self.assertEqual(post("/api/state", {})[0], 405)
            write(os.path.join(self.work, "mode.json"), {"mode": "live"})
            self.assertEqual(post("/api/controls/disarm", {"reason": "test disarm"})[0], 200)
            with open(os.path.join(self.work, "mode.json"), encoding="utf-8") as fh:
                self.assertEqual(json.load(fh)["mode"], "paper")
            self.assertEqual(post("/api/controls/stop", {"reason": "panel stop"})[0], 200)
            self.assertTrue(os.path.exists(os.path.join(self.work, "STOP")))
            self.assertEqual(post("/api/controls/alert-seen", {"id": "reliance-stop"})[0], 200)
            with open(os.path.join(self.work, "state", "alerts.json"), encoding="utf-8") as fh:
                self.assertIn("reliance-stop", json.load(fh)["seen"])
        finally:
            srv.shutdown()
            srv.server_close()

    def test_sheets_export_and_archive_quota_warning(self):
        write(os.path.join(self.work, "journal.csv"), "date,symbol,signal_time,exit_time\n2026-10-19,RELIANCE,2026-10-19T09:50:00+05:30,2026-10-19T10:10:00+05:30\n")
        out_csv = os.path.join(self.tmp, "sheets.csv")
        res = arch.export_sheets_csv(self.work, out_csv)
        self.assertEqual(res["rows"], 1)
        with open(out_csv, encoding="utf-8-sig") as fh:
            self.assertIn("09:50:00 IST", fh.read())
        write(os.path.join(self.work, "watchlist.json"), {"hits": [1]})
        arch.run(self.work, self.arch, "2026-12-04")
        st = arch.status(self.arch, verify_last=True, quota_bytes=10)
        self.assertTrue(st["quota_warning"])


if __name__ == "__main__":
    unittest.main()
