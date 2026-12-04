"""Phase 6 tests: profile, realism, limit generation, confidence shrinkage, calibration, allocation, autonomy."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from _load import ROOT, load

prof = load("india-profile", "profile")
alloc = load("india-allocate", "allocate")


class Phase6Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="phase6-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_profile_realism_and_limit_confirmation(self):
        p1 = prof.build_profile({"capital_trading_inr": 50000})
        p2 = prof.build_profile({"capital_trading_inr": 50000})
        self.assertEqual(p1, p2)
        with self.assertRaises(prof.ProfileError):
            prof.build_profile({"autonomy": 3})

        small = prof.realism_check(r_history=[0.2] * 10, trades_per_month=40, avg_risk_inr=400)
        self.assertFalse(small["sufficient_data"])
        self.assertIn("not enough data", small["note"])

        # Roadmap 6.2 worked example: 40 trades * Rs 400 * +0.10 R = Rs 1,600
        ok = prof.realism_check(r_history=[0.10] * 30, trades_per_month=40, avg_risk_inr=400, target_monthly_inr=3200)
        self.assertEqual(ok["expected_monthly_profit_inr"], 1600.0)
        self.assertEqual(ok["required_risk_per_trade_inr"], 800.0)
        self.assertFalse(ok["risk_raised_for_target"])

        g_refused = prof.generate_limits(p1, {"max_loss_per_trade_inr": 250, "max_daily_loss_inr": 1000}, confirm=False)
        self.assertTrue(g_refused["requires_confirmation"])
        self.assertFalse(g_refused["saved"])
        g_ok = prof.generate_limits(p1, {"max_loss_per_trade_inr": 250, "max_daily_loss_inr": 1000}, confirm=True)
        self.assertTrue(g_ok["saved"])

        rep = prof.monthly_progress_report(
            trades_by_setup={"orb": [{"r_multiple": -0.2, "net_inr": -100, "gross_inr": -80, "charges_inr": 20}] * 5},
            profile=p1, realism=ok, month_str="2026-10",
            out_path=os.path.join(self.tmp, "2026-10.md"),
        )
        self.assertIn("orb", rep["demoted_setups"])
        self.assertEqual(rep["setups"]["orb"]["recommended_tier"], "none")

    def test_profile_draft_requires_cli_confirmation_and_rejects_a_stale_revision(self):
        path = os.path.join(self.tmp, "profile.json")
        config = os.path.join(self.tmp, "config.json")
        draft_path = os.path.join(self.tmp, "profile-draft.json")
        active = prof.build_profile({"capital_trading_inr": 40000, "exclusions": ["TCS"]})
        prof.atomic_write_json(path, active)
        prof.atomic_write_json(config, {"paper": True, "max_daily_loss_inr": 200})
        draft = {"version": 1, "base_revision": prof.json_revision(active),
                 "changes": {"target_return_pct": 0, "loss_limits": {"day": 1000}}}
        prof.atomic_write_json(draft_path, draft)
        command = [sys.executable, os.path.join(ROOT, "india-profile", "profile.py"),
                   "apply-draft", draft_path, "--profile", path]

        preview = subprocess.run(command, capture_output=True, encoding="utf-8", check=True)
        proposed = json.loads(preview.stdout)
        self.assertFalse(proposed["applied"])
        self.assertEqual(proposed["profile"]["target_return_pct"], 0)
        self.assertEqual(proposed["profile"]["loss_limits"]["week"], active["loss_limits"]["week"])
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), active)

        confirmed = subprocess.run(command + ["--confirm"], capture_output=True, encoding="utf-8", check=True)
        self.assertTrue(json.loads(confirmed.stdout)["applied"])
        with open(path, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), proposed["profile"])
        with open(config, encoding="utf-8") as fh:
            self.assertEqual(json.load(fh), {"paper": True, "max_daily_loss_inr": 200})

        stale = subprocess.run(command + ["--confirm"], capture_output=True, encoding="utf-8")
        self.assertEqual(stale.returncode, 1)
        self.assertIn("active profile changed", stale.stderr)

    def test_confidence_shrinkage_downgrade_and_calibration_gate(self):
        # 10 trades at +0.40 R gives lower shrunk R / lower tier than 200 trades at +0.20 R
        few = alloc.score_candidate({"symbol": "A", "measured_net_r": 0.40, "trade_count": 10, "tm_net_r": 0.05})
        many = alloc.score_candidate({"symbol": "B", "measured_net_r": 0.20, "trade_count": 200, "tm_net_r": 0.20})
        self.assertLess(few["shrunk_setup_r"], many["shrunk_setup_r"])
        self.assertNotEqual(few["tier"], "high")
        self.assertEqual(many["tier"], "high")

        with self.assertRaises(alloc.AllocateError):
            alloc.adjust_tier(symbol="A", current_tier="medium", new_tier="high", reason="looks good")
        log_path = os.path.join(self.tmp, "confidence-adjustments.jsonl")
        rec = alloc.adjust_tier(symbol="A", current_tier="high", new_tier="medium", reason="news overhang", log_path=log_path)
        self.assertEqual(rec["to_tier"], "medium")
        self.assertTrue(os.path.exists(log_path))

        self.assertFalse(alloc.evaluate_calibration_gate({"high": {"trades": 10, "avg_r": 0.3}, "medium": {"trades": 30, "avg_r": 0.1}, "low": {"trades": 30, "avg_r": 0.0}})["active"])
        self.assertFalse(alloc.evaluate_calibration_gate({"high": {"trades": 35, "avg_r": 0.1}, "medium": {"trades": 35, "avg_r": 0.2}, "low": {"trades": 35, "avg_r": 0.0}})["active"])
        self.assertTrue(alloc.evaluate_calibration_gate({"high": {"trades": 35, "avg_r": 0.3}, "medium": {"trades": 35, "avg_r": 0.15}, "low": {"trades": 35, "avg_r": 0.02}})["active"])

    def test_risk_first_allocation_caps_and_autonomy(self):
        # Roadmap 6.4 worked example style: A 40 shares (Rs 40,000), B 50 shares (Rs 25,000), D 75 shares (Rs 18,750), C skipped; Rs 1,000 total risk
        cfg = {
            "capital_trading_inr": 100000.0,
            "base_risk_inr": 500.0,
            "daily_risk_budget_inr": 1000.0,
            "max_stock_pct": 40.0,
            "cash_buffer_pct": 0.0,
            "min_order_inr": 100.0,
        }
        cands = [
            {"symbol": "A", "entry": 1000.0, "stop": 990.0, "risk_per_share_incl_charges": 10.0, "tier": "high", "multiplier": 1.2, "measured_net_r": 0.30, "trade_count": 100, "tm_net_r": 0.30, "sector": "IT"},
            {"symbol": "B", "entry": 500.0, "stop": 494.0, "risk_per_share_incl_charges": 6.0, "tier": "medium", "multiplier": 0.6, "measured_net_r": 0.35, "trade_count": 100, "tm_net_r": 0.35, "sector": "Energy"},
            {"symbol": "D", "entry": 250.0, "stop": 246.0, "risk_per_share_incl_charges": 4.0, "tier": "medium", "multiplier": 0.6, "measured_net_r": 0.20, "trade_count": 60, "tm_net_r": 0.20, "sector": "Auto"},
            {"symbol": "C", "entry": 300.0, "stop": 295.0, "risk_per_share_incl_charges": 5.0, "tier": "none", "measured_net_r": -0.05, "trade_count": 30, "tm_net_r": -0.05, "sector": "Power"},
        ]
        res = alloc.allocate_candidates(cands, cfg, autonomy=1)
        by_sym = {row["symbol"]: row for row in res["allocations"]}
        self.assertEqual((by_sym["A"]["qty"], by_sym["A"]["amount_inr"]), (40, 40000.0))
        self.assertIn("per-stock cap", by_sym["A"]["caps_that_bit"])
        self.assertEqual((by_sym["B"]["qty"], by_sym["B"]["amount_inr"]), (50, 25000.0))
        self.assertEqual((by_sym["D"]["qty"], by_sym["D"]["amount_inr"]), (75, 18750.0))
        self.assertEqual(by_sym["C"]["qty"], 0)
        self.assertEqual(res["total_risk_allocated_inr"], 1000.0)
        self.assertLessEqual(res["total_risk_allocated_inr"], 1000.0)
        self.assertIs(res["live_tickets_emitted"], False)

        # Quarter-Kelly refused below 200 trades, capped at max_mult when >= 200
        with self.assertRaises(alloc.AllocateError):
            alloc.allocate_candidates(cands, cfg, use_quarter_kelly=True, calibrated_trades=50)
        qk = alloc.allocate_candidates(cands, cfg, use_quarter_kelly=True, calibrated_trades=250)
        self.assertLessEqual(qk["allocations"][0]["multiplier"], 1.2)

        # Autonomy level 3 refused
        with self.assertRaises(alloc.AllocateError):
            alloc.allocate_candidates(cands, cfg, autonomy=3)


if __name__ == "__main__":
    unittest.main()
