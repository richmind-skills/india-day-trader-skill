"""Walk-forward evaluation framework, metrics, baselines, regime/stock-quality features, and variant runner (Phase 5)."""

import datetime
import hashlib
import json
import math
import os
import random
import re
import subprocess

from india_core.market import charges, tick_size
from india_core.state import atomic_write_text, locked_file

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_EXPERIMENTS_PATH = os.path.join(ROOT, "docs", "experiments.md")


class HoldoutAccessError(Exception):
    pass


def chronological_splits(records, *, train_frac=0.6, val_frac=0.2, holdout_frac=0.2,
                         date_key="date", tuning=False):
    """Split time-ordered records strictly chronologically; block holdout access during tuning (REQ-EVAL-01)."""
    ordered = sorted(records, key=lambda r: str(r.get(date_key, "")))
    n = len(ordered)
    t_end = int(round(n * train_frac))
    v_end = min(n, t_end + int(round(n * val_frac)))
    train = ordered[:t_end]
    val = ordered[t_end:v_end]
    holdout = [] if tuning else ordered[v_end:]
    return {
        "train": train,
        "validation": val,
        "holdout": holdout,
        "holdout_locked": bool(tuning),
        "counts": {"total": n, "train": len(train), "validation": len(val), "holdout": len(ordered[v_end:])},
    }


def read_holdout_split(splits, *, tuning=False):
    if tuning or splits.get("holdout_locked"):
        raise HoldoutAccessError("holdout split is locked and cannot be read during tuning (REQ-EVAL-01)")
    return list(splits.get("holdout") or [])


def walk_forward_folds(records, *, train_size, val_size, step_size=None, date_key="date"):
    """Generate rolling chronological (train, validation) out-of-sample folds (REQ-EVAL-01)."""
    ordered = sorted(records, key=lambda r: str(r.get(date_key, "")))
    step = step_size or val_size
    folds = []
    idx = 0
    while idx + train_size + val_size <= len(ordered):
        folds.append({
            "fold": len(folds) + 1,
            "train": ordered[idx:idx + train_size],
            "validation": ordered[idx + train_size:idx + train_size + val_size],
        })
        idx += step
    return folds


def build_reproducibility_record(*, seed, config, data_version, rules_version, repo_root=ROOT):
    """Capture code SHA/fingerprint, config, data_version, rules_version, and random seed (REQ-EVAL-02)."""
    code_sha = None
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_root, stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=3)
        if out.returncode == 0:
            code_sha = out.stdout.decode("utf-8", "replace").strip()
    except (OSError, subprocess.SubprocessError):
        pass
    if not code_sha:
        h = hashlib.sha256()
        h.update(json.dumps(config or {}, sort_keys=True, default=str).encode("utf-8"))
        code_sha = "tree-" + h.hexdigest()[:12]
    return {
        "code_sha": code_sha,
        "seed": int(seed),
        "config": dict(config or {}),
        "data_version": str(data_version),
        "rules_version": rules_version,
    }


