"""Portfolio-level risk limits, sector caps, cooldowns, and override logging (REQ-RISK-01..05)."""

import datetime
import json
import os

from india_core.market import IST
from india_core.state import append_jsonl, locked_file

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_SECTORS_PATH = os.path.join(HERE, "sectors.json")


def load_sector_map(path=None):
    target = path or DEFAULT_SECTORS_PATH
    if not os.path.exists(target):
        return {}
    with open(target, encoding="utf-8") as fh:
        doc = json.load(fh)
    raw = doc.get("sectors") if isinstance(doc, dict) and "sectors" in doc else doc
    return {str(k).upper(): str(v) for k, v in (raw or {}).items()}


def _parse_trade_date(rec):
    for k in ("exit_time", "time", "at", "date", "timestamp"):
        v = rec.get(k)
        if not v:
            continue
        s = str(v).strip()
        if len(s) >= 10:
            try:
                return datetime.date.fromisoformat(s[:10])
            except ValueError:
                pass
    return None


def load_lane_trades(working_dir, lane="paper"):
    """Load closed trades with net_inr and date for a single lane ('paper' or 'live')."""
    lane_name = "live" if lane == "live" else "paper"
    trades = []
    # Check paper/portfolio.json or live/portfolio.json first
    port_path = os.path.join(working_dir, lane_name, "portfolio.json")
    if os.path.exists(port_path):
        try:
            with open(port_path, encoding="utf-8") as fh:
                doc = json.load(fh)
            for t in (doc.get("closed_trades") or []):
                if isinstance(t, dict) and t.get("net_inr") is not None:
                    trades.append(t)
        except (OSError, ValueError):
            pass
    # Also check lane state/broker.json closed fills/trades if present
    broker_path = os.path.join(working_dir, lane_name, "broker.json")
    if not os.path.exists(broker_path) and lane_name == "paper":
        broker_path = os.path.join(working_dir, "state", "broker.json")
    if os.path.exists(broker_path) and not trades:
        try:
            with open(broker_path, encoding="utf-8") as fh:
                bdoc = json.load(fh)
            for t in (bdoc.get("closed_trades") or bdoc.get("trades") or []):
                if isinstance(t, dict) and t.get("net_inr") is not None:
                    trades.append(t)
        except (OSError, ValueError):
            pass
    return trades


def compute_lane_loss_usage(trades, today):
    """Compute today's, ISO week's, and calendar month's realised net loss (>= 0) plus consecutive loss streak."""
    iso_year, iso_week, _ = today.isocalendar()
    ym = (today.year, today.month)
    daily_loss = 0.0
    weekly_loss = 0.0
    monthly_loss = 0.0
    today_trades = []
    for t in trades:
        d = _parse_trade_date(t)
        if d is None:
            continue
        try:
            net = float(t.get("net_inr", 0.0))
        except (TypeError, ValueError):
            continue
        if d == today:
            today_trades.append(net)
            if net < 0:
                daily_loss += abs(net)
        t_iso = d.isocalendar()
        if (t_iso[0], t_iso[1]) == (iso_year, iso_week) and d <= today:
            if net < 0:
                weekly_loss += abs(net)
        if (d.year, d.month) == ym and d <= today:
            if net < 0:
                monthly_loss += abs(net)

    consec_losses = 0
    for net in reversed(today_trades):
        if net < 0:
            consec_losses += 1
        else:
            break
    return {
        "daily_realised_loss_inr": round(daily_loss, 2),
        "weekly_realised_loss_inr": round(weekly_loss, 2),
        "monthly_realised_loss_inr": round(monthly_loss, 2),
        "consecutive_losses_today": consec_losses,
    }


def open_risk_and_sectors(open_positions, sector_map=None):
    """Compute current open rupee risk (entry - stop) * qty and open count per sector."""
    smap = sector_map if sector_map is not None else load_sector_map()
    open_risk = 0.0
    sector_counts = {}
    for pos in open_positions or []:
        qty = float(pos.get("qty", pos.get("shares", 0)) or 0)
        if qty <= 0:
            continue
        sym = str(pos.get("symbol") or pos.get("tradingsymbol") or "").upper()
        entry = pos.get("avg_entry", pos.get("average_price", pos.get("entry")))
        stop = pos.get("stop")
        if entry is not None and stop is not None:
            open_risk += max(0.0, (float(entry) - float(stop)) * qty)
        sec = smap.get(sym, "Other")
        sector_counts[sec] = sector_counts.get(sec, 0) + 1
    return round(open_risk, 2), sector_counts


