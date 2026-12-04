"""Confidence scoring, shrinkage, calibration gating, and risk-first capital allocation (india-allocate)."""

import argparse
import datetime
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from india_core.market import IST, charges  # noqa: E402
from india_core.eval_framework import evaluate_calibration_gate  # noqa: E402
from india_core.paths import work_path  # noqa: E402
from india_core.risk_limits import load_sector_map  # noqa: E402
from india_core.state import append_jsonl, atomic_write_json  # noqa: E402

TIERS = ("none", "low", "medium", "high")
TIER_MULTIPLIERS = {"none": 0.0, "low": 0.0, "medium": 0.6, "high": 1.2}
EVIDENCE_WEIGHTS = {
    "setup_expectancy": 0.35,
    "tm_history": 0.25,
    "regime_match": 0.15,
    "stock_quality": 0.15,
    "cost_quality": 0.10,
}


class AllocateError(Exception):
    pass


def shrink_expectancy(measured_r, trade_count, k=50.0):
    """Apply small-sample shrinkage: adjusted = measured * n / (n + k) (REQ-CONF-02)."""
    n = max(0, int(trade_count or 0))
    return round(float(measured_r) * n / float(n + float(k)), 4) if (n + float(k)) > 0 else 0.0


def score_candidate(cand, *, k=50.0, weights=None):
    """Compute shrunk expected R, 80% range, and confidence tier from the lower bound (REQ-CONF-01, REQ-CONF-02)."""
    w = dict(EVIDENCE_WEIGHTS)
    w.update(weights or {})
    measured = float(cand.get("measured_net_r", 0.0))
    n = int(cand.get("trade_count", 0))
    adj_setup = shrink_expectancy(measured, n, k=k)
    tm_r = float(cand.get("tm_net_r", adj_setup))
    reg_score = float(cand.get("regime_score", 0.0))
    qual_score = float(cand.get("stock_quality_score", 0.0))
    cost_ok = 0.0 if float(cand.get("cost_share_pct", 5.0)) <= 10.0 else -0.10
    event_pen = -0.50 if cand.get("event_risk") else 0.0
    data_pen = -0.50 if cand.get("data_stale") else 0.0

    expected_r = round(
        w["setup_expectancy"] * adj_setup
        + w["tm_history"] * tm_r
        + w["regime_match"] * reg_score
        + w["stock_quality"] * qual_score
        + w["cost_quality"] * (0.1 + cost_ok)
        + event_pen
        + data_pen,
        4,
    )
    se = 1.0 / math.sqrt(max(4, n + 1))
    z80 = 1.2816
    lo_80 = round(expected_r - z80 * se, 4)
    hi_80 = round(expected_r + z80 * se, 4)

    if cand.get("tier") in TIERS:
        tier = cand["tier"]
    elif expected_r <= 0 or n < 5 or cand.get("event_risk") or cand.get("data_stale"):
        tier = "none"
    elif lo_80 >= 0.08 or (adj_setup >= 0.14 and n >= 100):
        tier = "high"
    elif adj_setup >= 0.06 and n >= 25:
        tier = "medium"
    else:
        tier = "low"

    return {
        "symbol": str(cand.get("symbol") or "").upper(),
        "measured_net_r": measured,
        "trade_count": n,
        "shrunk_setup_r": adj_setup,
        "tm_net_r": tm_r,
        "regime_score": reg_score,
        "stock_quality_score": qual_score,
        "cost_share_pct": float(cand.get("cost_share_pct", 5.0)),
        "event_risk": bool(cand.get("event_risk")),
        "data_stale": bool(cand.get("data_stale")),
        "expected_net_r": expected_r,
        "range_80": [lo_80, hi_80],
        "tier": tier,
    }


def adjust_tier(*, symbol, current_tier, new_tier, reason, log_path=None):
    """Downgrade-only agent tier adjustment; rejects upgrades and blank reasons (REQ-CONF-03)."""
    cur = str(current_tier).lower()
    nxt = str(new_tier).lower()
    if cur not in TIERS or nxt not in TIERS:
        raise AllocateError("invalid tier")
    if TIERS.index(nxt) > TIERS.index(cur):
        raise AllocateError("upgrade rejected (%s -> %s): agent judgement is downgrade-only" % (cur, nxt))
    if TIERS.index(cur) - TIERS.index(nxt) > 1:
        raise AllocateError("downgrade must be one step at a time (%s -> %s)" % (cur, nxt))
    clean_reason = str(reason or "").strip()
    if not clean_reason:
        raise AllocateError("downgrade requires a written reason")
    rec = {
        "at": datetime.datetime.now(datetime.timezone.utc).astimezone(IST).replace(microsecond=0).isoformat(),
        "symbol": str(symbol).upper(),
        "from_tier": cur,
        "to_tier": nxt,
        "reason": clean_reason,
    }
    if log_path:
        append_jsonl(log_path, rec)
    return rec