def realism_check(*, r_history, trades_per_month, avg_risk_inr, target_monthly_inr=None, seed=19, bootstrap_runs=1000):
    """Bootstrap monthly profit 10th-90th percentile & losing-month probability; never raises risk (REQ-GOAL-02)."""
    n_trades = int(trades_per_month)
    avg_risk = float(avg_risk_inr)
    rs = [float(x) for x in (r_history or [])]
    if len(rs) < 30:
        max_loss_month = round(n_trades * avg_risk, 2)
        return {
            "sufficient_data": False,
            "note": "not enough data (< 30 trades); showing risk side only",
            "trades_sample": len(rs),
            "worst_case_risk_inr": max_loss_month,
            "risk_raised_for_target": False,
        }
    mean_r = sum(rs) / len(rs)
    expected_profit = round(n_trades * avg_risk * mean_r, 2)
    rng = random.Random(seed)
    outcomes = []
    losing = 0
    for _ in range(int(bootstrap_runs)):
        total_r = sum(rng.choice(rs) for _ in range(n_trades))
        p = round(total_r * avg_risk, 2)
        outcomes.append(p)
        if p < 0:
            losing += 1
    outcomes.sort()
    p10 = outcomes[max(0, int(0.10 * len(outcomes)))]
    p90 = outcomes[min(len(outcomes) - 1, int(0.90 * len(outcomes)))]
    req_risk = None
    if target_monthly_inr is not None and mean_r > 0 and n_trades > 0:
        req_risk = round(float(target_monthly_inr) / (n_trades * mean_r), 2)
    return {
        "sufficient_data": True,
        "trades_sample": len(rs),
        "trades_per_month": n_trades,
        "avg_risk_inr": round(avg_risk, 2),
        "net_expectancy_r": round(mean_r, 4),
        "expected_monthly_profit_inr": expected_profit,
        "p10_inr": p10,
        "p90_inr": p90,
        "losing_month_chance_pct": round(100.0 * losing / float(len(outcomes)), 2),
        "required_risk_per_trade_inr": req_risk,
        "risk_raised_for_target": False,
    }


def evaluate_calibration_gate(tier_stats, min_per_tier=30):
    """Require enough trades per active tier and decreasing net R across tiers."""
    averages = []
    for tier in ("high", "medium", "low"):
        stats = tier_stats.get(tier) or {}
        try:
            count = int(stats.get("trades", 0))
            if count < min_per_tier:
                return {"active": False, "reason": "tier %s has %d trades (< %d)" % (tier, count, min_per_tier)}
            average = float(stats["avg_r"])
            if not math.isfinite(average):
                raise ValueError("non-finite average")
        except (AttributeError, KeyError, OverflowError, TypeError, ValueError):
            return {"active": False, "reason": "tier %s has incomplete calibration data" % tier}
        averages.append(average)
    high, medium, low = averages
    if not high > medium > low:
        return {"active": False, "reason": "tier ordering broken (high %.3f, medium %.3f, low %.3f)" % (high, medium, low)}
    return {"active": True, "reason": "calibration verified across all tiers"}


