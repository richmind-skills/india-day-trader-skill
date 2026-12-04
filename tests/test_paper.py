"""Phase 2 tests for india-paper, feeds, tape recording, golden days, and end-to-end chain."""

import csv
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from _load import FIX, ROOT, load

paper = load("india-paper", "paper")
market = __import__("india_core.market", fromlist=["charges", "check_rule_freshness"])


class PaperFillModelAndLedgerTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="paper-test-")
        self.work = os.path.join(self.tmp, "work")
        self.arc = os.path.join(self.tmp, "archive")
        os.makedirs(self.work)
        shutil.copyfile(os.path.join(ROOT, "india-budget", "config.example.json"), os.path.join(self.work, "config.json"))
        self.orig_env = {k: os.environ.get(k) for k in ("TRADER_IN", "TRADER_ARCHIVE")}
        os.environ["TRADER_IN"] = self.work
        os.environ["TRADER_ARCHIVE"] = self.arc

    def tearDown(self):
        for k, v in self.orig_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _write_orders(self, order, fname="orders.json", risk_verdict="PASS"):
        path = os.path.join(self.work, fname)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"created_at": order.get("decision_time", "2026-10-19T09:50:00+05:30"), "orders": [order]}, fh)
        os.makedirs(os.path.join(self.work, "state"), exist_ok=True)
        fp = paper.order_fingerprint(order)
        with open(os.path.join(self.work, "state", "risk.json"), "w", encoding="utf-8") as fh:
            json.dump({"results": [{"fingerprint": fp, "verdict": risk_verdict, "reasons": [] if risk_verdict == "PASS" else ["blocked by rule"]}]}, fh)
        return path

    def test_all_six_golden_day_fixtures(self):
        golden_dir = os.path.join(FIX, "golden")
        names = sorted(f for f in os.listdir(golden_dir) if f.endswith(".json"))
        self.assertEqual(len(names), 6)
        for name in names:
            with self.subTest(golden=name):
                w = os.path.join(self.tmp, "g-" + name)
                os.makedirs(w)
                shutil.copyfile(os.path.join(self.work, "config.json"), os.path.join(w, "config.json"))
                with open(os.path.join(golden_dir, name), encoding="utf-8") as fh:
                    spec = json.load(fh)
                op = os.path.join(w, "orders.json")
                with open(op, "w", encoding="utf-8") as fh:
                    json.dump({"created_at": spec["order"]["decision_time"], "orders": [spec["order"]]}, fh)
                res = paper.submit_orders(op, working_dir=w, now_utc=paper.parse_now(spec["now"]), source="kite-mcp")
                self.assertFalse(res["executable"])
                if "bars" in spec:
                    bp = os.path.join(w, "bars.json")
                    with open(bp, "w", encoding="utf-8") as fh:
                        json.dump({"symbol": "RELIANCE", "exchange": "NSE", "bars": spec["bars"]}, fh)
                    tick = paper.tick_market(working_dir=w, bars_path=bp, source="offline")
                else:
                    sp = os.path.join(w, "snaps.json")
                    with open(sp, "w", encoding="utf-8") as fh:
                        json.dump({"snapshots": spec["snapshots"]}, fh)
                    tick = paper.tick_market(working_dir=w, ltp_path=sp, source="kite-mcp")
                p = tick["portfolio"]
                exp = spec["expected"]
                self.assertEqual(len(p["positions"]), exp["open_positions"], name)
                self.assertEqual(len(p["closed_trades"]), exp["closed_count"], name)
                if exp.get("stuck"):
                    self.assertTrue(p["positions"][0]["stuck"], name)
                    self.assertEqual(p["positions"][0]["status"], "stuck", name)
                    self.assertEqual(p["positions"][0]["avg_entry"], exp["entry_price"], name)
                else:
                    tr = p["closed_trades"][0]
                    self.assertEqual(tr["entry_price"], exp["entry_price"], name)
                    self.assertEqual(tr["exit_price"], exp["exit_price"], name)
                    self.assertEqual(tr["exit_reason"], exp["exit_reason"], name)
                    self.assertEqual(tr["gross_inr"], exp["gross_inr"], name)

    def test_limit_order_partial_fill_cancel_and_ambiguous_bar_stop_first(self):
        order = {
            "tradingsymbol": "RELIANCE", "exchange": "NSE", "transaction_type": "BUY",
            "quantity": 30, "product": "MIS", "order_type": "LIMIT", "price": 1225.0,
            "decision_time": "2026-10-19T09:50:00+05:30",
            "cancel_at": "2026-10-19T10:15:00+05:30",
            "plan": {"symbol": "RELIANCE", "exchange": "NSE", "entry": 1225.0, "stop": 1215.3, "target": 1240.3, "setup": "orb", "cas": True, "flat_by": "auto"},
        }
        op = self._write_orders(order)
        paper.submit_orders(op, working_dir=self.work, now_utc=paper.parse_now("2026-10-19 09:50"))

        # Touching exact limit without trading through should NOT fill
        bp1 = os.path.join(self.work, "b1.json")
        with open(bp1, "w", encoding="utf-8") as fh:
            json.dump({"symbol": "RELIANCE", "bars": [
                {"time": "2026-10-19T09:45:00+05:30", "o": 1220.0, "h": 1225.0, "l": 1210.0, "c": 1225.0, "v": 1000},
                {"time": "2026-10-19T09:50:00+05:30", "o": 1226.0, "h": 1227.0, "l": 1225.0, "c": 1226.0, "v": 1000},
            ]}, fh)
        t1 = paper.tick_market(working_dir=self.work, bars_path=bp1)
        self.assertEqual(len(t1["portfolio"]["positions"]), 0)

        # Partial fill of 10 shares when trading strictly below limit, followed by cancel of remaining 20 at 10:15,
        # then ambiguous bar touching BOTH stop and target closes via STOP first!
        bp2 = os.path.join(self.work, "b2.json")
        with open(bp2, "w", encoding="utf-8") as fh:
            json.dump({"symbol": "RELIANCE", "bars": [
                {"time": "2026-10-19T09:55:00+05:30", "o": 1225.5, "h": 1226.0, "l": 1224.0, "c": 1225.0, "v": 100, "available_qty": 10},
                {"time": "2026-10-19T10:15:00+05:30", "o": 1225.0, "h": 1228.0, "l": 1224.5, "c": 1226.0, "v": 500},
                {"time": "2026-10-19T10:20:00+05:30", "o": 1224.0, "h": 1245.0, "l": 1214.0, "c": 1235.0, "v": 500},
            ]}, fh)
        t2 = paper.tick_market(working_dir=self.work, bars_path=bp2)
        p = t2["portfolio"]
        self.assertEqual(p["pending_orders"], [])
        self.assertEqual(p["positions"], [])
        self.assertEqual(len(p["closed_trades"]), 1)
        self.assertEqual(p["closed_trades"][0]["qty"], 10)
        self.assertEqual(p["closed_trades"][0]["exit_reason"], "stop")
        self.assertEqual(p["closed_trades"][0]["exit_price"], 1215.2)

    def test_charges_match_shared_table_idempotency_and_corrupted_portfolio_rebuild(self):
        order = {
            "tradingsymbol": "RELIANCE", "exchange": "NSE", "transaction_type": "BUY",
            "quantity": 30, "product": "MIS", "order_type": "MARKET",
            "decision_time": "2026-10-19T09:50:00+05:30",
            "plan": {"symbol": "RELIANCE", "exchange": "NSE", "entry": 1227.8, "stop": 1215.3, "target": 1240.3, "setup": "orb", "cas": True, "flat_by": "auto"},
        }
        op = self._write_orders(order)
        paper.submit_orders(op, working_dir=self.work, now_utc=paper.parse_now("2026-10-19 09:50"))
        # Duplicate submit must be idempotent
        dup = paper.submit_orders(op, working_dir=self.work, now_utc=paper.parse_now("2026-10-19 09:50"))
        self.assertEqual(dup["submitted"][0]["status"], "duplicate_ignored")

        bp = os.path.join(self.work, "bars.json")
        with open(bp, "w", encoding="utf-8") as fh:
            json.dump({"symbol": "RELIANCE", "bars": [
                {"time": "2026-10-19T09:50:00+05:30", "o": 1228.0, "h": 1231.0, "l": 1227.0, "c": 1230.0, "v": 50000},
                {"time": "2026-10-19T09:55:00+05:30", "o": 1230.5, "h": 1241.0, "l": 1230.0, "c": 1239.0, "v": 50000},
            ]}, fh)
        first = paper.tick_market(working_dir=self.work, bars_path=bp)
        # Replaying same bars twice yields identical cash and closed trades
        second = paper.tick_market(working_dir=self.work, bars_path=bp)
        self.assertEqual(first["portfolio"]["cash"], second["portfolio"]["cash"])
        self.assertEqual(len(second["portfolio"]["closed_trades"]), 1)

        tr = second["portfolio"]["closed_trades"][0]
        expected_ch = market.charges(30 * tr["entry_price"], 30 * tr["exit_price"], product="MIS", exchange="NSE", day=datetime.date(2026, 10, 19))
        self.assertEqual(tr["charges_inr"], expected_ch["total"])

        # Corrupt portfolio.json and verify reconciliation detects & rebuilds it
        port_path = os.path.join(self.work, "paper", "portfolio.json")
        with open(port_path, "w", encoding="utf-8") as fh:
            fh.write("{corrupt-json!!")
        rebuilt, disc = paper.reconcile_portfolio(os.path.join(self.work, "paper", "ledger.jsonl"), port_path, starting_cash=50000.0)
        self.assertIsNotNone(disc)
        self.assertEqual(rebuilt["cash"], first["portfolio"]["cash"])

    def test_replay_tape_commits_partial_fills_with_its_checkpoint(self):
        order = {"tradingsymbol": "RELIANCE", "exchange": "NSE", "transaction_type": "BUY", "quantity": 5,
                 "product": "MIS", "order_type": "MARKET", "decision_time": "2026-10-19T09:50:00+05:30",
                 "plan": {"symbol": "RELIANCE", "entry": 1227.8, "stop": 1215.3, "target": 1240.3}}
        paper.submit_orders(self._write_orders(order), working_dir=self.work, now_utc=paper.parse_now("2026-10-19 09:50"))
        quote = {"symbol": "RELIANCE", "exchange": "NSE", "price": 1228.0, "available_qty": 4,
                 "time": paper.parse_dt_ist("2026-10-19 09:51"), "source": "kite-mcp"}
        options = {"working_dir": self.work, "snapshots": [quote], "now_utc": paper.parse_now("2026-10-19 09:55"),
                   "replay_batch": "2026-10-19:09:55"}
        ledger = paper.resolve_paper_paths(self.work)["ledger"]
        original = paper.read_ledger(ledger)
        with patch.object(paper, "atomic_write_text", side_effect=RuntimeError("interrupted before ledger commit")):
            with self.assertRaisesRegex(RuntimeError, "interrupted"):
                paper.tick_market(**options)
        self.assertEqual(paper.read_ledger(ledger), original)
        first = paper.tick_market(**options)
        second = paper.tick_market(**options)
        self.assertEqual(first["portfolio"]["positions"][0]["qty"], 4)
        self.assertEqual(second["portfolio"]["pending_orders"][0]["remaining_qty"], 1)
        self.assertEqual(second["events_added"], [])
        self.assertEqual([row["event_type"] for row in paper.read_ledger(ledger)[len(original):]], ["fill", "replay_checkpoint"])

    def test_reports_manual_journal_preservation_feeds_and_kill_switch(self):
        order = {
            "tradingsymbol": "RELIANCE", "exchange": "NSE", "transaction_type": "BUY",
            "quantity": 30, "product": "MIS", "order_type": "MARKET",
            "decision_time": "2026-10-19T09:50:00+05:30",
            "why": "ORB above 1223.40",
            "confidence": {"tier": "medium", "expected_net_r": 0.6},
            "plan": {"symbol": "RELIANCE", "exchange": "NSE", "entry": 1227.8, "stop": 1215.3, "target": 1240.3, "setup": "orb", "cas": True, "flat_by": "auto"},
        }
        op = self._write_orders(order)
        paper.submit_orders(op, working_dir=self.work, now_utc=paper.parse_now("2026-10-19 09:50"), source="yahoo")
        sp = os.path.join(self.work, "snaps.json")
        with open(sp, "w", encoding="utf-8") as fh:
            json.dump({"snapshots": [
                {"symbol": "RELIANCE", "price": 1228.0, "time": "2026-10-19T09:51:00+05:30", "source": "yahoo"},
                {"symbol": "RELIANCE", "price": 1241.0, "time": "2026-10-19T10:05:00+05:30", "source": "yahoo"},
            ]}, fh)
        # Yahoo feed rate-limit enforcement & scheduled gate
        with self.assertRaises(paper.PaperError):
            paper.run_feed_loop(working_dir=self.work, source="yahoo", every_s=5, offline_path=sp)
        with self.assertRaises(paper.PaperError):
            paper.run_feed_loop(working_dir=self.work, source="yahoo", every_s=30, symbols=["RELIANCE"], scheduled=True)
        outs = paper.run_feed_loop(working_dir=self.work, source="yahoo", every_s=60, offline_path=sp, scheduled=True)
        self.assertTrue(outs[0]["indicative"])

        day_md = paper.generate_day_report("2026-10-19", working_dir=self.work, write=True)
        self.assertIn("indicative", day_md.lower())
        self.assertIn("## Incidents", day_md)
        week_md = paper.generate_week_report("2026-10-23", working_dir=self.work, write=True)
        self.assertIn("## Equity curve", week_md)
        self.assertIn("| Medium | 1 | 0.600 |", week_md)
        paper_dir = paper.resolve_paper_paths(self.work)["paper_dir"]
        earlier = paper.generate_week_report("2026-10-16", working_dir=self.work, write=True)
        self.assertIn("| Medium | 0 |", earlier)
        with open(os.path.join(paper_dir, "tier-stats.json"), encoding="utf-8") as fh:
            stats = json.load(fh)
        self.assertEqual(stats["as_of"], "2026-10-23")
        self.assertEqual(stats["medium"]["trades"], 1)
        self.assertAlmostEqual(stats["medium"]["avg_r"], outs[0]["portfolio"]["closed_trades"][0]["r_multiple"], places=3)

        # Manual annotation in journal.csv must survive report regeneration
        jpath = os.path.join(self.work, "journal.csv")
        with open(jpath, encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.DictReader(fh))
        rows[0]["lesson"] = "Wait for 5m close"
        with open(jpath, "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=paper.JOURNAL_COLUMNS)
            w.writeheader()
            w.writerows(rows)
        paper.generate_day_report("2026-10-19", working_dir=self.work, write=True)
        with open(jpath, encoding="utf-8-sig", newline="") as fh:
            rows2 = list(csv.DictReader(fh))
        self.assertEqual(rows2[0]["lesson"], "Wait for 5m close")

        # Tape replay & compression
        arc = paper.archive_day("2026-10-19", working_dir=self.work, archive_dir=self.arc)
        self.assertTrue(any(p.endswith(".jsonl.gz") for p in arc["compressed_tape"]))

        # Kill switch blocks new paper entries
        with open(os.path.join(self.work, "STOP"), "w", encoding="utf-8") as fh:
            fh.write("stop\n")
        with self.assertRaisesRegex(paper.PaperError, "kill switch"):
            paper.submit_orders(op, working_dir=self.work, now_utc=paper.parse_now("2026-10-19 09:55"))

    def test_end_to_end_chain_offline_under_a_minute(self):
        bars = os.path.join(FIX, "shared", "RELIANCE-60d5m.json.gz")
        wall = os.path.join(FIX, "india-scanner", "nifty50-5m-2026-10-19.json.gz")
        shutil.copyfile(os.path.join(FIX, "india-exit", "sec_list-2026-10-23.csv"), os.path.join(self.work, "sec_list.csv"))
        shutil.copyfile(os.path.join(FIX, "shared", "fo_mktlots-2026-10-23.csv"), os.path.join(self.work, "fo_list.txt"))
        env = dict(os.environ, TRADER_IN=self.work, TRADER_ARCHIVE=self.arc)

        chain = [
            ("india-scanner/scan.py", ["orb", "--offline", wall, "--now", "2026-10-19 10:15", "--out", os.path.join(self.work, "watchlist.json")]),
            ("india-entry/entry.py", ["check", "RELIANCE", "--offline", bars, "--write", "--now", "2026-10-19 09:50"]),
            ("india-exit/exit.py", ["plan", "--no-fetch", "--target", "1R", "--write", "--now", "2026-10-19 09:50"]),
            ("india-budget/size.py", ["--write", "--now", "2026-10-19 09:50"]),
            ("india-risk/check.py", ["--now", "2026-10-19 09:50"]),
            ("india-paper/paper.py", ["submit", "--from-orders", os.path.join(self.work, "orders.json"), "--from-risk", os.path.join(self.work, "state", "risk.json"), "--now", "2026-10-19 09:50", "--source", "kite-mcp"]),
            ("india-paper/paper.py", ["tick", "--bars", bars, "--symbol", "RELIANCE", "--source", "kite-mcp", "--now", "2026-10-19 15:10"]),
            ("india-alerts/alerts.py", ["add", "--from-plan"]),
            ("india-broker/ticket.py", ["flatten", "--symbol", "RELIANCE", "--qty", "30", "--now", "2026-10-19 15:00"]),
            ("india-paper/paper.py", ["report", "--day", "2026-10-19", "--write"]),
        ]
        for script, argv in chain:
            p = subprocess.run([sys.executable, os.path.join(ROOT, script)] + argv, cwd=self.work, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE, encoding="utf-8")
            self.assertEqual(p.returncode, 0, "%s failed: %s\n%s" % (script, p.stderr, p.stdout))

        with open(os.path.join(self.work, "paper", "portfolio.json"), encoding="utf-8") as fh:
            port = json.load(fh)
        self.assertFalse(port["executable"])
        self.assertEqual(len(port["closed_trades"]), 1)
        self.assertTrue(os.path.exists(os.path.join(self.work, "paper", "ledger.jsonl")))
        self.assertTrue(os.path.exists(os.path.join(self.work, "paper", "reports", "2026-10-19.md")))
        self.assertTrue(os.path.exists(os.path.join(self.work, "journal.csv")))

    def test_dated_rules_freshness_and_incident_register(self):
        fresh = market.check_rule_freshness(as_of=datetime.date(2026, 12, 4), max_age_days=35)
        self.assertTrue(fresh["ok"], fresh)
        inc_path = os.path.join(ROOT, "docs", "incidents.md")
        self.assertTrue(os.path.exists(inc_path))
        with open(inc_path, encoding="utf-8") as fh:
            self.assertIn("SEV-1", fh.read())


if __name__ == "__main__":
    unittest.main()
