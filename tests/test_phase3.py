"""Phase 3 tests: portfolio risk limits, operational states, reconciliation, mode toggle, and edge rules."""

import datetime
import json
import os
import shutil
import tempfile
import unittest

from _load import FIX, ROOT, load

check = load("india-risk", "check")
size = load("india-budget", "size")
ticket = load("india-broker", "ticket")
exit_mod = load("india-exit", "exit")
alerts = load("india-alerts", "alerts")
paper = load("india-paper", "paper")
mode_cli = __import__("mode")
risk_limits = __import__("india_core.risk_limits", fromlist=["record_override"])
ops = __import__("india_core.operations", fromlist=["evaluate_operational_state", "reconcile_broker_state"])
tc = __import__("india_core.trading_config", fromlist=["check_auto_disarm", "read_mode_file", "migrate_legacy_to_paper_lane"])
market = __import__("india_core.market", fromlist=["guard_stop_update"])


def _sample_order(sym="RELIANCE", qty=30, entry=1227.8, stop=1215.3, target=1240.3, setup="orb", why="ORB above 1223.40"):
    return {
        "variety": "regular",
        "exchange": "NSE",
        "tradingsymbol": sym,
        "transaction_type": "BUY",
        "quantity": qty,
        "product": "MIS",
        "order_type": "MARKET",
        "validity": "DAY",
        "tag": "indiaday",
        "why": why,
        "exit_plan": {
            "kind": "sl-m+limit",
            "stop_leg": {"variety": "regular", "exchange": "NSE", "tradingsymbol": sym, "transaction_type": "SELL", "quantity": qty, "product": "MIS", "order_type": "SL-M", "trigger_price": stop, "validity": "DAY", "tag": "indiaday"},
            "target_leg": {"variety": "regular", "exchange": "NSE", "tradingsymbol": sym, "transaction_type": "SELL", "quantity": qty, "product": "MIS", "order_type": "LIMIT", "price": target, "validity": "DAY", "tag": "indiaday"},
        },
        "plan": {"symbol": sym, "exchange": "NSE", "entry": entry, "stop": stop, "target": target, "setup": setup, "cas": True, "flat_by": "15:00"},
    }