def compute_setup_metrics(trades):
    """Compute standard per-setup evaluation metrics (REQ-EVAL-03)."""
    n = len(trades)
    if n == 0:
        return {
            "trades": 0, "win_rate": 0.0, "avg_win_r": 0.0, "avg_loss_r": 0.0,
            "net_expectancy_r": 0.0, "net_expectancy_inr": 0.0, "confidence_interval_90": [0.0, 0.0],
            "profit_factor": 0.0, "max_drawdown_inr": 0.0, "worst_losing_streak": 0,
            "exposure_pct": 0.0, "cost_share_pct": 0.0,
            "avg_entry_slippage_ticks": 0.0, "avg_exit_slippage_ticks": 0.0,
            "rule_adherence_pct": 100.0, "sample_note": "not enough to tell",
        }
    rs = [float(t.get("r_multiple", 0.0) or 0.0) for t in trades]
    nets = [float(t.get("net_inr", 0.0) or 0.0) for t in trades]
    gross_profits = sum(x for x in nets if x > 0)
    gross_losses = sum(abs(x) for x in nets if x < 0)
    wins_r = [r for r in rs if r > 0]
    losses_r = [r for r in rs if r < 0]

    mean_r = sum(rs) / n
    var_r = sum((r - mean_r) ** 2 for r in rs) / max(1, n - 1) if n > 1 else 0.0
    se_r = math.sqrt(var_r / n)
    z90 = 1.645
    ci90 = [round(mean_r - z90 * se_r, 4), round(mean_r + z90 * se_r, 4)]

    cum = peak = max_dd = 0.0
    streak = worst_streak = 0
    for net in nets:
        cum += net
        peak = max(peak, cum)
        max_dd = max(max_dd, peak - cum)
        if net < 0:
            streak += 1
            worst_streak = max(worst_streak, streak)
        else:
            streak = 0

    tot_charges = sum(float(t.get("charges_inr", 0.0) or 0.0) for t in trades)
    tot_abs_gross = sum(abs(float(t.get("gross_inr", 0.0) or 0.0)) for t in trades)
    cost_share = round(100.0 * tot_charges / tot_abs_gross, 2) if tot_abs_gross > 0 else 0.0
    adh = [t for t in trades if str(t.get("rule_adherence", "yes")).lower() in ("yes", "true", "1")]
    in_slips = [float(t.get("entry_slippage_ticks", 0.0) or 0.0) for t in trades]
    out_slips = [float(t.get("exit_slippage_ticks", 0.0) or 0.0) for t in trades]
    exposures = [float(t.get("exposure_pct", 0.0) or 0.0) for t in trades]

    return {
        "trades": n,
        "win_rate": round(100.0 * sum(1 for net in nets if net > 0) / n, 2),
        "avg_win_r": round(sum(wins_r) / len(wins_r), 4) if wins_r else 0.0,
        "avg_loss_r": round(sum(losses_r) / len(losses_r), 4) if losses_r else 0.0,
        "net_expectancy_r": round(mean_r, 4),
        "net_expectancy_inr": round(sum(nets) / n, 2),
        "confidence_interval_90": ci90,
        "profit_factor": round(gross_profits / gross_losses, 3) if gross_losses > 0 else (99.0 if gross_profits > 0 else 0.0),
        "max_drawdown_inr": round(max_dd, 2),
        "worst_losing_streak": worst_streak,
        "exposure_pct": round(sum(exposures) / len(exposures), 2) if exposures else 0.0,
        "cost_share_pct": cost_share,
        "avg_entry_slippage_ticks": round(sum(in_slips) / n, 2),
        "avg_exit_slippage_ticks": round(sum(out_slips) / n, 2),
        "rule_adherence_pct": round(100.0 * len(adh) / n, 2),
        "sample_note": "not enough to tell" if n < 30 else "sufficient sample",
    }


def compute_baselines(trades, *, nifty_returns_pct=None, capital=50000.0, seed=42):
    """Compare strategy against (1) no trade, (2) random entry with same stops, and (3) buy-and-hold NIFTY (REQ-EVAL-04)."""
    rng = random.Random(seed)
    n = len(trades)
    strat_net = round(sum(float(t.get("net_inr", 0.0) or 0.0) for t in trades), 2)
    rand_rs = []
    for t in trades:
        r_abs = abs(float(t.get("r_multiple", 1.0) or 1.0))
        rand_rs.append(r_abs if rng.random() < 0.45 else -1.0)
    rand_avg_r = round(sum(rand_rs) / n, 4) if n else 0.0
    nifty_ret = float(sum(nifty_returns_pct or []))
    nifty_inr = round(float(capital) * nifty_ret / 100.0, 2)
    return {
        "strategy": {"trades": n, "net_inr": strat_net, "avg_r": round(sum(float(t.get("r_multiple", 0.0) or 0.0) for t in trades) / n, 4) if n else 0.0},
        "no_trade": {"trades": 0, "net_inr": 0.0, "avg_r": 0.0},
        "random_entry_same_stops": {"trades": n, "avg_r": rand_avg_r},
        "buy_and_hold_nifty": {"return_pct": round(nifty_ret, 2), "net_inr": nifty_inr},
    }


