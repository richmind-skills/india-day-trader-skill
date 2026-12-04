"""Paper trading simulator, fill model, and append-only ledger (india-paper).

Zerodha has no native paper account, so this module simulates fills locally
against realistic execution assumptions (fillmodel.json) using the same market
rules, charges, preflight gates, and risk verdicts as live trading. All orders
here carry executable=False and never invoke live broker APIs.

Standard library only, Python 3.8+.
"""

import argparse
import csv
import datetime
import gzip
import hashlib
import json
import math
import os
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from india_core.data_sources import SourcePermissionError, check_source_permission  # noqa: E402
from india_core.eval_framework import evaluate_calibration_gate  # noqa: E402
from india_core.market import (  # noqa: E402
    IST,
    charges,
    resolve_flat_by,
    round_to_tick,
    rule_versions,
    session_rules,
    tick_size,
    to_ist,
)
from india_core.paths import archive_directory, work_path, working_directory  # noqa: E402
from india_core.preflight import log_preflight, run_preflight  # noqa: E402
from india_core.provenance import make_provenance  # noqa: E402
from india_core.risk_limits import read_overrides  # noqa: E402
from india_core.settings import load as load_settings  # noqa: E402
from india_core.state import (  # noqa: E402
    append_jsonl,
    atomic_write_json,
    atomic_write_text,
    locked_file,
    make_intent_id,
    order_fingerprint,
)
from india_core.trading_config import read_trading_config  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_FILLMODEL_PATH = os.path.join(HERE, "fillmodel.json")
DEFAULT_BUDGET = 10000.0
USER_AGENT = "Mozilla/5.0 (compatible; india-day-trader-paper/1.0)"
JOURNAL_COLUMNS = [
    "date", "symbol", "setup", "signal_time", "entry_plan", "entry_fill",
    "stop", "target", "qty", "exit_time", "exit_price", "exit_reason",
    "gross_inr", "charges_inr", "net_inr", "r_multiple", "tm_net_avg_r",
    "nifty_trend", "vix", "taken", "why", "lesson", "signal_source",
    "late", "rule_adherence", "override", "urge", "regime", "stock_quality",
]
MANUAL_JOURNAL_COLUMNS = ("why", "lesson", "rule_adherence", "override", "urge")


class PaperError(Exception):
    pass


def parse_now(raw):
    """Parse --now string ('YYYY-MM-DD HH:MM[:SS]', ISO, or None) into aware UTC datetime."""
    if not raw:
        return datetime.datetime.now(datetime.timezone.utc)
    dt = parse_dt_ist(raw)
    return dt.astimezone(datetime.timezone.utc)


def parse_dt_ist(raw):
    """Parse epoch seconds, IST string, or ISO datetime into aware IST datetime."""
    if isinstance(raw, (int, float)):
        return datetime.datetime.fromtimestamp(float(raw), tz=datetime.timezone.utc).astimezone(IST)
    s = str(raw).strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    if s.endswith(" IST"):
        s = s[:-4].strip()
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d"):
        try:
            dt = datetime.datetime.strptime(s, fmt)
            return dt.replace(tzinfo=IST)
        except ValueError:
            pass
    try:
        dt = datetime.datetime.fromisoformat(s)
    except ValueError as exc:
        raise PaperError("bad timestamp: %r" % raw) from exc
    if dt.tzinfo is None:
        return dt.replace(tzinfo=IST)
    return dt.astimezone(IST)


def to_aware_ist(dt):
    """Convert any UTC/IST aware or UTC naive datetime into aware IST (+05:30)."""
    if dt.tzinfo is not None:
        return dt.astimezone(IST)
    return to_ist(dt).replace(tzinfo=IST)


def ist_iso(dt):
    """Format a datetime as ISO-8601 in IST with explicit +05:30 offset."""
    if dt is None:
        return None
    return to_aware_ist(dt).replace(microsecond=0).isoformat()


def load_fill_model(day=None, path=None):
    """Load the dated fill model active on `day` (defaults to latest/today)."""
    target = path or DEFAULT_FILLMODEL_PATH
    if not os.path.isabs(target) and not os.path.exists(target):
        candidate = os.path.join(ROOT, target)
        if os.path.exists(candidate):
            target = candidate
    with open(target, encoding="utf-8") as fh:
        doc = json.load(fh)
    models = doc.get("models") or []
    if not models:
        raise PaperError("fillmodel.json has no models")
    day_s = (day.isoformat() if isinstance(day, datetime.date) else str(day)) if day else None
    active = None
    for m in sorted(models, key=lambda x: str(x.get("effective_from", ""))):
        eff = str(m.get("effective_from", ""))
        if day_s is None or eff <= day_s:
            active = m
    return dict(active or models[0])


def resolve_paper_paths(working_dir=None, settings=None):
    """Resolve paper ledger, portfolio, reports, tape, journal, and config paths."""
    s = settings if settings is not None else load_settings(root=ROOT)
    paper_cfg = dict(s.get("paper") or {})
    w = os.path.abspath(working_dir) if working_dir else os.path.abspath(working_directory())
    ledger_dir = paper_cfg.get("ledger_dir")
    if ledger_dir and os.path.isabs(ledger_dir) and working_dir is None:
        pdir = ledger_dir
    else:
        rel_pdir = ledger_dir if (ledger_dir and not os.path.isabs(ledger_dir)) else "paper"
        if rel_pdir.startswith("trader-in" + os.sep) or rel_pdir.startswith("trader-in/"):
            rel_pdir = rel_pdir.split("trader-in", 1)[1].lstrip("\\/") or "paper"
        pdir = os.path.join(w, rel_pdir)
    tape_dir_cfg = paper_cfg.get("tape_dir")
    if tape_dir_cfg and os.path.isabs(tape_dir_cfg) and working_dir is None:
        tdir = tape_dir_cfg
    else:
        rel_tdir = tape_dir_cfg if (tape_dir_cfg and not os.path.isabs(tape_dir_cfg)) else "tape"
        if rel_tdir.startswith("trader-in" + os.sep) or rel_tdir.startswith("trader-in/"):
            rel_tdir = rel_tdir.split("trader-in", 1)[1].lstrip("\\/") or "tape"
        tdir = os.path.join(w, rel_tdir)
    return {
        "working": w,
        "paper_dir": pdir,
        "ledger": os.path.join(pdir, "ledger.jsonl"),
        "portfolio": os.path.join(pdir, "portfolio.json"),
        "reports_dir": os.path.join(pdir, "reports"),
        "tape_dir": tdir,
        "journal": os.path.join(w, "journal.csv"),
        "stop_file": os.path.join(w, "STOP"),
        "preflight_log": os.path.join(w, "state", "preflight.jsonl"),
        "config": os.path.join(w, "config.json"),
        "orders": os.path.join(w, "orders.json"),
        "plan": os.path.join(w, "plan.json"),
        "risk": os.path.join(w, "state", "risk.json"),
        "settings": s,
        "paper_cfg": paper_cfg,
    }


def _read_json_optional(path):
    if not path or not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def _starting_cash(config_path=None):
    has_paper_config = config_path and (
        os.path.exists(config_path) or os.path.exists(os.path.join(os.path.dirname(config_path), "config.paper.json"))
    )
    cfg = read_trading_config(config_path, lane="paper") if has_paper_config else {}
    if not cfg:
        ex_path = os.path.join(ROOT, "india-budget", "config.example.json")
        if os.path.exists(ex_path):
            cfg = read_trading_config(ex_path, lane="paper")
    try:
        return float(cfg.get("budget") or DEFAULT_BUDGET), cfg
    except (TypeError, ValueError):
        return DEFAULT_BUDGET, cfg


def _split_symbol(raw_sym, default_exch="NSE"):
    s = str(raw_sym or "").strip().upper()
    if ":" in s:
        exch, sym = s.split(":", 1)
        return exch.strip() or default_exch, sym.strip()
    if s.endswith(".NS"):
        return "NSE", s[:-3]
    if s.endswith(".BO"):
        return "BSE", s[:-3]
    return default_exch, s


def _source_is_indicative(source):
    src = str(source or "").lower()
    return "yahoo" in src or src in ("indicative", "delayed")


def read_ledger(ledger_path):
    """Read unique events from append-only ledger.jsonl in sequence order."""
    if not os.path.exists(ledger_path):
        return []
    events = []
    seen_ids = set()
    with open(ledger_path, encoding="utf-8") as fh:
        for line in fh:
            s = line.strip()
            if not s:
                continue
            ev = json.loads(s)
            ev_id = ev.get("event_id")
            if ev_id and ev_id in seen_ids:
                continue
            if ev_id:
                seen_ids.add(ev_id)
            events.append(ev)
    return events


def append_ledger_event(ledger_path, event):
    """Atomically append one event to ledger.jsonl unless its event_id already exists."""
    os.makedirs(os.path.dirname(os.path.abspath(ledger_path)), exist_ok=True)
    with locked_file(ledger_path):
        existing = read_ledger(ledger_path)
        created, rec = _stage_ledger_event(existing, event)
        if not created:
            return False, rec
        line = json.dumps(rec, ensure_ascii=False) + "\n"
        with open(ledger_path, "a", encoding="utf-8") as fh:
            fh.write(line)
            fh.flush()
        return True, rec


def _stage_ledger_event(events, event):
    for key in ("event_id", "fill_id"):
        value = event.get(key)
        if value:
            for saved in events:
                if saved.get(key) == value:
                    return False, saved
    seq = events[-1].get("seq", len(events)) + 1 if events else 1
    saved = {**event, "seq": seq, "executable": False}
    events.append(saved)
    return True, saved


def _compute_charges_safe(buy_val, sell_val, product="MIS", exchange="NSE", day=None, square_off=False):
    d = day
    if isinstance(d, str) and d:
        d = datetime.date.fromisoformat(d[:10])
    return charges(float(buy_val), float(sell_val), product=product, exchange=exchange, day=d, square_off=square_off)


def rebuild_portfolio(ledger_path, starting_cash=DEFAULT_BUDGET):
    """Deterministically reconstruct portfolio.json, trades, signals, and incidents from ledger.jsonl."""
    return _portfolio_from_events(read_ledger(ledger_path), starting_cash)


