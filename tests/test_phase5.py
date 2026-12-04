"""Phase 5 tests: walk-forward evaluation, reproducibility, metrics, baselines, variant log, regime/stock quality."""

import csv
import json
import os
import shutil
import tempfile
import unittest

from _load import ROOT, load

paper = load("india-paper", "paper")
ev = __import__("india_core.eval_framework", fromlist=[
    "HoldoutAccessError", "build_reproducibility_record", "chronological_splits",
    "compare_variants_out_of_sample", "compute_baselines", "compute_setup_metrics",
    "count_setup_variants", "enrich_trade_context", "log_experiment", "read_holdout_split",
    "walk_forward_folds",
])


class Phase5EvalTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="phase5-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _sample_trades(self, n=40):
        out = []
        for i in range(n):
            win = (i % 3) != 0
            r = 1.4 if win else -1.0
            net = 520.0 if win else -410.0
            gross = 560.0 if win else -370.0
            out.append({
                "date": "2026-10-%02d" % ((i % 28) + 1),
                "symbol": "RELIANCE",
                "setup": "orb",
                "r_multiple": r,
                "net_inr": net,
                "gross_inr": gross,
                "charges_inr": 40.0,
                "entry_slippage_ticks": 1,
                "exit_slippage_ticks": 1,
                "exposure_pct": 12.0,
                "rule_adherence": "yes",
                "regime_ok": (i % 2) == 0,
            })
        return out

    def test_walk_forward_holdout_guard_and_reproducibility(self):
        trades = self._sample_trades(30)
        locked = ev.chronological_splits(trades, tuning=True)
        self.assertTrue(locked["holdout_locked"])
        with self.assertRaises(ev.HoldoutAccessError):
            ev.read_holdout_split(locked, tuning=True)
        unlocked = ev.chronological_splits(trades, tuning=False)
        self.assertEqual(len(ev.read_holdout_split(unlocked)), 6)

        folds = ev.walk_forward_folds(trades, train_size=12, val_size=6)
        self.assertGreaterEqual(len(folds), 3)
        self.assertLessEqual(folds[0]["train"][-1]["date"], folds[0]["validation"][0]["date"])

        r1 = ev.build_reproducibility_record(seed=19, config={"budget": 50000}, data_version="2026-10-23", rules_version="2026-12-04")
        r2 = ev.build_reproducibility_record(seed=19, config={"budget": 50000}, data_version="2026-10-23", rules_version="2026-12-04")
        self.assertEqual(r1, r2)

    def test_metrics_baselines_and_variant_logging(self):
        small = ev.compute_setup_metrics(self._sample_trades(10))
        self.assertEqual(small["sample_note"], "not enough to tell")
        m = ev.compute_setup_metrics(self._sample_trades(36))
        self.assertEqual(m["trades"], 36)
        self.assertEqual(m["sample_note"], "sufficient sample")
        self.assertGreater(m["profit_factor"], 1.0)
        self.assertEqual(len(m["confidence_interval_90"]), 2)

        b = ev.compute_baselines(self._sample_trades(20), nifty_returns_pct=[1.5, -0.5], seed=19)
        self.assertIn("no_trade", b)
        self.assertIn("random_entry_same_stops", b)
        self.assertEqual(b["buy_and_hold_nifty"]["net_inr"], 500.0)

        exp_log = os.path.join(self.tmp, "experiments.md")
        ev.log_experiment(
            exp_id="EXP-001", date_str="2026-12-04", setup="orb", category="filter",
            variant="nifty_above_sma20", trades=20, net_avg_r=0.18, profit_factor=1.45,
            decision="keep", path=exp_log,
        )
        self.assertEqual(ev.count_setup_variants("orb", path=exp_log), 1)
        self.assertGreaterEqual(ev.count_setup_variants("orb"), 1)
        self.assertTrue(os.path.exists(os.path.join(ROOT, "docs", "data-history-decision.md")))

    def test_regime_stock_quality_journal_and_variant_comparison(self):
        ctx = ev.enrich_trade_context(
            closes=[100.0 + i for i in range(65)],
            nifty_closes=[200.0 + i * 0.5 for i in range(65)],
            or_volume=150000, avg_or_volume=100000, open_price=164.0, prev_close=162.0,
            nifty_or_direction="up", vix_level=13.5, vix_change=-0.4,
            breadth_above_sma20_pct=62.0, sector_trend="bullish",
            avg_turnover_inr=250000000.0, spread_pct=0.05, event_flags=["none"],
        )
        self.assertIsNotNone(ctx["regime"]["nifty_vs_sma20_pct"])
        self.assertIsNotNone(ctx["regime"]["nifty_vs_sma50_pct"])
        self.assertEqual(ctx["stock_quality"]["relative_or_volume"], 1.5)
        self.assertGreater(ctx["stock_quality"]["opening_gap_pct"], 0)

        work = os.path.join(self.tmp, "work")
        os.makedirs(work)
        shutil.copyfile(os.path.join(ROOT, "india-budget", "config.example.json"), os.path.join(work, "config.json"))
        ord_path = os.path.join(work, "orders.json")
        with open(ord_path, "w", encoding="utf-8") as fh:
            json.dump({
                "created_at": "2026-10-19T09:50:00+05:30",
                "orders": [{
                    "tradingsymbol": "RELIANCE", "exchange": "NSE", "transaction_type": "BUY",
                    "quantity": 30, "product": "MIS", "order_type": "MARKET",
                    "regime": ctx["regime"], "stock_quality": ctx["stock_quality"],
                    "plan": {"symbol": "RELIANCE", "exchange": "NSE", "entry": 1227.8, "stop": 1215.3, "target": 1240.3, "setup": "orb"},
                }],
            }, fh)
        paper.submit_orders(ord_path, working_dir=work, now_utc=paper.parse_now("2026-10-19 09:50"))
        paper.sync_journal(os.path.join(work, "paper", "ledger.jsonl"), os.path.join(work, "journal.csv"))
        with open(os.path.join(work, "journal.csv"), encoding="utf-8-sig", newline="") as fh:
            row = next(csv.DictReader(fh))
        self.assertIn("nifty_vs_sma20_pct", row["regime"])
        self.assertIn("rs_vs_nifty_20d_pct", row["stock_quality"])

        comp = ev.compare_variants_out_of_sample(
            self._sample_trades(40),
            variants={
                "filter_regime": lambda t: t.get("regime_ok"),
                "exit_1_5r": lambda t: t.get("r_multiple", 0) > 0 or True,
            },
        )
        self.assertEqual(len(comp["variants"]), 2)
        self.assertIn("baselines", comp)


if __name__ == "__main__":
    unittest.main()