def enrich_trade_context(*, closes, nifty_closes=None, or_volume=None, avg_or_volume=None,
                         open_price=None, prev_close=None, nifty_or_direction=None,
                         vix_level=None, vix_change=None, breadth_above_sma20_pct=None,
                         sector_trend=None, avg_turnover_inr=None, spread_pct=None,
                         event_flags=()):
    """Compute REQ-EDGE-05 (regime) and REQ-EDGE-06 (stock-quality) features for journal & ledger."""
    def _pct_vs_sma(series, win):
        if not series or len(series) < win or series[-1] is None:
            return None
        sma = sum(series[-win:]) / float(win)
        return round(100.0 * (series[-1] - sma) / sma, 2) if sma else None

    def _ret(series, n_days):
        if not series or len(series) <= n_days or not series[-1 - n_days]:
            return None
        return (series[-1] / series[-1 - n_days]) - 1.0

    rs20 = rs60 = None
    if closes and nifty_closes:
        s20, n20 = _ret(closes, 20), _ret(nifty_closes, 20)
        if s20 is not None and n20 is not None:
            rs20 = round(100.0 * (s20 - n20), 2)
        s60, n60 = _ret(closes, 60), _ret(nifty_closes, 60)
        if s60 is not None and n60 is not None:
            rs60 = round(100.0 * (s60 - n60), 2)

    rel_vol = round(float(or_volume) / float(avg_or_volume), 2) if (or_volume and avg_or_volume) else None
    gap_pct = round(100.0 * (float(open_price) - float(prev_close)) / float(prev_close), 2) if (open_price and prev_close) else None

    return {
        "regime": {
            "nifty_vs_sma20_pct": _pct_vs_sma(nifty_closes, 20),
            "nifty_vs_sma50_pct": _pct_vs_sma(nifty_closes, 50),
            "nifty_or_direction": nifty_or_direction,
            "vix_level": vix_level,
            "vix_change": vix_change,
            "breadth_above_sma20_pct": breadth_above_sma20_pct,
            "sector_trend": sector_trend,
        },
        "stock_quality": {
            "rs_vs_nifty_20d_pct": rs20,
            "rs_vs_nifty_60d_pct": rs60,
            "relative_or_volume": rel_vol,
            "opening_gap_pct": gap_pct,
            "avg_turnover_inr": avg_turnover_inr,
            "spread_pct": spread_pct,
            "event_flags": list(event_flags or []),
        },
    }


def log_experiment(*, exp_id, date_str, setup, category, variant, trades, net_avg_r,
                   profit_factor, decision, notes="", path=DEFAULT_EXPERIMENTS_PATH):
    """Append one variant record to docs/experiments.md cleanly (REQ-EVAL-05)."""
    row = "| %s | %s | %s | %s | %s | %d | %.3f | %.2f | %s | %s |\n" % (
        exp_id, date_str, setup, category, variant, int(trades), float(net_avg_r),
        float(profit_factor), decision, str(notes).replace("|", "/"),
    )
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with locked_file(path):
        cur = ""
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                cur = fh.read()
        atomic_write_text(path, cur + row)
    return row


def count_setup_variants(setup=None, path=DEFAULT_EXPERIMENTS_PATH):
    """Count logged variants overall or for a setup (REQ-EVAL-05)."""
    if not os.path.exists(path):
        return 0
    count = 0
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if not re.match(r"^\|\s*EXP-", line):
                continue
            parts = [p.strip() for p in line.split("|")[1:-1]]
            if len(parts) >= 3 and (setup is None or parts[2].lower() == str(setup).lower()):
                count += 1
    return count


def compare_variants_out_of_sample(trades, variants, *, seed=42):
    """Evaluate filter/exit/entry/product/interval variants on OOS folds with baselines and metrics (REQ-EDGE-07..11)."""
    splits = chronological_splits(trades, tuning=True)
    oos = splits["validation"]
    base_metrics = compute_setup_metrics(oos)
    baselines = compute_baselines(oos, seed=seed)
    results = []
    for name, predicate in variants.items():
        sub = [t for t in oos if predicate(t)]
        results.append({"variant": name, "metrics": compute_setup_metrics(sub)})
    return {"base": base_metrics, "baselines": baselines, "variants": results, "seed": seed}