def allocate_candidates(candidates, cfg, *, today="2026-10-19", multipliers=None, sector_map=None,
                        use_quarter_kelly=False, calibrated_trades=0, behind_target=False, autonomy=1):
    """Risk-first allocator matching Roadmap 6.4 worked example & hard caps (REQ-ALLOC-01..04, REQ-AUTO-01..02)."""
    if int(autonomy) >= 3:
        raise AllocateError("autonomy level %s is forbidden (max 2)" % autonomy)
    if str(cfg.get("sizing_policy") or "").lower() in ("full_kelly", "kelly"):
        raise AllocateError("full Kelly sizing is forbidden")

    mults = dict(TIER_MULTIPLIERS)
    mults.update(multipliers or {})
    max_mult = max(mults.values())
    if use_quarter_kelly and int(calibrated_trades) < 200:
        raise AllocateError("quarter-Kelly requires >= 200 calibrated trades (got %d)" % int(calibrated_trades))

    base_risk = float(cfg.get("base_risk_inr") or cfg.get("max_loss_per_trade_inr") or 500.0)
    # REQ-AUTO-02: being behind target NEVER increases base risk or multipliers
    _ = behind_target
    day_budget = float(cfg.get("daily_risk_budget_inr") or cfg.get("max_daily_risk_budget_inr") or 1000.0)
    cap_trading = float(cfg.get("capital_trading_inr") or cfg.get("budget") or 100000.0)
    max_stock_pct = float(cfg.get("max_stock_pct") or 40.0)
    cash_buf_pct = float(cfg.get("cash_buffer_pct") or 0.0)
    available_cash = cap_trading * (1.0 - cash_buf_pct / 100.0)
    max_sec = cfg.get("max_positions_per_sector")
    max_corr = cfg.get("max_positions_per_correlated_group")
    smap = sector_map if sector_map is not None else load_sector_map()
    allowed_syms = [str(x).upper() for x in (cfg.get("allowed_symbols") or [])]

    scored = []
    for c in candidates:
        ev = score_candidate(c)
        sym = ev["symbol"]
        mult = float(c.get("multiplier") if c.get("multiplier") is not None else mults.get(ev["tier"], 0.0))
        if use_quarter_kelly:
            mult = min(max_mult, max(0.0, 0.25 * max(0.0, ev["expected_net_r"]) * 4.0))
        risk_target = round(base_risk * mult, 2)
        entry = float(c["entry"])
        risk_ps = float(c.get("risk_per_share_incl_charges") or (entry - float(c["stop"])))
        qty_raw = int(math.floor(risk_target / risk_ps)) if (risk_ps > 0 and risk_target > 0) else 0
        amt_raw = round(qty_raw * entry, 2)
        exp_net_inr = round(risk_target * ev["expected_net_r"], 2)
        scored.append({
            "raw": c, "evidence": ev, "symbol": sym, "tier": ev["tier"], "multiplier": mult,
            "risk_target": risk_target, "entry": entry, "risk_ps": risk_ps,
            "qty_pre_caps": qty_raw, "amount_pre_caps": amt_raw, "expected_net_inr": exp_net_inr,
            "sector": c.get("sector") or smap.get(sym, "Other"),
            "corr_group": c.get("corr_group"),
        })

    # Rank descending by expected net INR (after dropping none/low tiers)
    scored.sort(key=lambda x: (-1 if x["tier"] in ("none", "low") else 0, -x["expected_net_inr"], x["symbol"]))

    rem_risk = day_budget
    rem_cash = available_cash
    sec_counts = {}
    corr_counts = {}
    allocations = []
    for item in scored:
        sym = item["symbol"]
        caps_hit = []
        skip_reason = None
        qty = item["qty_pre_caps"]
        entry = item["entry"]
        risk_ps = item["risk_ps"]

        if item["tier"] in ("none", "low") or item["multiplier"] <= 0:
            skip_reason = "tier %s dropped" % item["tier"]
            qty = 0
        elif allowed_syms and sym not in allowed_syms:
            skip_reason = "live_limits allowed_symbols"
            caps_hit.append("live_limits")
            qty = 0
        elif max_sec is not None and sec_counts.get(item["sector"], 0) >= int(max_sec):
            skip_reason = "sector cap (%s)" % item["sector"]
            caps_hit.append("sector cap")
            qty = 0
        elif max_corr is not None and item["corr_group"] and corr_counts.get(item["corr_group"], 0) >= int(max_corr):
            skip_reason = "correlated group cap (%s)" % item["corr_group"]
            caps_hit.append("correlated group cap")
            qty = 0
        else:
            # Cap 1: per-stock capital cap
            max_stock_amt = cap_trading * max_stock_pct / 100.0
            stock_q = int(math.floor(max_stock_amt / entry))
            if stock_q < qty:
                caps_hit.append("per-stock cap")
                qty = stock_q
            # Cap 2: daily risk budget
            risk_q = int(math.floor(rem_risk / risk_ps)) if risk_ps > 0 else 0
            if risk_q < qty:
                caps_hit.append("daily risk budget")
                qty = risk_q
            # Cap 3: cash buffer
            cash_q = int(math.floor(rem_cash / entry))
            if cash_q < qty:
                caps_hit.append("cash buffer")
                qty = cash_q
            # Cap 4: min sensible order / cost share
            min_ord = float(cfg.get("min_order_inr") or 0.0)
            if qty * entry < min_ord:
                caps_hit.append("min order")
                qty = 0
                skip_reason = "below min order"
            if qty <= 0 and not skip_reason:
                skip_reason = "budget/cap exhausted (%s)" % (", ".join(caps_hit) or "zero shares")

        amt = round(qty * entry, 2)
        used_risk = round(qty * risk_ps, 2)
        if qty > 0:
            rem_risk = round(max(0.0, rem_risk - used_risk), 2)
            rem_cash = round(max(0.0, rem_cash - amt), 2)
            sec_counts[item["sector"]] = sec_counts.get(item["sector"], 0) + 1
            if item["corr_group"]:
                corr_counts[item["corr_group"]] = corr_counts.get(item["corr_group"], 0) + 1

        allocations.append({
            "symbol": sym,
            "tier": item["tier"],
            "multiplier": item["multiplier"],
            "expected_net_r": item["evidence"]["expected_net_r"],
            "range_80": item["evidence"]["range_80"],
            "expected_net_inr": item["expected_net_inr"],
            "evidence": item["evidence"],
            "caps_that_bit": caps_hit,
            "qty": qty,
            "amount_inr": amt,
            "risk_inr": used_risk,
            "skip_reason": skip_reason,
        })

    return {
        "date": today,
        "autonomy": int(autonomy),
        "live_tickets_emitted": False if int(autonomy) < 2 else None,
        "daily_risk_budget_inr": day_budget,
        "total_risk_allocated_inr": round(day_budget - rem_risk, 2),
        "remaining_risk_cash_inr": rem_risk,
        "allocations": allocations,
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="Confidence scorer and risk-first allocator (india-allocate).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_al = sub.add_parser("allocate")
    p_al.add_argument("--candidates", default=work_path("candidates.json"))
    p_al.add_argument("--config", default=work_path("config.json"))
    p_al.add_argument("--out", default=work_path("allocation.json"))
    p_al.add_argument("--write", action="store_true")

    p_dg = sub.add_parser("downgrade")
    p_dg.add_argument("--symbol", required=True)
    p_dg.add_argument("--current-tier", required=True)
    p_dg.add_argument("--new-tier", required=True)
    p_dg.add_argument("--reason", required=True)
    p_dg.add_argument("--log", default=work_path("state/confidence-adjustments.jsonl"))

    p_cal = sub.add_parser("calibration")
    p_cal.add_argument("--stats", required=True)

    a = ap.parse_args(argv)
    try:
        if a.cmd == "allocate":
            cands = json.load(open(a.candidates, encoding="utf-8"))
            cfg = json.load(open(a.config, encoding="utf-8")) if os.path.exists(a.config) else {}
            res = allocate_candidates(cands if isinstance(cands, list) else cands.get("candidates", []), cfg)
            if a.write:
                atomic_write_json(a.out, res)
            print(json.dumps(res, indent=2))
            return 0
        if a.cmd == "downgrade":
            rec = adjust_tier(symbol=a.symbol, current_tier=a.current_tier, new_tier=a.new_tier, reason=a.reason, log_path=a.log)
            print(json.dumps(rec, indent=2))
            return 0
        if a.cmd == "calibration":
            stats = json.load(open(a.stats, encoding="utf-8"))
            print(json.dumps(evaluate_calibration_gate(stats), indent=2))
            return 0
    except AllocateError as exc:
        print("allocate.py: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