def _portfolio_from_events(events, starting_cash):
    cash = float(starting_cash)
    pending_orders = {}
    positions = {}
    closed_trades = []
    signals = []
    incidents = []
    seen_intents = {}
    seen_fills = set()
    realized_gross = 0.0
    total_charges = 0.0
    peak_equity = cash
    min_equity = cash
    max_intraday_drawdown = 0.0
    data_health = {"sources": [], "quotes": 0, "max_quote_age_s": None, "gaps": 0, "stale_events": 0}
    last_ts = None

    def _track_drawdown(cur_cash):
        nonlocal peak_equity, min_equity, max_intraday_drawdown
        if cur_cash > peak_equity:
            peak_equity = cur_cash
        if cur_cash < min_equity:
            min_equity = cur_cash
        dd = round(peak_equity - cur_cash, 2)
        if dd > max_intraday_drawdown:
            max_intraday_drawdown = dd

    for ev in events:
        etype = ev.get("event_type")
        ts = ev.get("timestamp")
        last_ts = ts or last_ts
        src = ev.get("source")
        if src and src not in data_health["sources"]:
            data_health["sources"].append(src)
        qage = ev.get("quote_age_seconds")
        if isinstance(qage, (int, float)):
            cur_max = data_health["max_quote_age_s"]
            data_health["max_quote_age_s"] = qage if cur_max is None else max(cur_max, qage)

        if etype == "signal":
            signals.append({
                "date": (ts or "")[:10],
                "symbol": ev.get("symbol"),
                "exchange": ev.get("exchange", "NSE"),
                "setup": ev.get("setup"),
                "signal_time": ev.get("reference_time") or ts,
                "entry_plan": ev.get("reference_price") or ev.get("price"),
                "stop": ev.get("stop"),
                "target": ev.get("target"),
                "qty": ev.get("qty"),
                "tm_net_avg_r": ev.get("tm_net_avg_r"),
                "nifty_trend": ev.get("nifty_trend"),
                "vix": ev.get("vix"),
                "taken": ev.get("taken", "yes" if not ev.get("skip_reason") else "no"),
                "skip_reason": ev.get("skip_reason"),
                "risk_blocked": False,
                "why": ev.get("why"),
                "signal_source": src or "paper",
                "indicative": bool(ev.get("indicative")),
                "late": ev.get("late", "no"),
                "regime": ev.get("regime"),
                "stock_quality": ev.get("stock_quality"),
                "intent_id": ev.get("intent_id"),
            })
        elif etype == "risk_decision":
            verdict = str(ev.get("verdict") or "").upper()
            iid = ev.get("intent_id")
            if verdict == "BLOCK":
                for sig in reversed(signals):
                    if (iid and sig.get("intent_id") == iid) or sig.get("symbol") == ev.get("symbol"):
                        sig["taken"] = "no"
                        sig["risk_blocked"] = True
                        sig["skip_reason"] = sig.get("skip_reason") or ev.get("reason") or "risk blocked"
                        break
        elif etype == "order_intent":
            iid = ev.get("intent_id") or ev.get("order_id")
            if iid and iid not in seen_intents:
                seen_intents[iid] = ev
                pending_orders[iid] = {
                    "intent_id": iid,
                    "symbol": ev.get("symbol"),
                    "exchange": ev.get("exchange", "NSE"),
                    "side": ev.get("side", "BUY"),
                    "qty": int(ev.get("qty", 0)),
                    "remaining_qty": int(ev.get("qty", 0)),
                    "filled_qty": 0,
                    "order_type": ev.get("order_type", "MARKET"),
                    "limit_price": ev.get("limit_price"),
                    "stop": ev.get("stop"),
                    "target": ev.get("target"),
                    "flat_by": ev.get("flat_by", "auto"),
                    "product": ev.get("product", "MIS"),
                    "cas": ev.get("cas"),
                    "decision_time": ev.get("decision_time") or ts,
                    "cancel_at": ev.get("cancel_at"),
                    "entry_plan": ev.get("reference_price"),
                    "setup": ev.get("setup"),
                    "why": ev.get("why"),
                    "source": src,
                    "indicative": bool(ev.get("indicative")),
                    "rule_versions": ev.get("rule_versions"),
                    "fill_model_version": ev.get("fill_model_version"),
                    "confidence": ev.get("confidence"),
                    "status": "pending",
                }
        elif etype == "acknowledgement":
            iid = ev.get("intent_id") or ev.get("order_id")
            if iid in pending_orders and pending_orders[iid]["status"] == "pending":
                pending_orders[iid]["status"] = "open"
        elif etype in ("fill", "exit"):
            fid = ev.get("fill_id")
            if fid and fid in seen_fills:
                continue
            if fid:
                seen_fills.add(fid)
            side = str(ev.get("side") or ("SELL" if etype == "exit" else "BUY")).upper()
            sym = ev.get("symbol")
            exch = ev.get("exchange", "NSE")
            prod = ev.get("product", "MIS")
            pkey = "%s:%s:%s" % (exch, sym, prod)
            qty = int(ev.get("qty", 0))
            price = float(ev.get("price", 0.0))
            iid = ev.get("intent_id") or ev.get("order_id")
            day_str = (ts or "")[:10]

            if side == "BUY" and qty > 0:
                buy_val = qty * price
                c_open = _compute_charges_safe(buy_val, 0.0, product=prod, exchange=exch, day=day_str)["total"]
                cash = round(cash - buy_val - c_open, 2)
                total_charges = round(total_charges + c_open, 2)
                order_info = pending_orders.get(iid) or {}
                if iid in pending_orders:
                    po = pending_orders[iid]
                    po["filled_qty"] = po.get("filled_qty", 0) + qty
                    po["remaining_qty"] = max(0, po.get("remaining_qty", 0) - qty)
                    po["status"] = "filled" if po["remaining_qty"] == 0 else "partial"
                    if po["remaining_qty"] == 0:
                        pending_orders.pop(iid, None)
                pos = positions.get(pkey)
                if pos is None:
                    positions[pkey] = {
                        "key": pkey,
                        "symbol": sym,
                        "exchange": exch,
                        "product": prod,
                        "qty": qty,
                        "avg_entry": price,
                        "cost_basis": round(buy_val, 2),
                        "open_charges": round(c_open, 2),
                        "entry_time": ts,
                        "decision_time": order_info.get("decision_time") or ev.get("decision_time") or ts,
                        "entry_plan": order_info.get("entry_plan") or ev.get("reference_price"),
                        "intent_id": iid,
                        "stop": ev.get("stop") if ev.get("stop") is not None else order_info.get("stop"),
                        "target": ev.get("target") if ev.get("target") is not None else order_info.get("target"),
                        "flat_by": ev.get("flat_by") or order_info.get("flat_by") or "auto",
                        "cas": ev.get("cas") if ev.get("cas") is not None else order_info.get("cas"),
                        "setup": ev.get("setup") or order_info.get("setup"),
                        "why": ev.get("why") or order_info.get("why"),
                        "source": src or order_info.get("source"),
                        "indicative": bool(ev.get("indicative") or order_info.get("indicative")),
                        "slippage_ticks_entry": ev.get("slippage_ticks", 0),
                        "latency_seconds": ev.get("latency_seconds", 0),
                        "rule_versions": ev.get("rule_versions") or order_info.get("rule_versions"),
                        "fill_model_version": ev.get("fill_model_version") or order_info.get("fill_model_version"),
                        "confidence": order_info.get("confidence"),
                        "status": "open",
                        "stuck": False,
                        "stuck_reason": None,
                    }
                else:
                    old_qty = pos["qty"]
                    new_qty = old_qty + qty
                    pos["cost_basis"] = round(pos["cost_basis"] + buy_val, 2)
                    pos["avg_entry"] = round(pos["cost_basis"] / new_qty, 4)
                    pos["qty"] = new_qty
                    pos["open_charges"] = round(pos["open_charges"] + c_open, 2)
                    if pos["intent_id"] != iid:
                        pos["confidence"] = None
                for sig in reversed(signals):
                    if (iid and sig.get("intent_id") == iid) or sig.get("symbol") == sym:
                        sig["taken"] = "yes"
                        sig["entry_fill"] = positions[pkey]["avg_entry"]
                        break
                _track_drawdown(cash)

            elif side == "SELL" and qty > 0 and pkey in positions:
                pos = positions[pkey]
                sell_qty = min(qty, pos["qty"])
                ratio = sell_qty / float(pos["qty"])
                alloc_cost = round(pos["cost_basis"] * ratio, 2)
                alloc_open_ch = round(pos["open_charges"] * ratio, 2)
                exit_val = round(sell_qty * price, 2)
                sq = str(ev.get("exit_reason") or "").lower() in ("auto_square_off", "square_off")
                c_tot = _compute_charges_safe(alloc_cost, exit_val, product=prod, exchange=exch, day=day_str, square_off=sq)
                delta_ch = round(c_tot["total"] - alloc_open_ch, 2)
                cash = round(cash + exit_val - delta_ch, 2)
                total_charges = round(total_charges + delta_ch, 2)
                gross = round(exit_val - alloc_cost, 2)
                net = round(gross - c_tot["total"], 2)
                realized_gross = round(realized_gross + gross, 2)

                entry_p = alloc_cost / sell_qty
                risk_sh = abs(entry_p - float(pos["stop"])) if pos.get("stop") else 0.0
                planned_risk = risk_sh * sell_qty if risk_sh > 0 else 0.0
                r_mult = round(net / planned_risk, 3) if planned_risk > 0 else None

                trade = {
                    "date": (pos.get("entry_time") or day_str)[:10],
                    "symbol": sym,
                    "exchange": exch,
                    "product": prod,
                    "setup": pos.get("setup"),
                    "qty": sell_qty,
                    "entry_plan": pos.get("entry_plan"),
                    "entry_price": round(entry_p, 2),
                    "entry_time": pos.get("entry_time"),
                    "stop": pos.get("stop"),
                    "target": pos.get("target"),
                    "exit_time": ts,
                    "exit_price": round(price, 2),
                    "exit_reason": ev.get("exit_reason") or "exit",
                    "entry_slippage_ticks": pos.get("slippage_ticks_entry", 0),
                    "exit_slippage_ticks": ev.get("slippage_ticks", 0),
                    "gross_inr": gross,
                    "charges_inr": c_tot["total"],
                    "charges_breakdown": c_tot,
                    "net_inr": net,
                    "risk_inr": planned_risk,
                    "r_multiple": r_mult,
                    "confidence": pos.get("confidence"),
                    "source": src or pos.get("source"),
                    "indicative": bool(ev.get("indicative") or pos.get("indicative")),
                    "why": pos.get("why"),
                    "intent_id": pos.get("intent_id"),
                    "rule_versions": pos.get("rule_versions"),
                    "fill_model_version": pos.get("fill_model_version"),
                }
                closed_trades.append(trade)
                for sig in reversed(signals):
                    if (pos.get("intent_id") and sig.get("intent_id") == pos.get("intent_id")) or sig.get("symbol") == sym:
                        sig.update({
                            "exit_time": ts,
                            "exit_price": trade["exit_price"],
                            "exit_reason": trade["exit_reason"],
                            "gross_inr": gross,
                            "charges_inr": c_tot["total"],
                            "net_inr": net,
                            "r_multiple": r_mult,
                        })
                        break
                rem = pos["qty"] - sell_qty
                if rem <= 0:
                    positions.pop(pkey, None)
                else:
                    pos["qty"] = rem
                    pos["cost_basis"] = round(pos["cost_basis"] - alloc_cost, 2)
                    pos["open_charges"] = round(pos["open_charges"] - alloc_open_ch, 2)
                _track_drawdown(cash)
        elif etype == "cancel":
            iid = ev.get("intent_id") or ev.get("order_id")
            if iid in pending_orders:
                pending_orders.pop(iid, None)
                for sig in reversed(signals):
                    if iid and sig.get("intent_id") == iid and sig.get("entry_fill") is None:
                        sig["taken"] = "no"
                        sig["skip_reason"] = sig.get("skip_reason") or ev.get("reason") or "cancelled"
                        break
        elif etype == "replace":
            iid = ev.get("intent_id") or ev.get("order_id")
            if iid in pending_orders:
                for k in ("limit_price", "qty", "remaining_qty", "stop", "target", "cancel_at"):
                    if ev.get(k) is not None:
                        pending_orders[iid][k] = ev[k]
        elif etype == "position":
            pkey = ev.get("position_key") or "%s:%s:%s" % (ev.get("exchange", "NSE"), ev.get("symbol"), ev.get("product", "MIS"))
            if pkey in positions:
                if ev.get("stuck") is not None:
                    positions[pkey]["stuck"] = bool(ev["stuck"])
                    positions[pkey]["status"] = "stuck" if ev["stuck"] else "open"
                    positions[pkey]["stuck_reason"] = ev.get("reason")
                if ev.get("reason") and ev.get("stuck"):
                    incidents.append({"timestamp": ts, "kind": "stuck_position", "symbol": ev.get("symbol"), "detail": ev.get("reason")})

    realized_net = round(sum(t["net_inr"] for t in closed_trades), 2)
    pos_list = list(positions.values())
    peak_open_risk = 0.0
    for p in pos_list:
        if p.get("stop") is not None:
            peak_open_risk += max(0.0, (p["avg_entry"] - float(p["stop"])) * p["qty"])
    return {
        "lane": "paper",
        "executable": False,
        "starting_cash": round(float(starting_cash), 2),
        "cash": cash,
        "realized_gross_inr": realized_gross,
        "total_charges_inr": total_charges,
        "realized_net_inr": realized_net,
        "max_intraday_drawdown_inr": max_intraday_drawdown,
        "peak_open_risk_inr": round(peak_open_risk, 2),
        "positions": pos_list,
        "pending_orders": list(pending_orders.values()),
        "closed_trades": closed_trades,
        "signals": signals,
        "data_health": data_health,
        "incidents": incidents,
        "event_count": len(events),
        "last_seq": events[-1]["seq"] if events else 0,
        "updated_at": last_ts,
    }