class Phase3Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="phase3-")
        self.work = os.path.join(self.tmp, "work")
        os.makedirs(self.work)
        with open(os.path.join(ROOT, "india-budget", "config.example.json"), encoding="utf-8") as fh:
            self.base_cfg = json.load(fh)
        with open(os.path.join(self.work, "config.json"), "w", encoding="utf-8") as fh:
            json.dump(self.base_cfg, fh, indent=2)
        self.now = datetime.datetime(2026, 10, 19, 4, 20)  # 09:50 IST Monday

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_weekly_monthly_cooldown_open_risk_sector_caps_and_overrides(self):
        ord_item = _sample_order()
        base_cfg = dict(self.base_cfg, budget=50000, max_trades_per_day=5)

        # 1. Weekly loss blocks new entry; exit remains allowed
        res_w = check.check(
            [ord_item], dict(base_cfg, max_weekly_loss_inr=1000),
            today="2026-10-19", now=self.now, lane="paper",
            lane_trades=[{"exit_time": "2026-10-19T09:40:00+05:30", "net_inr": -1050.0}],
        )
        self.assertEqual(res_w["block"], 1)
        self.assertIn("weekly loss", " ".join(res_w["results"][0]["reasons"]))

        sell_exit = {"variety": "regular", "exchange": "NSE", "tradingsymbol": "RELIANCE", "transaction_type": "SELL",
                     "quantity": 30, "product": "MIS", "order_type": "MARKET", "validity": "DAY", "tag": "indiaflatten"}
        res_exit = check.check(
            [sell_exit], dict(base_cfg, max_weekly_loss_inr=1000),
            portfolio={"cash": 50000, "positions": [{"ticker": "RELIANCE", "shares": 30, "product": "MIS"}]},
            today="2026-10-19", now=self.now, lane="paper",
            lane_trades=[{"exit_time": "2026-10-19T09:40:00+05:30", "net_inr": -1050.0}],
        )
        self.assertEqual(res_exit["pass"], 1)

        # 2. Monthly loss blocks while weekly limit is looser
        res_m = check.check(
            [ord_item], dict(base_cfg, max_monthly_loss_inr=2000),
            today="2026-10-19", now=self.now, lane="paper",
            lane_trades=[{"exit_time": "2026-10-05T10:00:00+05:30", "net_inr": -2100.0}],
        )
        self.assertEqual(res_m["block"], 1)
        self.assertIn("monthly loss", " ".join(res_m["results"][0]["reasons"]))

        # 3. Cool-down after 2 consecutive losses today
        res_cd = check.check(
            [ord_item], dict(base_cfg, cooldown_after_losses=2),
            today="2026-10-19", now=self.now, lane="paper",
            lane_trades=[
                {"exit_time": "2026-10-19T09:35:00+05:30", "net_inr": -200.0},
                {"exit_time": "2026-10-19T09:45:00+05:30", "net_inr": -150.0},
            ],
        )
        self.assertEqual(res_cd["block"], 1)
        self.assertIn("cool-down", " ".join(res_cd["results"][0]["reasons"]))

        # 4. Open-risk cap & sector cap (RELIANCE & ONGC are both Energy in sectors.json)
        open_pos = [{"symbol": "ONGC", "qty": 100, "avg_entry": 250.0, "stop": 244.0}]  # 600 open risk, 1 Energy pos
        res_or = check.check(
            [ord_item], dict(base_cfg, max_open_risk_inr=800),
            today="2026-10-19", now=self.now, open_positions=open_pos,
        )
        self.assertIn("open risk cap", " ".join(res_or["results"][0]["reasons"]))
        res_sec = check.check(
            [ord_item], dict(base_cfg, max_positions_per_sector=1),
            today="2026-10-19", now=self.now, open_positions=open_pos,
        )
        self.assertIn("sector cap (Energy)", " ".join(res_sec["results"][0]["reasons"]))

        # 5. Paper loss never blocks live trade (separate lane isolation)
        res_live_ok = check.check(
            [ord_item], dict(base_cfg, paper=False, max_weekly_loss_inr=1000),
            today="2026-10-19", now=self.now, lane="live", working_dir=self.work,
            lane_trades=[],
        )
        self.assertEqual(res_live_ok["pass"], 1)

        # 6. Override requires a reason and appears in weekly report
        ov_path = os.path.join(self.work, "state", "overrides.jsonl")
        with self.assertRaises(ValueError):
            risk_limits.record_override(overrides_path=ov_path, who="user", rule="timemachine", reason="   ", order="RELIANCE")
        risk_limits.record_override(overrides_path=ov_path, who="user", rule="timemachine", reason="strong breadth confirmation", order="RELIANCE")
        wk = paper.generate_week_report("2026-10-23", working_dir=self.work)
        self.assertIn("## Overrides", wk)
        self.assertIn("strong breadth confirmation", wk)

    def test_operational_states_and_broker_reconciliation(self):
        self.assertTrue(ops.evaluate_operational_state()["entries_allowed"])
        failure_flags = [
            {"feed_connected": False},
            {"stale_data": True},
            {"duplicate_signal": True},
            {"restarted_unreconciled": True},
            {"partial_fill_pending": True},
            {"unconfirmed_order": True},
            {"cancel_replace_race": True},
            {"ledger_broker_mismatch": True},
        ]
        for kw in failure_flags:
            with self.subTest(flag=kw):
                st = ops.evaluate_operational_state(**kw)
                self.assertFalse(st["entries_allowed"])
                self.assertTrue(st["exits_allowed"])

        rec_ok = ops.reconcile_broker_state(
            local_positions=[{"symbol": "RELIANCE", "exchange": "NSE", "product": "MIS", "qty": 30}],
            broker_positions=[{"symbol": "RELIANCE", "exchange": "NSE", "product": "MIS", "qty": 30}],
        )
        self.assertTrue(rec_ok["match"])
        rec_bad = ops.reconcile_broker_state(
            local_positions=[{"symbol": "RELIANCE", "exchange": "NSE", "product": "MIS", "qty": 30}],
            broker_positions=[{"symbol": "RELIANCE", "exchange": "NSE", "product": "MIS", "qty": 0}],
        )
        self.assertFalse(rec_bad["match"])
        res_blk = check.check([_sample_order()], dict(self.base_cfg, budget=50000), today="2026-10-19", now=self.now, reconciliation=rec_bad)
        self.assertEqual(res_blk["block"], 1)
        self.assertIn("reconciliation mismatch", " ".join(res_blk["results"][0]["reasons"]))

    def test_mode_toggle_gates_expiry_auto_disarm_live_limits_and_shadow(self):
        # Legacy migration into paper lane
        with open(os.path.join(self.work, "portfolio.json"), "w", encoding="utf-8") as fh:
            json.dump({"cash": 50000, "positions": []}, fh)
        mig = tc.migrate_legacy_to_paper_lane(self.work)
        self.assertIn("portfolio.json", mig["migrated"])

        gate_path = os.path.join(self.work, "gate.md")
        with open(gate_path, "w", encoding="utf-8") as fh:
            fh.write("Promotion gate APPROVED 2026-12-04 for orb\n")

        # arm live refuses each failing condition cleanly
        self.assertEqual(mode_cli.main(["arm", "live", "--working-dir", self.work, "--now", "2026-10-19 08:50",
                                        "--gate-file", gate_path, "--allowed-symbols", "RELIANCE", "--shadow-days", "5",
                                        "--tests-passed", "--clean-repo", "--broker-login-valid", "--reconciliation-clean",
                                        "--confirm", "ARM LIVE 2026-10-19 RELIANCE"]), 1)

        # arm shadow succeeds & live ticket shows SHADOW executable=false and logs live/shadow.jsonl
        self.assertEqual(mode_cli.main(["arm", "shadow", "--working-dir", self.work, "--now", "2026-10-19 08:50",
                                        "--gate-file", gate_path, "--live-limits", '{"max_loss_per_trade_inr": 250, "allowed_symbols": ["RELIANCE"]}']), 0)
        mode_doc = tc.read_mode_file(self.work, now_utc=datetime.datetime(2026, 10, 19, 3, 20))
        self.assertEqual(mode_doc["mode"], "shadow")
        self.assertTrue(mode_doc["paper_enabled"])

        # All true arms live cleanly & records mode-log.jsonl
        self.assertEqual(mode_cli.main(["arm", "live", "--working-dir", self.work, "--now", "2026-10-19 08:50",
                                        "--gate-file", gate_path, "--allowed-symbols", "RELIANCE", "--shadow-days", "14",
                                        "--tests-passed", "--clean-repo", "--broker-login-valid", "--reconciliation-clean",
                                        "--live-limits", '{"max_loss_per_trade_inr": 200, "allowed_symbols": ["RELIANCE"]}',
                                        "--confirm", "ARM LIVE 2026-10-19 RELIANCE"]), 0)
        # Daily expiry past 15:30 IST returns paper
        expired = tc.read_mode_file(self.work, now_utc=datetime.datetime(2026, 10, 19, 10, 10))  # 15:40 IST
        self.assertEqual(expired["mode"], "paper")
        self.assertTrue(expired["expired"])

        # Auto-disarm preserves open exits
        ad = tc.check_auto_disarm(working_dir=self.work, now_utc=datetime.datetime(2026, 10, 19, 4, 20), reconciliation_mismatch=True)
        self.assertTrue(ad["should_disarm"])
        self.assertFalse(ad["open_exits_cancelled"])

        # Corrupt mode.json fails closed to paper
        with open(os.path.join(self.work, "mode.json"), "w", encoding="utf-8") as fh:
            fh.write("{corrupt")
        self.assertEqual(tc.read_mode_file(self.work)["mode"], "paper")

        # live_limits stricter wins (limit 200 < config 500 blocks 413.82 trade) and allowed_symbols blocks TCS
        res_ll = check.check(
            [_sample_order("TCS")], dict(self.base_cfg, paper=False, budget=50000),
            today="2026-10-19", now=self.now, lane="live",
            mode_doc={"mode": "live", "live_limits": {"max_loss_per_trade_inr": 200, "allowed_symbols": ["RELIANCE"]}},
        )
        msg = " ".join(res_ll["results"][0]["reasons"])
        self.assertIn("max loss per trade", msg)
        self.assertIn("allowed_symbols", msg)

        # Render ticket lane banners (PAPER / SHADOW / LIVE ACCOUNT, REAL MONEY) & shadow log
        ord_item = _sample_order()
        fp = ticket.fingerprint(ord_item)
        risk_doc = {"date": "2026-10-19", "results": [{"fingerprint": fp, "verdict": "PASS", "kind": "entry", "rule_versions": {}}]}
        live_cfg_p = os.path.join(self.work, "config.live.json")
        with open(live_cfg_p, "w", encoding="utf-8") as fh:
            json.dump(dict(self.base_cfg, paper=False), fh)
        with open(os.path.join(self.work, "orders.json"), "w", encoding="utf-8") as fh:
            json.dump({"created_at": "2026-10-19T09:50:00+05:30", "paper": False, "orders": [ord_item]}, fh)
        with open(os.path.join(self.work, "state-risk.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(risk_doc, paper=False), fh)

        txt_paper, _ = ticket.render(ord_item, 1, 1, self.base_cfg, risk_doc, {"orders": []}, "2026-10-19", now=self.now, config_path=live_cfg_p)
        self.assertIn("LANE: PAPER", txt_paper)

        mode_cli.main(["arm", "shadow", "--working-dir", self.work, "--now", "2026-10-19 08:50"])
        self.assertEqual(ticket.main(["show", "--orders", os.path.join(self.work, "orders.json"), "--config", live_cfg_p,
                                      "--risk", os.path.join(self.work, "state-risk.json"), "--state", os.path.join(self.work, "live-st.json"),
                                      "--now", "2026-10-19 09:50", "--json"]), 0)
        self.assertTrue(os.path.exists(os.path.join(self.work, "live", "shadow.jsonl")))
        with open(os.path.join(self.work, "live", "shadow.jsonl"), encoding="utf-8") as fh:
            sh_row = json.loads(fh.read().splitlines()[-1])
        self.assertFalse(sh_row["executable"])
        self.assertFalse(sh_row["passed"])  # missing live LTP -> recorded as shadow failure

        # Missing why on approve is refused (REQ-EDGE-04)
        no_why_ord = _sample_order(why="")
        with open(os.path.join(self.work, "orders-nowhy.json"), "w", encoding="utf-8") as fh:
            json.dump({"orders": [no_why_ord]}, fh)
        with open(os.path.join(self.work, "paper-risk.json"), "w", encoding="utf-8") as fh:
            json.dump(dict(risk_doc, paper=True), fh)
        with self.assertRaises(ticket.TicketError):
            ticket.cmd_approve(type("A", (), {
                "orders": os.path.join(self.work, "orders-nowhy.json"),
                "config": os.path.join(self.work, "config.json"),
                "lane": None, "risk": os.path.join(self.work, "paper-risk.json"),
                "state": os.path.join(self.work, "st.json"), "now": "2026-10-19 09:50",
                "today": "2026-10-19", "index": 1, "reply": "yes RELIANCE", "why": "",
                "kite_ltp": None, "price": None, "fill_price": "1227.80",
                "portfolio": os.path.join(self.work, "pf.json"),
            })())

    def test_edge_rules_tm_gate_stop_ratchet_cost_share_and_sizing(self):
        ord_item = _sample_order()
        # 1. REQ-EDGE-01 Time Machine gate blocks -0.058 R README example and < 20 firings
        res_tm = check.check(
            [ord_item], dict(self.base_cfg, budget=50000), today="2026-10-19", now=self.now,
            timemachine={"net_avg_r": -0.058, "history_firings": 27},
        )
        self.assertEqual(res_tm["block"], 1)
        self.assertIn("timemachine:", " ".join(res_tm["results"][0]["reasons"]))
        # Passing explicit override unblocks timemachine gate
        res_tm_ov = check.check(
            [ord_item], dict(self.base_cfg, budget=50000), today="2026-10-19", now=self.now,
            timemachine={"net_avg_r": -0.058, "history_firings": 27},
            overrides=[{"rule": "timemachine", "reason": "human reviewed override"}],
        )
        self.assertEqual(res_tm_ov["pass"], 1)

        for real_doc in ({"history": {"triggered": 19}, "mc": {"avg_R_net": 0.1}},
                         {"history": {"triggered": 27}, "mc": {"avg_R_net": -0.058}},
                         {"history": {"triggered": 27}, "mc": {}}):
            blocked = check.check([ord_item], dict(self.base_cfg, budget=50000), today="2026-10-19", now=self.now,
                                  timemachine=real_doc)
            self.assertEqual(blocked["block"], 1)
            self.assertIn("timemachine:", " ".join(blocked["results"][0]["reasons"]))

        # 2. REQ-EDGE-02 Never lower stop; break-even only when enabled
        with self.assertRaises(ValueError):
            market.guard_stop_update(1215.30, 1210.00)
        self.assertEqual(market.guard_stop_update(1215.30, 1220.00), 1220.0)
        self.assertEqual(market.guard_stop_update(1215.30, entry=1227.80, last_price=1241.00, auto_breakeven_1r=False), 1215.3)
        self.assertEqual(market.guard_stop_update(1215.30, entry=1227.80, last_price=1241.00, auto_breakeven_1r=True), 1227.8)

        # 3. REQ-EDGE-03 Cost-share rule at, below, and above threshold
        # 30 shares RELIANCE entry 1227.80 stop 1215.30: charges 38.82 / 375 = 10.35%
        s_over = size.size_trade(
            {"symbol": "RELIANCE", "exchange": "NSE", "entry": 1227.8, "stop": 1215.3, "target": 1240.3, "date": "2026-10-19", "cas": True},
            dict(self.base_cfg, max_cost_share_pct=10),
        )
        self.assertIsNotNone(s_over["refusal"])
        self.assertIn("cost share", s_over["refusal"])
        s_ok = size.size_trade(
            {"symbol": "RELIANCE", "exchange": "NSE", "entry": 1227.8, "stop": 1215.3, "target": 1240.3, "date": "2026-10-19", "cas": True},
            dict(self.base_cfg, max_cost_share_pct=11),
        )
        self.assertIsNone(s_ok["refusal"])

        # 4. REQ-EDGE-12 Sizing policy rejects full Kelly & clamps size during losing streak
        with self.assertRaises(size.SizeError):
            size.size_trade(
                {"symbol": "RELIANCE", "exchange": "NSE", "entry": 1227.8, "stop": 1215.3, "target": 1240.3, "date": "2026-10-19", "cas": True},
                dict(self.base_cfg, sizing_policy="full_kelly"),
            )
        s_streak = size.size_trade(
            {"symbol": "RELIANCE", "exchange": "NSE", "entry": 1227.8, "stop": 1215.3, "target": 1240.3, "date": "2026-10-19", "cas": True},
            dict(self.base_cfg, max_loss_per_trade_inr=900, base_max_loss_per_trade_inr=500, recent_losses=2),
        )
        self.assertEqual(s_streak["max_loss_per_trade_inr"], 500.0)


if __name__ == "__main__":
    unittest.main()