def check_portfolio_risk_caps(
    *,
    symbol,
    order_risk_inr,
    cfg,
    today,
    working_dir=None,
    lane="paper",
    open_positions=None,
    lane_trades=None,
    sector_map=None,
):
    """Evaluate REQ-RISK-01 (weekly/monthly), REQ-RISK-02 (cooldown), and REQ-RISK-03 (open risk & sector caps)."""
    reasons = []
    trades = lane_trades if lane_trades is not None else (load_lane_trades(working_dir, lane=lane) if working_dir else [])
    usage = compute_lane_loss_usage(trades, today)

    max_w = cfg.get("max_weekly_loss_inr")
    if max_w is not None and usage["weekly_realised_loss_inr"] >= float(max_w):
        reasons.append(
            "weekly loss (%s): %.2f realised this week reached limit %.2f"
            % (lane, usage["weekly_realised_loss_inr"], float(max_w))
        )

    max_m = cfg.get("max_monthly_loss_inr")
    if max_m is not None and usage["monthly_realised_loss_inr"] >= float(max_m):
        reasons.append(
            "monthly loss (%s): %.2f realised this month reached limit %.2f"
            % (lane, usage["monthly_realised_loss_inr"], float(max_m))
        )

    cd = cfg.get("cooldown_after_losses")
    if cd is not None and int(cd) > 0 and usage["consecutive_losses_today"] >= int(cd):
        reasons.append(
            "cool-down: %d consecutive losing trades today reached limit %d"
            % (usage["consecutive_losses_today"], int(cd))
        )

    pos_list = list(open_positions or [])
    if not pos_list and working_dir:
        port_path = os.path.join(working_dir, "live" if lane == "live" else "paper", "portfolio.json")
        if os.path.exists(port_path):
            try:
                with open(port_path, encoding="utf-8") as fh:
                    pos_list = json.load(fh).get("positions") or []
            except (OSError, ValueError):
                pass

    smap = sector_map if sector_map is not None else load_sector_map()
    cur_open_risk, sector_counts = open_risk_and_sectors(pos_list, smap)
    max_open = cfg.get("max_open_risk_inr")
    if max_open is not None and (cur_open_risk + float(order_risk_inr)) > float(max_open):
        reasons.append(
            "open risk cap: open %.2f + new %.2f = %.2f exceeds limit %.2f"
            % (cur_open_risk, float(order_risk_inr), cur_open_risk + float(order_risk_inr), float(max_open))
        )

    max_sec = cfg.get("max_positions_per_sector")
    sec = smap.get(str(symbol or "").upper(), "Other")
    if max_sec is not None and (sector_counts.get(sec, 0) + 1) > int(max_sec):
        reasons.append(
            "sector cap (%s): %d existing position(s) + 1 exceeds max %d per sector"
            % (sec, sector_counts.get(sec, 0), int(max_sec))
        )

    return {
        "ok": not reasons,
        "reasons": reasons,
        "usage": usage,
        "open_risk_inr": cur_open_risk,
        "sector": sec,
        "sector_counts": sector_counts,
    }


def record_override(*, overrides_path, who, rule, reason, order, when=None):
    """Append an explicit rule override to state/overrides.jsonl; refuse blank reason (REQ-RISK-05)."""
    clean_reason = str(reason or "").strip()
    if not clean_reason:
        raise ValueError("override refused: a non-empty reason is required")
    stamp = when or datetime.datetime.now(datetime.timezone.utc).astimezone(IST).replace(microsecond=0).isoformat()
    rec = {
        "when": stamp,
        "who": str(who or "user"),
        "rule": str(rule or ""),
        "reason": clean_reason,
        "order": order,
    }
    os.makedirs(os.path.dirname(os.path.abspath(overrides_path)), exist_ok=True)
    with locked_file(overrides_path):
        with open(overrides_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fh.flush()
    return rec


def read_overrides(overrides_path):
    if not overrides_path or not os.path.exists(overrides_path):
        return []
    out = []
    with open(overrides_path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                out.append(json.loads(line))
    return out