def reconcile_portfolio(ledger_path, portfolio_path, starting_cash=DEFAULT_BUDGET):
    """Compare portfolio.json against ledger rebuild and repair atomically on drift or corruption."""
    expected = rebuild_portfolio(ledger_path, starting_cash=starting_cash)
    discrepancy = None
    if os.path.exists(portfolio_path):
        try:
            with open(portfolio_path, encoding="utf-8") as fh:
                current = json.load(fh)
            if not isinstance(current, dict):
                discrepancy = "portfolio file is not a JSON object"
            else:
                for key in ("cash", "positions", "pending_orders", "event_count", "realized_net_inr"):
                    if current.get(key) != expected.get(key):
                        discrepancy = "portfolio %s disagrees with ledger" % key
                        break
        except (OSError, ValueError, json.JSONDecodeError) as exc:
            discrepancy = "corrupted portfolio file (%s)" % exc
    if discrepancy:
        expected.setdefault("incidents", []).append({
            "timestamp": expected.get("updated_at"),
            "kind": "reconciliation_rebuild",
            "detail": discrepancy,
        })
        expected["rebuilt_from_discrepancy"] = discrepancy
    os.makedirs(os.path.dirname(os.path.abspath(portfolio_path)), exist_ok=True)
    atomic_write_json(portfolio_path, expected)
    return expected, discrepancy


def _record_tape(tape_dir, symbol, exchange, kind, rows):
    if not rows:
        return None
    by_day = {}
    for r in rows:
        day_str = r["time"].strftime("%Y-%m-%d")
        by_day.setdefault(day_str, []).append(r)
    last_path = None
    for day_str, day_rows in by_day.items():
        day_dir = os.path.join(tape_dir, day_str)
        os.makedirs(day_dir, exist_ok=True)
        path = os.path.join(day_dir, "%s-%s.%s.jsonl" % (exchange, symbol, kind))
        last_path = path
        with locked_file(path):
            seen = set()
            if os.path.exists(path):
                with open(path, encoding="utf-8") as fh:
                    for line in fh:
                        line = line.strip()
                        if not line:
                            continue
                        try:
                            rec = json.loads(line)
                            seen.add((rec.get("time"), rec.get("price", rec.get("c"))))
                        except ValueError:
                            pass
            lines = []
            for r in day_rows:
                rec = dict(r)
                rec["time"] = ist_iso(r["time"])
                if rec.get("end_time"):
                    rec["end_time"] = ist_iso(r["end_time"])
                key = (rec["time"], rec.get("price", rec.get("c")))
                if key in seen:
                    continue
                seen.add(key)
                lines.append(json.dumps(rec, ensure_ascii=False) + "\n")
            if lines:
                with open(path, "a", encoding="utf-8") as fh:
                    fh.writelines(lines)
                    fh.flush()
    return last_path


def compress_tape_day(tape_dir, day_str):
    """Compress all .jsonl tape files for `day_str` into .jsonl.gz cleanly."""
    day_dir = os.path.join(tape_dir, day_str)
    if not os.path.isdir(day_dir):
        return []
    out = []
    for name in sorted(os.listdir(day_dir)):
        if not name.endswith(".jsonl"):
            continue
        src = os.path.join(day_dir, name)
        gz_path = src + ".gz"
        tmp = gz_path + ".tmp-%d" % os.getpid()
        with open(src, "rb") as fh_in, gzip.open(tmp, "wb") as fh_out:
            while True:
                chunk = fh_in.read(65536)
                if not chunk:
                    break
                fh_out.write(chunk)
        os.replace(tmp, gz_path)
        os.remove(src)
        out.append(gz_path)
    return out


def _read_json_or_gz(path):
    if path.endswith(".gz"):
        with gzip.open(path, "rt", encoding="utf-8") as fh:
            return json.load(fh)
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def load_snapshots(path, *, default_source="kite-mcp", fallback_time=None, filter_symbol=None):
    """Parse broker LTP / snapshot fixture or recorded tape into normalized snapshots."""
    if path.endswith(".jsonl") or path.endswith(".jsonl.gz"):
        opener = gzip.open if path.endswith(".gz") else open
        rows = []
        with opener(path, "rt", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    rows.append(json.loads(line))
        doc = {"snapshots": rows}
    else:
        doc = _read_json_or_gz(path)

    out = []
    default_dt = parse_dt_ist(fallback_time) if fallback_time else None

    def _add_item(sym_raw, item, global_src=None, global_time=None):
        exch, sym = _split_symbol(item.get("symbol") or item.get("tradingsymbol") or sym_raw, item.get("exchange") or "NSE")
        if filter_symbol and sym != filter_symbol.upper():
            return
        price = item.get("price", item.get("last_price"))
        if price is None:
            return
        ts_raw = item.get("time") or item.get("timestamp") or item.get("exchange_timestamp") or global_time
        dt = parse_dt_ist(ts_raw) if ts_raw is not None else default_dt
        if dt is None:
            raise PaperError("snapshot for %s missing timestamp (pass --now or include time)" % sym)
        src = item.get("source") or global_src or default_source
        out.append({
            "symbol": sym,
            "exchange": exch,
            "price": float(price),
            "time": dt,
            "source": src,
            "token": item.get("instrument_token") or item.get("token"),
            "available_qty": item.get("available_qty"),
            "halted": bool(item.get("halted")),
            "frozen": bool(item.get("frozen") or item.get("circuit_freeze")),
            "lower_circuit": item.get("lower_circuit"),
            "upper_circuit": item.get("upper_circuit"),
            "volume": item.get("volume"),
        })

    if isinstance(doc, list):
        for row in doc:
            _add_item(row.get("symbol"), row)
    elif isinstance(doc, dict):
        if "snapshots" in doc or "quotes" in doc:
            gsrc = doc.get("source") or default_source
            gtime = doc.get("time") or doc.get("as_of")
            for row in (doc.get("snapshots") or doc.get("quotes") or []):
                _add_item(row.get("symbol"), row, gsrc, gtime)
        else:
            payload = doc.get("data") if isinstance(doc.get("data"), dict) else doc
            gsrc = doc.get("source") or default_source
            gtime = doc.get("time") or doc.get("as_of")
            for key, val in payload.items():
                if key in ("source", "as_of", "time", "currency") or not isinstance(val, dict):
                    continue
                _add_item(key, val, gsrc, gtime)
    out.sort(key=lambda r: (r["time"], r["symbol"]))
    return out


def _yahoo_result_to_bars(res, symbol_hint=None, default_source="yahoo", interval_min=5):
    meta = res.get("meta") or {}
    sym_raw = symbol_hint or meta.get("symbol") or "UNKNOWN"
    exch, sym = _split_symbol(sym_raw)
    ts_list = res.get("timestamp") or []
    quote = ((res.get("indicators") or {}).get("quote") or [{}])[0]
    opens = quote.get("open") or []
    highs = quote.get("high") or []
    lows = quote.get("low") or []
    closes = quote.get("close") or []
    vols = quote.get("volume") or []
    bars = []
    for i, ts in enumerate(ts_list):
        c = closes[i] if i < len(closes) else None
        if c is None:
            continue
        o = opens[i] if i < len(opens) and opens[i] is not None else c
        h = highs[i] if i < len(highs) and highs[i] is not None else max(float(o), float(c))
        l = lows[i] if i < len(lows) and lows[i] is not None else min(float(o), float(c))
        v = vols[i] if i < len(vols) and vols[i] is not None else 0
        t = parse_dt_ist(ts)
        bars.append({
            "symbol": sym,
            "exchange": exch,
            "time": t,
            "end_time": t + datetime.timedelta(minutes=interval_min),
            "o": float(o),
            "h": float(h),
            "l": float(l),
            "c": float(c),
            "v": int(v),
            "source": meta.get("source") or default_source,
            "halted": False,
            "frozen": False,
            "lower_circuit": None,
            "upper_circuit": None,
        })
    return bars


def load_bars(path, *, default_source="offline", symbol_hint=None, interval_min=5):
    """Parse Yahoo v8 chart JSON, Kite candle JSON, tape JSONL, or synthetic bar list."""
    if path.endswith(".jsonl") or path.endswith(".jsonl.gz"):
        opener = gzip.open if path.endswith(".gz") else open
        rows = []
        with opener(path, "rt", encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    rows.append(json.loads(line))
        doc = {"bars": rows}
    else:
        doc = _read_json_or_gz(path)

    bars = []
    if isinstance(doc, dict) and "chart" in doc:
        for res in (doc["chart"].get("result") or []):
            bars.extend(_yahoo_result_to_bars(res, symbol_hint=symbol_hint, default_source=default_source, interval_min=interval_min))
    elif isinstance(doc, dict) and ("candles" in doc or (isinstance(doc.get("data"), dict) and "candles" in doc["data"])):
        candles = doc.get("candles") or doc["data"]["candles"]
        exch, sym = _split_symbol(symbol_hint or doc.get("symbol") or "UNKNOWN")
        for row in candles:
            if len(row) < 5:
                continue
            t = parse_dt_ist(row[0])
            bars.append({
                "symbol": sym,
                "exchange": exch,
                "time": t,
                "end_time": t + datetime.timedelta(minutes=interval_min),
                "o": float(row[1]),
                "h": float(row[2]),
                "l": float(row[3]),
                "c": float(row[4]),
                "v": int(row[5]) if len(row) > 5 and row[5] is not None else 0,
                "source": doc.get("source") or default_source,
                "halted": False,
                "frozen": False,
                "lower_circuit": None,
                "upper_circuit": None,
            })
    else:
        raw_list = doc if isinstance(doc, list) else (doc.get("bars") or [])
        gsrc = doc.get("source") if isinstance(doc, dict) else default_source
        gsym = (doc.get("symbol") if isinstance(doc, dict) else None) or symbol_hint
        for b in raw_list:
            exch, sym = _split_symbol(b.get("symbol") or gsym or "UNKNOWN", b.get("exchange") or "NSE")
            t = parse_dt_ist(b.get("time") or b.get("start") or b.get("t"))
            c = float(b.get("c", b.get("close", 0.0)))
            o = float(b.get("o", b.get("open", c)))
            h = float(b.get("h", b.get("high", max(o, c))))
            l = float(b.get("l", b.get("low", min(o, c))))
            bars.append({
                "symbol": sym,
                "exchange": exch,
                "time": t,
                "end_time": parse_dt_ist(b["end_time"]) if b.get("end_time") else (t + datetime.timedelta(minutes=interval_min)),
                "o": o,
                "h": h,
                "l": l,
                "c": c,
                "v": int(b.get("v", b.get("volume", 0)) or 0),
                "available_qty": b.get("available_qty"),
                "source": b.get("source") or gsrc or default_source,
                "halted": bool(b.get("halted")),
                "frozen": bool(b.get("frozen") or b.get("circuit_freeze")),
                "lower_circuit": b.get("lower_circuit"),
                "upper_circuit": b.get("upper_circuit"),
            })
    bars.sort(key=lambda b: (b["time"], b["symbol"]))
    return bars


def _is_circuit_frozen(tick_obj):
    if tick_obj.get("halted") or tick_obj.get("frozen"):
        return True
    if "h" in tick_obj and "l" in tick_obj:
        lo, hi = tick_obj.get("lower_circuit"), tick_obj.get("upper_circuit")
        if lo is not None and tick_obj["l"] <= float(lo) and math.isclose(tick_obj["h"], tick_obj["l"]):
            return True
        if hi is not None and tick_obj["h"] >= float(hi) and math.isclose(tick_obj["h"], tick_obj["l"]):
            return True
    elif tick_obj.get("price") is not None:
        p = float(tick_obj["price"])
        lo, hi = tick_obj.get("lower_circuit"), tick_obj.get("upper_circuit")
        if lo is not None and p <= float(lo) and tick_obj.get("circuit_locked"):
            return True
        if hi is not None and p >= float(hi) and tick_obj.get("circuit_locked"):
            return True
    return False


def _order_fill_from_snapshot(order, snap, model):
    dec_dt = parse_dt_ist(order["decision_time"])
    latency = datetime.timedelta(seconds=float(model.get("latency_seconds", 2)))
    if snap["time"] < dec_dt + latency:
        return None
    if _is_circuit_frozen(snap):
        return {"action": "frozen", "reason": "circuit freeze or halt blocks entry fill"}

    cancel_at = order.get("cancel_at")
    if cancel_at and snap["time"] >= parse_dt_ist(cancel_at):
        return {"action": "cancel", "reason": "cancel time reached before fill"}

    otype = str(order.get("order_type") or "MARKET").upper()
    ref = float(snap["price"])
    t = tick_size(ref, day=snap["time"].date())
    if otype == "LIMIT":
        lim = float(order["limit_price"])
        through = bool(model.get("limit_must_trade_through", True))
        if through and not (ref < lim):
            return None
        if not through and not (ref <= lim):
            return None
        fill_price = min(lim, ref) if ref < lim else lim
        slip_ticks = 0
    else:
        slip_ticks = int(model.get("entry_slippage_ticks", 1))
        fill_price = round_to_tick(ref + slip_ticks * t, "up", tick=t)

    rem = int(order["remaining_qty"])
    avail = snap.get("available_qty")
    fill_qty = min(rem, int(avail)) if avail is not None else rem
    if fill_qty <= 0:
        return None
    return {
        "action": "fill",
        "qty": fill_qty,
        "price": round(fill_price, 2),
        "reference_price": ref,
        "reference_time": ist_iso(snap["time"]),
        "slippage_ticks": slip_ticks,
        "latency_seconds": float(model.get("latency_seconds", 2)),
        "time": snap["time"],
    }


def _order_fill_from_bar(order, bar, model):
    dec_dt = parse_dt_ist(order["decision_time"])
    # Never look back at a bar that started before the decision time.
    if bar["time"] < dec_dt:
        return None
    if _is_circuit_frozen(bar):
        return {"action": "frozen", "reason": "circuit freeze or halt blocks entry fill"}

    cancel_at = order.get("cancel_at")
    if cancel_at and bar["time"] >= parse_dt_ist(cancel_at):
        return {"action": "cancel", "reason": "cancel time reached before fill"}

    otype = str(order.get("order_type") or "MARKET").upper()
    ref = float(bar["o"])
    t = tick_size(ref, day=bar["time"].date())
    if otype == "LIMIT":
        lim = float(order["limit_price"])
        through = bool(model.get("limit_must_trade_through", True))
        if through and not (bar["l"] < lim):
            return None
        if not through and not (bar["l"] <= lim):
            return None
        fill_price = round_to_tick(min(lim, bar["o"]) if bar["o"] < lim else lim, "nearest", tick=t)
        slip_ticks = 0
    else:
        slip_ticks = int(model.get("entry_slippage_ticks", 1))
        fill_price = round_to_tick(ref + slip_ticks * t, "up", tick=t)

    rem = int(order["remaining_qty"])
    avail = bar.get("available_qty")
    if avail is not None:
        cap = int(avail)
    elif model.get("partial_fills_enabled") and bar.get("v", 0) > 0:
        share = float(model.get("max_bar_volume_share", 0.1))
        cap = max(1, int(bar["v"] * share))
    else:
        cap = rem
    fill_qty = min(rem, cap)
    if fill_qty <= 0:
        return None
    return {
        "action": "fill",
        "qty": fill_qty,
        "price": round(fill_price, 2),
        "reference_price": ref,
        "reference_time": ist_iso(bar["time"]),
        "slippage_ticks": slip_ticks,
        "latency_seconds": float(model.get("latency_seconds", 2)),
        "time": bar["time"],
    }


def _flat_by_dt(pos, day_date):
    rules = session_rules(pos.get("cas"), day_date)
    fb_str, _ = resolve_flat_by(pos.get("flat_by") or "auto", rules)
    hh, mm = [int(x) for x in fb_str.split(":")]
    return datetime.datetime.combine(day_date, datetime.time(hh, mm), tzinfo=IST)


def _position_exit_from_snapshot(pos, snap, model):
    entry_dt = parse_dt_ist(pos["entry_time"])
    if snap["time"] <= entry_dt:
        return None
    if _is_circuit_frozen(snap):
        return {"action": "stuck", "reason": "circuit freeze or halt prevented exit"}

    ref = float(snap["price"])
    t = tick_size(ref, day=snap["time"].date())
    slip_ticks = int(model.get("exit_slippage_ticks", 1))
    fb_dt = _flat_by_dt(pos, snap["time"].date())
    stop = float(pos["stop"]) if pos.get("stop") is not None else None
    target = float(pos["target"]) if pos.get("target") is not None else None
    through = bool(model.get("limit_must_trade_through", True))

    if stop is not None and ref <= stop:
        base = ref if ref < stop else stop
        reason = "gap_stop" if ref < stop else "stop"
        ex_price = round_to_tick(max(t, base - slip_ticks * t), "down", tick=t)
        return {"action": "exit", "price": ex_price, "reference_price": ref, "slippage_ticks": slip_ticks, "exit_reason": reason, "time": snap["time"]}

    if target is not None and ((ref > target) if through else (ref >= target)):
        return {"action": "exit", "price": round(target, 2), "reference_price": ref, "slippage_ticks": 0, "exit_reason": "target", "time": snap["time"]}

    if snap["time"] >= fb_dt:
        ex_price = round_to_tick(max(t, ref - slip_ticks * t), "down", tick=t)
        return {"action": "exit", "price": ex_price, "reference_price": ref, "slippage_ticks": slip_ticks, "exit_reason": "flat_by", "time": snap["time"]}
    return None


def _position_exit_from_bar(pos, bar, model):
    entry_dt = parse_dt_ist(pos["entry_time"])
    if bar["time"] <= entry_dt:
        return None
    if _is_circuit_frozen(bar):
        return {"action": "stuck", "reason": "circuit freeze or halt prevented exit"}

    t = tick_size(float(bar["o"]), day=bar["time"].date())
    slip_ticks = int(model.get("exit_slippage_ticks", 1))
    fb_dt = _flat_by_dt(pos, bar["time"].date())
    stop = float(pos["stop"]) if pos.get("stop") is not None else None
    target = float(pos["target"]) if pos.get("target") is not None else None
    through = bool(model.get("limit_must_trade_through", True))

    if bar["time"] >= fb_dt:
        ref = float(bar["o"])
        ex_price = round_to_tick(max(t, ref - slip_ticks * t), "down", tick=t)
        return {"action": "exit", "price": ex_price, "reference_price": ref, "slippage_ticks": slip_ticks, "exit_reason": "flat_by", "time": bar["time"]}

    stop_hit = stop is not None and bar["l"] <= stop
    target_hit = target is not None and ((bar["h"] > target) if through else (bar["h"] >= target))
    if stop_hit and target_hit and bool(model.get("stop_first_on_ambiguous_bar", True)):
        target_hit = False

    if stop_hit:
        gapped = bar["o"] < stop
        base = float(bar["o"]) if gapped else stop
        reason = "gap_stop" if gapped else "stop"
        ex_price = round_to_tick(max(t, base - slip_ticks * t), "down", tick=t)
        return {"action": "exit", "price": ex_price, "reference_price": float(bar["o"]), "slippage_ticks": slip_ticks, "exit_reason": reason, "time": bar["time"]}

    if target_hit:
        return {"action": "exit", "price": round(target, 2), "reference_price": target, "slippage_ticks": 0, "exit_reason": "target", "time": bar["time"]}

    return None


def submit_orders(orders_path, *, working_dir=None, risk_path=None, config_path=None,
                  now_utc=None, source="paper", signal_only=False, skip_reason=None):
    """Submit validated orders into trader-in/paper/ledger.jsonl (never places live orders)."""
    paths = resolve_paper_paths(working_dir)
    if os.path.exists(paths["stop_file"]):
        raise PaperError("kill switch active (STOP file present): all new paper entries blocked; exits continue")

    now_utc = now_utc or datetime.datetime.now(datetime.timezone.utc)
    now_ist = to_aware_ist(now_utc)
    day = now_ist.date()
    starting_cash, cfg = _starting_cash(config_path or paths["config"])
    model = load_fill_model(day=day, path=paths["paper_cfg"].get("fill_model"))

    doc = _read_json_optional(orders_path or paths["orders"])
    if not doc:
        raise PaperError("no orders file at %s" % (orders_path or paths["orders"]))
    orders = doc.get("orders") or []
    risk_doc = _read_json_optional(risk_path or paths["risk"])
    risk_by_fp = {}
    if isinstance(risk_doc, dict):
        for r in (risk_doc.get("results") or []):
            fp = r.get("fingerprint")
            if fp:
                risk_by_fp[fp] = r

    rv = rule_versions(day)
    rv["fill_model"] = model["version"]
    indicative = _source_is_indicative(source)

    recorded = []
    for idx, ord_item in enumerate(orders):
        plan = ord_item.get("plan") or {}
        sym = ord_item.get("tradingsymbol") or ord_item.get("symbol") or plan.get("symbol")
        exch = ord_item.get("exchange") or plan.get("exchange") or "NSE"
        fp = ord_item.get("fingerprint") or order_fingerprint(ord_item)
        iid = ord_item.get("intent_id") or make_intent_id(day.isoformat(), idx + 1, fp)
        dec_ts = ord_item.get("decision_time") or doc.get("created_at") or doc.get("as_of") or ist_iso(now_ist)
        dec_iso = ist_iso(parse_dt_ist(dec_ts))
        qty = int(ord_item.get("quantity") or ord_item.get("qty") or 0)
        sig_ev = {
            "event_id": "%s:signal" % iid,
            "event_type": "signal",
            "timestamp": dec_iso,
            "order_id": iid,
            "intent_id": iid,
            "symbol": sym,
            "exchange": exch,
            "side": ord_item.get("transaction_type", "BUY"),
            "qty": qty,
            "price": plan.get("entry") or ord_item.get("price"),
            "reference_price": plan.get("entry") or ord_item.get("price"),
            "reference_time": plan.get("entry_time") or dec_iso,
            "slippage_ticks": 0,
            "source": source,
            "indicative": indicative,
            "setup": plan.get("setup"),
            "stop": plan.get("stop"),
            "target": plan.get("target"),
            "why": ord_item.get("why"),
            "skip_reason": skip_reason,
            "taken": "no" if (signal_only or skip_reason) else "yes",
            "rule_versions": rv,
            "fill_model_version": model["version"],
            "regime": ord_item.get("regime") or plan.get("regime"),
            "stock_quality": ord_item.get("stock_quality") or plan.get("stock_quality"),
        }
        append_ledger_event(paths["ledger"], sig_ev)

        r_entry = risk_by_fp.get(fp)
        r_verdict = (r_entry.get("verdict") if r_entry else ("PASS" if not skip_reason else "BLOCK")).upper()
        r_reason = "; ".join(r_entry.get("reasons") or []) if r_entry else (skip_reason or "passed")
        risk_ev = {
            "event_id": "%s:risk:%s" % (iid, r_verdict.lower()),
            "event_type": "risk_decision",
            "timestamp": ist_iso(now_ist),
            "order_id": iid,
            "intent_id": iid,
            "symbol": sym,
            "exchange": exch,
            "verdict": r_verdict,
            "reason": r_reason,
            "source": source,
            "indicative": indicative,
            "rule_versions": rv,
        }
        append_ledger_event(paths["ledger"], risk_ev)

        if r_verdict != "PASS" or signal_only or skip_reason:
            recorded.append({"intent_id": iid, "symbol": sym, "status": "skipped", "reason": r_reason})
            continue

        order_ev = {
            "event_id": "%s:intent" % iid,
            "event_type": "order_intent",
            "timestamp": ist_iso(now_ist),
            "decision_time": dec_iso,
            "order_id": iid,
            "intent_id": iid,
            "fingerprint": fp,
            "symbol": sym,
            "exchange": exch,
            "side": ord_item.get("transaction_type", "BUY"),
            "qty": qty,
            "order_type": ord_item.get("order_type", "MARKET"),
            "limit_price": ord_item.get("price") if ord_item.get("order_type") == "LIMIT" else None,
            "cancel_at": ord_item.get("cancel_at"),
            "price": None,
            "reference_price": plan.get("entry"),
            "stop": plan.get("stop"),
            "target": plan.get("target"),
            "flat_by": plan.get("flat_by") or cfg.get("flat_by") or "auto",
            "product": ord_item.get("product") or cfg.get("product") or "MIS",
            "cas": plan.get("cas"),
            "setup": plan.get("setup"),
            "why": ord_item.get("why"),
            "source": source,
            "indicative": indicative,
            "rule_versions": rv,
            "fill_model_version": model["version"],
            "regime": ord_item.get("regime") or plan.get("regime"),
            "stock_quality": ord_item.get("stock_quality") or plan.get("stock_quality"),
            "confidence": ord_item.get("confidence"),
        }
        created, _ = append_ledger_event(paths["ledger"], order_ev)
        if created:
            ack_ev = {
                "event_id": "%s:ack" % iid,
                "event_type": "acknowledgement",
                "timestamp": ist_iso(now_ist),
                "order_id": iid,
                "intent_id": iid,
                "symbol": sym,
                "exchange": exch,
                "side": order_ev["side"],
                "qty": qty,
                "source": source,
                "indicative": indicative,
                "rule_versions": rv,
            }
            append_ledger_event(paths["ledger"], ack_ev)
        recorded.append({"intent_id": iid, "symbol": sym, "status": "acknowledged" if created else "duplicate_ignored"})

    portfolio, disc = reconcile_portfolio(paths["ledger"], paths["portfolio"], starting_cash=starting_cash)
    return {
        "lane": "paper",
        "executable": False,
        "indicative": indicative,
        "submitted": recorded,
        "portfolio": portfolio,
        "reconciled_discrepancy": disc,
        "rule_versions": rv,
    }


def tick_market(*, working_dir=None, ltp_path=None, bars_path=None, snapshots=None, bars=None,
                source=None, now_utc=None, symbol=None, fillmodel_path=None, record_tape=None,
                allow_entries=True, replay_batch=None):
    """Advance paper engine against snapshots or OHLC bars (never uses plan price fallback)."""
    paths = resolve_paper_paths(working_dir)
    explicit_now = now_utc is not None
    now_utc = now_utc or datetime.datetime.now(datetime.timezone.utc)
    now_ist = to_aware_ist(now_utc)
    starting_cash, _ = _starting_cash(paths["config"])
    use_tape = paths["paper_cfg"].get("record_tape", True) if record_tape is None else bool(record_tape)
    src_name = source or paths["paper_cfg"].get("price_feed") or "kite-mcp"

    items = []
    is_bars = False
    if snapshots is not None:
        items = list(snapshots)
    elif bars is not None:
        items = list(bars)
        is_bars = True
    elif ltp_path:
        items = load_snapshots(ltp_path, default_source=src_name, fallback_time=now_ist, filter_symbol=symbol)
    elif bars_path:
        items = load_bars(bars_path, default_source=src_name, symbol_hint=symbol)
        is_bars = True
    else:
        raise PaperError("tick requires --ltp or --bars")

    if explicit_now:
        items = [it for it in items if ((it.get("end_time") or it["time"]) if replay_batch else it["time"]) <= now_ist]

    if use_tape and items:
        by_sym = {}
        for it in items:
            by_sym.setdefault((it["exchange"], it["symbol"]), []).append(it)
        for (exch, sym), sym_rows in by_sym.items():
            _record_tape(paths["tape_dir"], sym, exch, "bars" if is_bars else "snapshots", sym_rows)

    ledger_path = paths["ledger"]

    def refresh():
        return reconcile_portfolio(ledger_path, paths["portfolio"], starting_cash=starting_cash)[0]

    if replay_batch:
        # Commit fills and the tape checkpoint in one write. A retry can then
        # skip the entire slice, including quotes already used for partial fills.
        with locked_file(ledger_path):
            ledger = read_ledger(ledger_path)
            marker = "replay-tape:" + replay_batch
            if any(event.get("event_id") == marker for event in ledger):
                events_added = []
            else:
                events_added = _apply_market_items(
                    items, is_bars, paths, now_ist, src_name, fillmodel_path, allow_entries,
                    lambda event: _stage_ledger_event(ledger, event),
                    lambda: _portfolio_from_events(ledger, starting_cash),
                )
                _stage_ledger_event(ledger, {"event_id": marker, "event_type": "replay_checkpoint", "timestamp": now_ist.isoformat()})
                atomic_write_text(ledger_path, "".join(json.dumps(event, ensure_ascii=False) + "\n" for event in ledger))
                atomic_write_json(paths["portfolio"], _portfolio_from_events(ledger, starting_cash))
            portfolio, disc = reconcile_portfolio(ledger_path, paths["portfolio"], starting_cash=starting_cash)
    else:
        events_added = _apply_market_items(items, is_bars, paths, now_ist, src_name, fillmodel_path, allow_entries,
                                           lambda event: append_ledger_event(ledger_path, event), refresh)
        portfolio, disc = reconcile_portfolio(ledger_path, paths["portfolio"], starting_cash=starting_cash)
    return {
        "lane": "paper",
        "executable": False,
        "source": src_name,
        "indicative": _source_is_indicative(src_name),
        "events_added": events_added,
        "portfolio": portfolio,
        "discrepancy": disc,
    }


def _apply_market_items(items, is_bars, paths, now_ist, src_name, fillmodel_path, allow_entries, append, refresh):
    portfolio = refresh()
    events_added = []

    for item in items:
        before_events = len(events_added)
        sym = item["symbol"]
        exch = item["exchange"]
        t_dt = item["time"]
        item_src = item.get("source") or src_name
        indicative = _source_is_indicative(item_src)
        model = load_fill_model(day=t_dt.date(), path=fillmodel_path or paths["paper_cfg"].get("fill_model"))
        rv = rule_versions(t_dt.date())
        rv["fill_model"] = model["version"]

        # Preflight check on entries when ticking live-like snapshots
        q_age = max(0, int((now_ist - t_dt).total_seconds())) if not is_bars else 0
        pf = run_preflight(
            symbol=sym,
            kind="entry",
            now_utc=t_dt.astimezone(datetime.timezone.utc).replace(tzinfo=None),
            quote_time=t_dt.astimezone(datetime.timezone.utc).replace(tzinfo=None),
            quote_source="broker" if "kite" in item_src or "broker" in item_src else item_src,
            max_quote_age_s=90,
        ) if not is_bars else {"verdict": "PASS", "reasons": []}

        # 1. Evaluate open positions (exits NEVER blocked by preflight or STOP)
        open_positions = [p for p in portfolio["positions"] if p["symbol"] == sym and p["exchange"] == exch and not p.get("stuck")]
        for pos in open_positions:
            res = _position_exit_from_bar(pos, item, model) if is_bars else _position_exit_from_snapshot(pos, item, model)
            if not res:
                continue
            if res["action"] == "stuck":
                ev = {
                    "event_id": "%s:stuck:%s" % (pos.get("intent_id") or pos["key"], ist_iso(t_dt)),
                    "event_type": "position",
                    "position_key": pos["key"],
                    "timestamp": ist_iso(t_dt),
                    "symbol": sym,
                    "exchange": exch,
                    "product": pos["product"],
                    "stuck": True,
                    "reason": res["reason"],
                    "source": item_src,
                    "indicative": indicative,
                    "rule_versions": rv,
                }
                created, saved = append(ev)
                if created:
                    events_added.append(saved)
            elif res["action"] == "exit":
                qty = int(pos["qty"])
                ex_price = float(res["price"])
                buy_val = round(float(pos["cost_basis"]), 2)
                sell_val = round(qty * ex_price, 2)
                sq = res["exit_reason"] == "auto_square_off"
                c_tot = _compute_charges_safe(buy_val, sell_val, product=pos["product"], exchange=exch, day=t_dt.date(), square_off=sq)
                fid = "%s:exit:%s:%d" % (pos.get("intent_id") or pos["key"], ist_iso(res["time"]), qty)
                ch_ev = {
                    "event_id": fid + ":charges",
                    "event_type": "charges",
                    "timestamp": ist_iso(res["time"]),
                    "order_id": pos.get("intent_id"),
                    "intent_id": pos.get("intent_id"),
                    "symbol": sym,
                    "exchange": exch,
                    "product": pos["product"],
                    "charges": c_tot,
                    "source": item_src,
                    "indicative": indicative,
                    "rule_versions": rv,
                }
                append(ch_ev)
                ex_ev = {
                    "event_id": fid,
                    "fill_id": fid,
                    "event_type": "exit",
                    "timestamp": ist_iso(res["time"]),
                    "order_id": pos.get("intent_id"),
                    "intent_id": pos.get("intent_id"),
                    "symbol": sym,
                    "exchange": exch,
                    "side": "SELL",
                    "product": pos["product"],
                    "qty": qty,
                    "price": ex_price,
                    "reference_price": res["reference_price"],
                    "slippage_ticks": res["slippage_ticks"],
                    "exit_reason": res["exit_reason"],
                    "source": item_src,
                    "quote_age_seconds": q_age,
                    "indicative": indicative,
                    "rule_versions": rv,
                    "fill_model_version": model["version"],
                }
                created, saved = append(ex_ev)
                if created:
                    events_added.append(saved)

        # 2. Evaluate pending entry orders (skip on STOP or blocking preflight when snapshot-based)
        pending = [o for o in portfolio["pending_orders"] if o["symbol"] == sym and o["exchange"] == exch and o["remaining_qty"] > 0]
        for ord_item in pending:
            if not allow_entries or os.path.exists(paths["stop_file"]):
                continue
            res = _order_fill_from_bar(ord_item, item, model) if is_bars else _order_fill_from_snapshot(ord_item, item, model)
            if not res:
                continue
            if res["action"] == "frozen":
                ev = {
                    "event_id": "%s:frozen:%s" % (ord_item["intent_id"], ist_iso(t_dt)),
                    "event_type": "position",
                    "timestamp": ist_iso(t_dt),
                    "order_id": ord_item["intent_id"],
                    "intent_id": ord_item["intent_id"],
                    "symbol": sym,
                    "exchange": exch,
                    "stuck": True,
                    "reason": res["reason"],
                    "source": item_src,
                    "indicative": indicative,
                    "rule_versions": rv,
                }
                created, saved = append(ev)
                if created:
                    events_added.append(saved)
            elif res["action"] == "cancel":
                ev = {
                    "event_id": "%s:cancel" % ord_item["intent_id"],
                    "event_type": "cancel",
                    "timestamp": ist_iso(t_dt),
                    "order_id": ord_item["intent_id"],
                    "intent_id": ord_item["intent_id"],
                    "symbol": sym,
                    "exchange": exch,
                    "reason": res["reason"],
                    "source": item_src,
                    "indicative": indicative,
                    "rule_versions": rv,
                }
                created, saved = append(ev)
                if created:
                    events_added.append(saved)
            elif res["action"] == "fill":
                # Do not fill entry on stale/closed-auction preflight failure during live snapshot loop
                if pf["verdict"] != "PASS" and not is_bars and any("closing auction" in r or "stale" in r for r in pf["reasons"]):
                    continue
                fid = "%s:fill:%s:%d" % (ord_item["intent_id"], ist_iso(res["time"]), res["qty"])
                fill_ev = {
                    "event_id": fid,
                    "fill_id": fid,
                    "event_type": "fill",
                    "timestamp": ist_iso(res["time"]),
                    "order_id": ord_item["intent_id"],
                    "intent_id": ord_item["intent_id"],
                    "symbol": sym,
                    "exchange": exch,
                    "side": ord_item["side"],
                    "product": ord_item["product"],
                    "qty": res["qty"],
                    "price": res["price"],
                    "reference_price": res["reference_price"],
                    "reference_time": res["reference_time"],
                    "slippage_ticks": res["slippage_ticks"],
                    "latency_seconds": res["latency_seconds"],
                    "stop": ord_item.get("stop"),
                    "target": ord_item.get("target"),
                    "flat_by": ord_item.get("flat_by"),
                    "cas": ord_item.get("cas"),
                    "setup": ord_item.get("setup"),
                    "why": ord_item.get("why"),
                    "source": item_src,
                    "quote_age_seconds": q_age,
                    "indicative": indicative,
                    "rule_versions": rv,
                    "fill_model_version": model["version"],
                }
                created, saved = append(fill_ev)
                if created:
                    events_added.append(saved)

        if len(events_added) > before_events:
            portfolio = refresh()
    return events_added


def _fetch_yahoo_snapshot(symbol, exchange="NSE", timeout=15):
    suffix = ".BO" if exchange == "BSE" else ".NS"
    url = "https://query1.finance.yahoo.com/v8/finance/chart/%s%s?range=1d&interval=1m" % (symbol, suffix)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.load(resp)
    bars = _yahoo_result_to_bars(data["chart"]["result"][0], symbol_hint="%s:%s" % (exchange, symbol), default_source="yahoo", interval_min=1)
    if not bars:
        raise PaperError("no Yahoo data returned for %s" % symbol)
    b = bars[-1]
    return {
        "symbol": b["symbol"],
        "exchange": b["exchange"],
        "price": b["c"],
        "time": b["time"],
        "source": "yahoo",
        "token": None,
        "available_qty": None,
        "halted": False,
        "frozen": False,
        "lower_circuit": None,
        "upper_circuit": None,
        "volume": b["v"],
    }


def run_feed_loop(*, working_dir=None, source="yahoo", every_s=30, symbols=(), offline_path=None,
                  max_polls=1, now_utc=None, scheduled=False, source_registry=None, _sleep_fn=None):
    """Run periodic feed polling (`yahoo` indicative, `kite-files`, or `offline` fixture)."""
    paths = resolve_paper_paths(working_dir)
    min_poll = float(paths["paper_cfg"].get("poll_seconds", 30))
    if source == "yahoo" and float(every_s) < max(30.0, min_poll):
        raise PaperError("poll interval %ss is faster than configured minimum %ss for yahoo" % (every_s, max(30, int(min_poll))))

    if scheduled:
        src_id = "offline_fixture" if offline_path else ("yahoo_chart" if source == "yahoo" else "broker_mcp")
        try:
            check_source_permission(src_id, mode="scheduled", registry_path=source_registry)
        except SourcePermissionError as exc:
            raise PaperError(str(exc)) from exc

    sleep_fn = _sleep_fn or time.sleep
    outputs = []
    for i in range(max(1, int(max_polls))):
        if offline_path:
            if offline_path.endswith(".json.gz") or "bars" in offline_path:
                out = tick_market(working_dir=working_dir, bars_path=offline_path, source=source, now_utc=now_utc)
            else:
                out = tick_market(working_dir=working_dir, ltp_path=offline_path, source=source, now_utc=now_utc)
        elif source == "yahoo":
            snaps = [_fetch_yahoo_snapshot(*_split_symbol(sym)) for sym in symbols]
            out = tick_market(working_dir=working_dir, snapshots=snaps, source="yahoo", now_utc=now_utc)
        else:
            raise PaperError("source %s in standalone run requires --offline or --ltp files" % source)
        outputs.append(out)
        if i + 1 < int(max_polls):
            sleep_fn(float(every_s))
    return outputs


def _preserve_manual_rows(journal_path):
    if not os.path.exists(journal_path):
        return {}
    saved = {}
    with open(journal_path, encoding="utf-8-sig", newline="") as fh:
        for row in csv.DictReader(fh):
            key = (row.get("date", ""), row.get("symbol", ""), row.get("signal_time", ""))
            saved[key] = {col: row.get(col, "") for col in MANUAL_JOURNAL_COLUMNS if row.get(col, "")}
    return saved


def sync_journal(ledger_path, journal_path, *, starting_cash=DEFAULT_BUDGET):
    """Regenerate trader-in/journal.csv from paper ledger while preserving manual annotations."""
    portfolio = rebuild_portfolio(ledger_path, starting_cash=starting_cash)
    manual = _preserve_manual_rows(journal_path)
    rows = []
    for sig in portfolio["signals"]:
        key = (sig.get("date", ""), sig.get("symbol", ""), sig.get("signal_time", ""))
        preserved = manual.get(key, {})
        row = {
            "date": sig.get("date", ""),
            "symbol": sig.get("symbol", ""),
            "setup": sig.get("setup", ""),
            "signal_time": sig.get("signal_time", ""),
            "entry_plan": sig.get("entry_plan", ""),
            "entry_fill": sig.get("entry_fill", ""),
            "stop": sig.get("stop", ""),
            "target": sig.get("target", ""),
            "qty": sig.get("qty", ""),
            "exit_time": sig.get("exit_time", ""),
            "exit_price": sig.get("exit_price", ""),
            "exit_reason": sig.get("exit_reason") or sig.get("skip_reason") or "",
            "gross_inr": sig.get("gross_inr", ""),
            "charges_inr": sig.get("charges_inr", ""),
            "net_inr": sig.get("net_inr", ""),
            "r_multiple": sig.get("r_multiple", ""),
            "tm_net_avg_r": sig.get("tm_net_avg_r", ""),
            "nifty_trend": sig.get("nifty_trend", ""),
            "vix": sig.get("vix", ""),
            "taken": sig.get("taken", ""),
            "why": preserved.get("why") or sig.get("why") or "",
            "lesson": preserved.get("lesson", ""),
            "signal_source": "%s (indicative)" % sig.get("signal_source") if sig.get("indicative") and "indicative" not in str(sig.get("signal_source", "")) else sig.get("signal_source", ""),
            "late": sig.get("late", "no"),
            "rule_adherence": preserved.get("rule_adherence", ""),
            "override": preserved.get("override", ""),
            "urge": preserved.get("urge", ""),
            "regime": json.dumps(sig["regime"], ensure_ascii=False) if sig.get("regime") else "",
            "stock_quality": json.dumps(sig["stock_quality"], ensure_ascii=False) if sig.get("stock_quality") else "",
        }
        rows.append(row)

    os.makedirs(os.path.dirname(os.path.abspath(journal_path)), exist_ok=True)
    import io
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=JOURNAL_COLUMNS)
    writer.writeheader()
    for r in rows:
        writer.writerow(r)
    atomic_write_text(journal_path, buf.getvalue())
    return rows


def generate_day_report(day_str, *, working_dir=None, write=False, out_path=None):
    """Build daily paper markdown report covering Data, Signals, Trades, Day, and Incidents."""
    paths = resolve_paper_paths(working_dir)
    starting_cash, _ = _starting_cash(paths["config"])
    p = rebuild_portfolio(paths["ledger"], starting_cash=starting_cash)
    day_sigs = [s for s in p["signals"] if s.get("date") == day_str]
    day_trades = [t for t in p["closed_trades"] if (t.get("exit_time") or "")[:10] == day_str or t.get("date") == day_str]
    taken = [s for s in day_sigs if s.get("taken") == "yes"]
    skipped = [s for s in day_sigs if s.get("taken") != "yes"]
    blocked = [s for s in skipped if s.get("risk_blocked")]
    gross = round(sum(t["gross_inr"] for t in day_trades), 2)
    ch = round(sum(t["charges_inr"] for t in day_trades), 2)
    net = round(sum(t["net_inr"] for t in day_trades), 2)
    indicative = any(t.get("indicative") for t in day_trades) or any(s.get("indicative") for s in day_sigs) or any(_source_is_indicative(s) for s in p["data_health"]["sources"])
    src_label = ", ".join(p["data_health"]["sources"]) or "none"
    if indicative and "indicative" not in src_label.lower():
        src_label += " (indicative)"

    lines = [
        "# Paper Trading Daily Report - %s" % day_str,
        "",
        "Mode: `paper` (`executable: false`)",
        "Rule versions: %s" % json.dumps(rule_versions(datetime.date.fromisoformat(day_str))),
        "",
        "## Data",
        "- Sources: %s" % src_label,
        "- Max quote age (s): %s" % (p["data_health"]["max_quote_age_s"] if p["data_health"]["max_quote_age_s"] is not None else "n/a"),
        "- Tape gaps / stale events: %d / %d" % (p["data_health"]["gaps"], p["data_health"]["stale_events"]),
        "",
        "## Signals",
        "- Generated: %d | Taken: %d | Skipped: %d | Blocked by risk: %d" % (len(day_sigs), len(taken), len(skipped), len(blocked)),
    ]
    for s in skipped:
        lines.append("- Skipped `%s`: %s" % (s.get("symbol"), s.get("skip_reason") or "no reason"))
    lines.extend(["", "## Trades"])
    if not day_trades:
        lines.append("- None closed.")
    for t in day_trades:
        tag = " [indicative]" if t.get("indicative") else ""
        lines.append(
            "- `%s`%s: entry %.2f (%s), exit %.2f (%s, %s), slip in/out %s/%s ticks, gross Rs %.2f, charges Rs %.2f, net Rs %.2f, R=%s"
            % (
                t["symbol"], tag, t["entry_price"], t.get("entry_time"),
                t["exit_price"], t.get("exit_time"), t.get("exit_reason"),
                t.get("entry_slippage_ticks", 0), t.get("exit_slippage_ticks", 0),
                t["gross_inr"], t["charges_inr"], t["net_inr"], t.get("r_multiple"),
            )
        )
    lines.extend([
        "",
        "## Day",
        "- Gross P&L: Rs %.2f | Charges: Rs %.2f | Net P&L: Rs %.2f" % (gross, ch, net),
        "- Max intraday drawdown: Rs %.2f | Peak open risk: Rs %.2f" % (p["max_intraday_drawdown_inr"], p["peak_open_risk_inr"]),
        "- Ending cash: Rs %.2f" % p["cash"],
        "",
        "## Incidents",
    ])
    day_inc = [inc for inc in p["incidents"] if (inc.get("timestamp") or "")[:10] == day_str]
    if not day_inc:
        lines.append("- None.")
    else:
        for inc in day_inc:
            lines.append("- %s (%s): %s" % (inc.get("kind"), inc.get("symbol") or "-", inc.get("detail")))
    lines.append("")
    lines.append("Education and tooling, not financial advice.")
    text = "\n".join(lines) + "\n"
    if write or out_path:
        dest = out_path or os.path.join(paths["reports_dir"], "%s.md" % day_str)
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        atomic_write_text(dest, text)
    sync_journal(paths["ledger"], paths["journal"], starting_cash=starting_cash)
    return text


def confidence_tier_stats(portfolio, *, start_date=None):
    """Compare predictions against net R for fully closed, attributable paper orders."""
    open_intents = {row.get("intent_id") for row in portfolio["positions"] + portfolio["pending_orders"]}
    by_intent = {}
    for trade in portfolio["closed_trades"]:
        iid = trade.get("intent_id")
        if iid and iid not in open_intents:
            by_intent.setdefault(iid, []).append(trade)

    results = {tier: [] for tier in ("high", "medium", "low")}
    for parts in by_intent.values():
        confidence = parts[0].get("confidence")
        if not isinstance(confidence, dict) or any(part.get("confidence") != confidence for part in parts):
            continue
        tier, prediction = confidence.get("tier"), confidence.get("expected_net_r")
        if not isinstance(tier, str) or tier not in results or type(prediction) not in (int, float) or not math.isfinite(prediction):
            continue
        if start_date and max(part["exit_time"][:10] for part in parts) < start_date:
            continue
        risk = sum(part["risk_inr"] for part in parts)
        if risk > 0:
            realized = sum(part["net_inr"] for part in parts) / risk
            results[tier].append((prediction, realized))

    return {
        tier: {"trades": len(items),
               "predicted_avg_r": round(sum(pair[0] for pair in items) / len(items), 4) if items else None,
               "avg_r": round(sum(pair[1] for pair in items) / len(items), 4) if items else None}
        for tier, items in results.items()
    }


def generate_week_report(end_day_str, *, working_dir=None, write=False, out_path=None):
    """Build weekly paper markdown report with per-setup metrics and cumulative equity curve."""
    paths = resolve_paper_paths(working_dir)
    starting_cash, _ = _starting_cash(paths["config"])
    end_d = datetime.date.fromisoformat(end_day_str)
    start_d = end_d - datetime.timedelta(days=6)
    events = [row for row in read_ledger(paths["ledger"]) if (row.get("timestamp") or "")[:10] <= end_day_str]
    p = _portfolio_from_events(events, starting_cash)
    trades = [
        t for t in p["closed_trades"]
        if start_d.isoformat() <= (t.get("exit_time") or t.get("date") or "")[:10] <= end_d.isoformat()
    ]
    by_setup = {}
    for t in trades:
        by_setup.setdefault(t.get("setup") or "unknown", []).append(t)

    lines = [
        "# Paper Trading Weekly Report - %s to %s" % (start_d.isoformat(), end_d.isoformat()),
        "",
        "## Per-setup metrics",
    ]
    if not by_setup:
        lines.append("- No closed trades this week.")
    for setup, items in sorted(by_setup.items()):
        nets = [t["net_inr"] for t in items]
        rs = [t["r_multiple"] for t in items if t.get("r_multiple") is not None]
        wins = [n for n in nets if n > 0]
        losses = [abs(n) for n in nets if n < 0]
        pf = round(sum(wins) / sum(losses), 2) if losses else ("inf" if wins else 0.0)
        avg_r = round(sum(rs) / len(rs), 3) if rs else 0.0
        lines.append(
            "- `%s`: trades=%d, win_rate=%.1f%%, net=Rs %.2f, avg_R=%s, profit_factor=%s"
            % (setup, len(items), 100.0 * len(wins) / len(items), sum(nets), avg_r, pf)
        )

    weekly_tiers = confidence_tier_stats(p, start_date=start_d.isoformat())
    all_tiers = confidence_tier_stats(p)
    gate = evaluate_calibration_gate(all_tiers)
    lines.extend(["", "## Confidence calibration", "", "| Tier | Closed this week | Predicted R | Realized R | Total closed |",
                  "| --- | ---: | ---: | ---: | ---: |"])
    for tier, stats in weekly_tiers.items():
        predicted = "%.3f" % stats["predicted_avg_r"] if stats["trades"] else "n/a"
        realized = "%.3f" % stats["avg_r"] if stats["trades"] else "n/a"
        lines.append("| %s | %d | %s | %s | %d |" % (tier.title(), stats["trades"], predicted, realized, all_tiers[tier]["trades"]))
    lines.extend(["", "- Calibration gate %s (%s)." % ("passed" if gate["active"] else "blocked", gate["reason"])])

    lines.extend(["", "## Equity curve"])
    cum = 0.0
    for t in trades:
        cum = round(cum + t["net_inr"], 2)
        lines.append("- %s `%s`: trade Rs %.2f -> cumulative Rs %.2f" % (t["date"], t["symbol"], t["net_inr"], cum))
    ov_path = os.path.join(paths["working"], "state", "overrides.jsonl")
    ovs = read_overrides(ov_path)
    lines.extend(["", "## Overrides"])
    if not ovs:
        lines.append("- None.")
    else:
        for ov in ovs:
            lines.append("- %s (%s) rule `%s` on %s: %s" % (
                ov.get("when"), ov.get("who"), ov.get("rule"), ov.get("order"), ov.get("reason")))
    dash_dir = os.path.join(ROOT, "india-dashboard")
    if dash_dir not in sys.path:
        sys.path.insert(0, dash_dir)
    import archive as dash_archive  # noqa: E402
    arc_path = archive_directory(default=paths["settings"]["_paths"]["archive"])
    st_arc = dash_archive.status(arc_path, verify_last=False, quota_bytes=paths["settings"].get("storage", {}).get("quota_bytes"))
    lines.extend(["", "## Storage"])
    lines.append("- Archive days: %d | Size: %d bytes (%s)" % (st_arc["days"], st_arc["size_bytes"], arc_path))
    if st_arc.get("quota_warning"):
        lines.append("- WARNING: archive size reached %.1f%% of quota!" % st_arc["quota_pct"])
    lines.append("")
    lines.append("Education and tooling, not financial advice.")
    text = "\n".join(lines) + "\n"
    if write or out_path:
        dest = out_path or os.path.join(paths["reports_dir"], "week-%s.md" % end_day_str)
        os.makedirs(os.path.dirname(os.path.abspath(dest)), exist_ok=True)
        atomic_write_text(dest, text)
    if write:
        tier_path = os.path.join(paths["paper_dir"], "tier-stats.json")
        summary = {"as_of": end_day_str, **all_tiers}
        atomic_write_json(os.path.join(paths["reports_dir"], "tier-stats-%s.json" % end_day_str), summary)
        with locked_file(tier_path):
            existing = _read_json_optional(tier_path) or {}
            if not isinstance(existing, dict) or str(existing.get("as_of") or "") <= end_day_str:
                atomic_write_json(tier_path, summary)
    return text


def archive_day(day_str, *, working_dir=None, archive_dir=None):
    """Compress day tape and archive trader-in using india-dashboard/archive.py."""
    paths = resolve_paper_paths(working_dir)
    compressed = compress_tape_day(paths["tape_dir"], day_str)
    dash_dir = os.path.join(ROOT, "india-dashboard")
    if dash_dir not in sys.path:
        sys.path.insert(0, dash_dir)
    import archive as dash_archive  # noqa: E402
    arc = archive_dir or archive_directory(default=paths["settings"]["_paths"]["archive"])
    manifest = dash_archive.run(paths["working"], arc, day_str)
    return {"compressed_tape": compressed, "manifest": manifest}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="paper.py", description="Paper trading engine (local simulator, executable=false)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_sub = sub.add_parser("submit", help="Submit orders from orders.json into paper ledger")
    p_sub.add_argument("--from-orders", default=None)
    p_sub.add_argument("--from-risk", default=None)
    p_sub.add_argument("--config", default=None)
    p_sub.add_argument("--working-dir", default=None)
    p_sub.add_argument("--now", default=None)
    p_sub.add_argument("--source", default="paper")
    p_sub.add_argument("--skip-reason", default=None)
    p_sub.add_argument("--signal-only", action="store_true")
    p_sub.add_argument("--json", action="store_true")

    p_tick = sub.add_parser("tick", help="Process LTP snapshots or OHLC bars against pending orders and positions")
    p_tick.add_argument("--ltp", default=None)
    p_tick.add_argument("--bars", default=None)
    p_tick.add_argument("--source", default=None)
    p_tick.add_argument("--symbol", default=None)
    p_tick.add_argument("--working-dir", default=None)
    p_tick.add_argument("--now", default=None)
    p_tick.add_argument("--json", action="store_true")

    p_run = sub.add_parser("run", help="Poll price feed on a schedule or replay offline fixture")
    p_run.add_argument("--source", default="yahoo")
    p_run.add_argument("--every", type=int, default=30)
    p_run.add_argument("--symbols", default="RELIANCE")
    p_run.add_argument("--offline", default=None)
    p_run.add_argument("--max-polls", type=int, default=1)
    p_run.add_argument("--scheduled", action="store_true")
    p_run.add_argument("--source-registry", default=None)
    p_run.add_argument("--working-dir", default=None)
    p_run.add_argument("--now", default=None)
    p_run.add_argument("--json", action="store_true")

    p_st = sub.add_parser("status", help="Reconcile portfolio against ledger and show paper status")
    p_st.add_argument("--working-dir", default=None)
    p_st.add_argument("--json", action="store_true")

    p_rep = sub.add_parser("report", help="Generate daily or weekly paper report and sync journal.csv")
    p_rep.add_argument("--day", default=None)
    p_rep.add_argument("--week", action="store_true")
    p_rep.add_argument("--write", action="store_true")
    p_rep.add_argument("--out", default=None)
    p_rep.add_argument("--working-dir", default=None)
    p_rep.add_argument("--now", default=None)

    p_arc = sub.add_parser("archive", help="Compress closed tape and archive trader-in")
    p_arc.add_argument("--day", default=None)
    p_arc.add_argument("--archive-dir", default=None)
    p_arc.add_argument("--working-dir", default=None)
    p_arc.add_argument("--now", default=None)
    p_arc.add_argument("--json", action="store_true")

    args = ap.parse_args(argv)
    try:
        if args.cmd == "submit":
            res = submit_orders(
                args.from_orders, working_dir=args.working_dir, risk_path=args.from_risk,
                config_path=args.config, now_utc=parse_now(args.now), source=args.source,
                signal_only=args.signal_only, skip_reason=args.skip_reason,
            )
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                print("Paper submit (executable=false): %d order(s) recorded." % len(res["submitted"]))
                for item in res["submitted"]:
                    print("  %s: %s (%s)" % (item["symbol"], item["status"], item["intent_id"]))
                print("Cash: Rs %.2f | Education and tooling, not financial advice." % res["portfolio"]["cash"])
            return 0

        if args.cmd == "tick":
            res = tick_market(
                working_dir=args.working_dir, ltp_path=args.ltp, bars_path=args.bars,
                source=args.source, now_utc=parse_now(args.now) if args.now else None, symbol=args.symbol,
            )
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                tag = " (indicative)" if res["indicative"] else ""
                print("Paper tick%s: %d ledger event(s) added; cash Rs %.2f; open positions %d." % (
                    tag, len(res["events_added"]), res["portfolio"]["cash"], len(res["portfolio"]["positions"])))
            return 0

        if args.cmd == "run":
            syms = [s.strip() for s in args.symbols.split(",") if s.strip()]
            outs = run_feed_loop(
                working_dir=args.working_dir, source=args.source, every_s=args.every,
                symbols=syms, offline_path=args.offline, max_polls=args.max_polls,
                now_utc=parse_now(args.now), scheduled=args.scheduled,
                source_registry=args.source_registry,
            )
            if args.json:
                print(json.dumps(outs, indent=2))
            else:
                ind = " [indicative]" if _source_is_indicative(args.source) else ""
                print("Paper run%s complete (%d poll(s)); cash Rs %.2f." % (ind, len(outs), outs[-1]["portfolio"]["cash"]))
            return 0

        if args.cmd == "status":
            paths = resolve_paper_paths(args.working_dir)
            scash, _ = _starting_cash(paths["config"])
            p, disc = reconcile_portfolio(paths["ledger"], paths["portfolio"], starting_cash=scash)
            if args.json:
                print(json.dumps({"portfolio": p, "rebuilt_discrepancy": disc}, indent=2))
            else:
                print("Paper portfolio (executable=false): cash Rs %.2f | open %d | pending %d | closed %d" % (
                    p["cash"], len(p["positions"]), len(p["pending_orders"]), len(p["closed_trades"])))
                if disc:
                    print("WARNING: portfolio reconciled after discrepancy: %s" % disc)
            return 0

        if args.cmd == "report":
            day_str = args.day or to_aware_ist(parse_now(args.now)).date().isoformat()
            text = (
                generate_week_report(day_str, working_dir=args.working_dir, write=args.write, out_path=args.out)
                if args.week else
                generate_day_report(day_str, working_dir=args.working_dir, write=args.write, out_path=args.out)
            )
            print(text, end="")
            return 0

        if args.cmd == "archive":
            day_str = args.day or to_aware_ist(parse_now(args.now)).date().isoformat()
            res = archive_day(day_str, working_dir=args.working_dir, archive_dir=args.archive_dir)
            if args.json:
                print(json.dumps(res, indent=2))
            else:
                print("Archived %s (%d compressed tape file(s))." % (day_str, len(res["compressed_tape"])))
            return 0
    except PaperError as exc:
        print("Error: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
