"""Local dashboard for the India day-trader skills: one read-only web page over trader-in/.

    python india-dashboard/serve.py               # http://127.0.0.1:8765 (VS Code: "Simple Browser: Show")
    python india-dashboard/serve.py --open        # and open the browser
    python india-dashboard/serve.py --once        # print the dashboard data as JSON and exit

It reads what the skills write (watchlist, entries, plans, Time Machine runs, orders, risk verdicts,
broker log, portfolio, alerts, journal, entry-watch logs), the trading rules, the settings, the
archive and the Windows scheduled tasks, and shows them on one page. It never writes a file, never
calls a broker, listens on 127.0.0.1 only, answers GET only, and masks anything that looks like a
secret. Standard library only, Python 3.8+.
"""

import argparse
import csv
import datetime
import glob
import json
import math
import os
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dash_settings as ds  # noqa: E402
import archive as arch  # noqa: E402
from india_core.market import detailed_session_rules, rule_versions, session_rules  # noqa: E402
from india_core.calendar import NSE_HOLIDAYS_2026, read_holidays  # noqa: E402
from india_core.eval_framework import evaluate_calibration_gate, realism_check  # noqa: E402
from india_core.risk_limits import compute_lane_loss_usage  # noqa: E402
from india_core.state import json_revision  # noqa: E402
from india_core.trading_config import read_trading_config  # noqa: E402

VERSION = "1.0.0"
STATIC = {"/": ("index.html", "text/html; charset=utf-8"),
          "/index.html": ("index.html", "text/html; charset=utf-8"),
          "/app.js": ("app.js", "text/javascript; charset=utf-8"),
          "/style.css": ("style.css", "text/css; charset=utf-8")}

# minutes after which a file counts as stale: (during market hours, outside)
STALE = {"watchlist": (24 * 60, 4 * 24 * 60), "entry": (15, 24 * 60), "plan": (24 * 60, 4 * 24 * 60),
         "timemachine": (24 * 60, 4 * 24 * 60), "orders": (60, 24 * 60), "risk": (30, 24 * 60),
         "broker_log": (24 * 60, 4 * 24 * 60), "portfolio": (24 * 60, 7 * 24 * 60),
         "alerts_state": (5, 24 * 60), "alerts_rules": (24 * 60, 7 * 24 * 60), "journal": (7 * 24 * 60, 7 * 24 * 60),
         "universe": (7 * 24 * 60, 7 * 24 * 60), "sec_list": (24 * 60, 4 * 24 * 60),
         "fo_list": (30 * 24 * 60, 30 * 24 * 60), "config": (None, None), "mode": (None, None),
         "broker_data": (10, 24 * 60), "watch_log": (10, 24 * 60), "prices": (10, 24 * 60)}

_TASKS = {"at": 0, "data": None}
_TASKS_LOCK = threading.Lock()
TASK_FOLDER = "\\india-trader\\"


# ---------------------------------------------------------------- market clock

def session(now_utc, cfg, holiday_cache=None):
    now = ds.now_ist(now_utc)
    day = now.strftime("%Y-%m-%d")
    hm = now.strftime("%H:%M")
    hol = read_holidays(holiday_cache).get(day, NSE_HOLIDAYS_2026.get(day))
    start = cfg.get("no_entries_before", "09:30")
    stop = cfg.get("no_entries_after", "14:45")
    cas = detailed_session_rules(True, now.date())
    normal = session_rules(False, now.date())
    events = [("09:00", "pre-open order entry"), (cas["pre_open"].split("-")[1], "pre-open matching"),
              (normal["open"], "market open"), (start, "entries allowed"), (stop, "no new entries")]
    if cas["strict"]:
        events.extend([(cas["flat_by_default"], "flat-by for CAS stocks"),
                       (cas["square_off"], "MIS square-off, CAS stocks"),
                       (cas["close"], "CAS stocks: continuous trading ends")])
    events.extend([(normal["flat_by_default"], "flat-by" if not cas["strict"] else "flat-by for other stocks"),
                   (normal["square_off"], "MIS square-off"), (normal["close"], "continuous trading ends")])
    if cas["auction_start"] and not cas["strict"]:
        events.extend([(cas["auction_start"], "CAS order entry opens"), (cas["auction_end"], "CAS ends by this time")])
    events.sort(key=lambda event: event[0])
    if now.weekday() >= 5 or hol:
        state, nxt = ("closed: " + (hol or "weekend")), None
    elif hm < "09:00":
        state, nxt = "before pre-open", events[0]
    elif hm < "09:15":
        state, nxt = "pre-open", next((event for event in events if event[0] > hm), None)
    elif hm < "15:30":
        state = "open" + (" (entry window)" if start <= hm < stop else " (no new entries)" if hm >= stop else
                          " (opening range forming)")
        nxt = next((e for e in events if e[0] > hm), None)
    else:
        auction_pending = cas["auction_start"] and not cas["strict"] and hm < cas["auction_end"]
        if auction_pending:
            state = "closing auction" if hm >= cas["auction_start"] else "closing auction preparation"
            nxt = next((event for event in events if event[0] > hm), None)
        else:
            state, nxt = "closed for the day", None
    return {"now": now.strftime("%Y-%m-%d %H:%M:%S IST"), "date": day, "weekday": now.strftime("%A"),
            "state": state, "open": state.startswith("open"), "holiday": hol,
            "next_event": {"at": nxt[0], "what": nxt[1]} if nxt else None,
            "entry_window": [start, stop], "events": [{"at": a, "what": w} for a, w in events]}


# ---------------------------------------------------------------- readers

def _info(path, kind, now_utc, market_open):
    lim = STALE.get(kind, (None, None))[0 if market_open else 1]
    info = ds.file_info(path, now_utc, lim)
    info["kind"] = kind
    return info


def _rel(path, root):
    try:
        return os.path.relpath(path, root).replace("\\", "/")
    except ValueError:
        return path


def resolve_mode(s, cfg, cfg_err, now_utc):
    """paper / shadow / live from mode.json when valid and not expired, else the config's paper flag,
    else paper. Anything unreadable means paper."""
    mdoc, merr = ds.read_json(s["_paths"]["mode_file"])
    if mdoc is not None and not merr:
        mode = str(mdoc.get("mode", "")).lower()
        exp = mdoc.get("expires")
        expired = False
        if exp:
            try:
                e = datetime.datetime.fromisoformat(str(exp).replace("Z", "+00:00"))
                if e.tzinfo is None:
                    e = e.replace(tzinfo=ds.IST)
                expired = e <= now_utc
            except ValueError:
                expired = True
        if mode in ("paper", "shadow", "live") and not expired:
            return {"mode": mode, "source": "mode.json", "armed_by": mdoc.get("armed_by"),
                    "armed_at": mdoc.get("armed_at"), "expires": exp}
        return {"mode": "paper", "source": "mode.json %s: paper" % ("expired" if expired else "invalid")}
    if merr and merr != "missing":
        return {"mode": "paper", "source": "mode.json unreadable: paper"}
    if cfg_err and cfg_err != "missing":
        return {"mode": "paper", "source": "config.json unreadable: paper"}
    if cfg and cfg.get("paper") is False:
        return {"mode": "live", "source": "config.json \"paper\": false (live orders go through /india-broker)"}
    return {"mode": "paper", "source": "config.json \"paper\": true" if cfg else "default (no config.json)"}


def tm_summary(doc, path, root):
    mc, hist, plan = doc.get("mc") or {}, doc.get("history") or {}, doc.get("plan") or {}
    reasons = []
    net = mc.get("avg_R_net")
    if isinstance(net, (int, float)) and net < 0:
        reasons.append("replay net average R %.3f is below zero" % net)
    trig = hist.get("triggered")
    if isinstance(trig, int) and trig < 20:
        reasons.append("only %d past firings (fewer than 20)" % trig)
    hnet = hist.get("avg_R_net")
    if isinstance(hnet, (int, float)) and hnet < 0:
        reasons.append("history net average R %.3f is below zero" % hnet)
    bands = mc.get("bands") or []
    step = max(1, len(bands) // 80)
    return {"file": _rel(path, root), "symbol": plan.get("symbol"), "date": plan.get("date"),
            "entry": plan.get("entry"), "stop": plan.get("stop"), "target": plan.get("target"),
            "entry_time": plan.get("entry_time"), "flat_by": plan.get("flat_by"), "target_r": plan.get("target_r"),
            "p_target": mc.get("p_target"), "p_stop": mc.get("p_stop"), "p_neither": mc.get("p_neither"),
            "avg_R": mc.get("avg_R"), "avg_R_net": net, "replays": mc.get("replays"), "seed": mc.get("seed"),
            "median_close": mc.get("median_close"), "p5_close": mc.get("p5_close"), "p95_close": mc.get("p95_close"),
            "history": {k: hist.get(k) for k in ("sessions", "triggered", "target", "stop", "close", "avg_R",
                                                   "avg_R_net")},
            "bands": bands[::step], "hist": mc.get("hist"), "verdict": doc.get("verdict"),
            "gate": {"pass": not reasons, "reasons": reasons}, "created_at": doc.get("created_at"),
            "rule_versions": doc.get("rule_versions")}


def finite_number(value):
    if isinstance(value, bool):
        return None
    try:
        value = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return value if math.isfinite(value) else None


def parse_saved_time(value, timezone):
    if not isinstance(value, str) or len(value.strip()) <= 10:
        return None
    try:
        stamp = datetime.datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return stamp if stamp.tzinfo else stamp.replace(tzinfo=timezone)


def instrument_key(symbol, exchange=None):
    symbol = str(symbol or "").strip().upper()
    if ":" in symbol:
        exchange, symbol = symbol.split(":", 1)
    elif symbol.endswith((".NS", ".BO")):
        exchange = "NSE" if symbol.endswith(".NS") else "BSE"
        symbol = symbol[:-3]
    return str(exchange or "NSE").strip().upper(), symbol


def saved_quotes(doc, now_utc, market_open):
    """Mark holdings from the quote cache, keeping each instrument's own time."""
    if not isinstance(doc, dict) or str(doc.get("currency", "INR")).upper() != "INR":
        return {}
    prices, detail = doc.get("prices", doc), doc.get("detail") or {}
    if not isinstance(prices, dict) or not isinstance(detail, dict):
        return {}
    cutoff = STALE["prices"][0 if market_open else 1] * 60
    marks = {}
    for key, raw_price in prices.items():
        price = finite_number(raw_price)
        if price is None or price <= 0 or key in ("as_of", "currency", "source"):
            continue
        exchange, symbol = instrument_key(key)
        info = detail.get(key, detail.get(symbol, {}))
        info = info if isinstance(info, dict) else {}
        exchange, symbol = instrument_key(key, info.get("exchange"))
        stamp = parse_saved_time(info.get("time"), ds.IST)
        if stamp is None:
            # A cache update for another stock does not refresh this stock.
            stamp = parse_saved_time(info.get("fetched") or (doc.get("as_of") if not detail else None),
                                     datetime.timezone.utc)
        source = info.get("source") or (doc.get("source") if not detail else None)
        timestamp = now_utc - stamp if stamp is not None else None
        age_s = int(timestamp.total_seconds()) if timestamp is not None else None
        identity = (exchange, symbol)
        existing = marks.get(identity)
        if existing and existing[0] is not None and (stamp is None or existing[0] >= stamp):
            continue
        marks[identity] = (stamp, {
            "price": price, "source": source,
            "age_s": age_s,
            "as_of_ist": ds.now_ist(stamp).strftime("%Y-%m-%d %H:%M:%S IST") if stamp is not None else None,
            "stale": age_s is not None and (age_s > cutoff or age_s < 0),
        })
    return {key: value[1] for key, value in marks.items()}


def position_cost(position, shares):
    lots = position.get("lots")
    if isinstance(lots, list) and lots:
        lots = [lot for lot in lots if isinstance(lot, dict)]
        quantities = [finite_number(lot.get("shares")) for lot in lots]
        costs = [finite_number(lot.get("cost")) for lot in lots]
        if quantities and all(q is not None and q > 0 for q in quantities) and math.isclose(sum(quantities), shares):
            if all(c is not None and c >= 0 for c in costs):
                return finite_number(sum(costs))
    cost_basis = finite_number(position.get("cost_basis"))
    if cost_basis is not None and cost_basis > 0:
        return cost_basis
    average = finite_number(position.get("average_price", position.get("avg_price", position.get("avg_entry"))))
    return finite_number(shares * average) if average is not None and average > 0 else None


def holding_values(portfolios, marks):
    lanes = {}
    for lane, portfolio in portfolios.items():
        if not isinstance(portfolio, dict):
            continue
        positions = portfolio.get("positions") or []
        rows = []
        for position in positions if isinstance(positions, list) else []:
            if not isinstance(position, dict):
                continue
            exchange, symbol = instrument_key(position.get("ticker") or position.get("symbol") or
                                              position.get("tradingsymbol"), position.get("exchange"))
            shares = finite_number(position.get("shares", position.get("qty")))
            if not symbol or shares is None or shares <= 0:
                continue
            cost = position_cost(position, shares)
            quote = marks.get((exchange, symbol))
            value = finite_number(shares * quote["price"]) if quote else None
            stop = finite_number(position.get("stop"))
            target = finite_number(position.get("target"))
            gain = finite_number(value - cost) if value is not None and cost is not None else None
            risk = finite_number(cost - stop * shares) if cost is not None and stop is not None and stop > 0 else None
            gain_r = finite_number(gain / risk) if gain is not None and risk is not None and risk > 0 else None
            rows.append({
                "symbol": symbol, "exchange": exchange, "shares": shares, "product": position.get("product"),
                "average_buy_price": round(cost / shares, 2) if cost is not None else None,
                "cost_inr": round(cost, 2) if cost is not None else None,
                "value_inr": round(value, 2) if value is not None else None,
                "unrealized_inr": round(gain, 2) if gain is not None else None,
                "unrealized_r": round(gain_r, 3) if gain_r is not None else None,
                "stop": stop if stop is not None and stop > 0 else None,
                "target": target if target is not None and target > 0 else None,
                "flat_by": position.get("flat_by"),
                "quote": quote,
            })
        values = [row["value_inr"] for row in rows if row["value_inr"] is not None]
        lanes[lane] = {"cash": finite_number(portfolio.get("cash")), "positions": rows,
                       "priced_count": len(values), "quoted_value_inr": round(sum(values), 2) if values else None}
    return lanes


def read_journal(path):
    rows = []
    if not os.path.exists(path):
        return {"rows": [], "stats": None}
    with open(path, encoding="utf-8-sig", newline="") as fh:
        for r in csv.DictReader(fh):
            rows.append(r)

    taken = [r for r in rows if str(r.get("taken", "")).strip().lower() in ("1", "yes", "true", "y")]
    summary = trade_performance(taken)
    skipped = sum(str(r.get("taken", "")).strip().lower() in ("0", "no", "false", "n") for r in rows)
    stats = {**summary["stats"], "triggers": len(rows), "taken": len(taken), "skipped": skipped,
             "unrecorded": len(rows) - len(taken) - skipped,
             "enough": len(taken) >= 30}
    return {"rows": rows, "stats": stats, "curve": summary["curve"]}


def trade_performance(trades):
    ordered = sorted(trades, key=lambda t: str(t.get("exit_time") or t.get("date") or ""))
    net_by_setup, r_by_setup, monthly = {}, {}, {}
    distribution = [0] * 5
    nets, r_values = [], []
    curve, total = [], 0.0
    peak, drawdown = 0.0, 0.0
    for trade in ordered:
        net = finite_number(trade.get("net_inr"))
        if net is None:
            continue
        day = str(trade.get("exit_time") or trade.get("date") or "")[:10]
        setup = str(trade.get("setup") or "Unspecified")
        nets.append(net)
        net_by_setup.setdefault(setup, []).append(net)
        if re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
            monthly[day[:7]] = monthly.get(day[:7], 0.0) + net
        total += net
        peak = max(peak, total)
        drawdown = min(drawdown, total - peak)
        curve.append({"date": day, "symbol": trade.get("symbol"), "net": net, "cum": round(total, 2),
                      "drawdown_inr": round(total - peak, 2)})
        r = finite_number(trade.get("r_multiple"))
        if r is not None:
            r_values.append(r)
            r_by_setup.setdefault(setup, []).append(r)
            bucket = next((i for i, upper in enumerate((-1, 0, 1, 2)) if r < upper), 4)
            distribution[bucket] += 1
    wins = [n for n in nets if n > 0]
    losses = -sum(n for n in nets if n < 0)
    stats = {"net_inr": round(total, 2), "win_rate": len(wins) / len(nets) if nets else None,
             "avg_r": sum(r_values) / len(r_values) if r_values else None,
             "profit_factor": sum(wins) / losses if losses else None,
             "max_drawdown_inr": round(drawdown, 2), "closed_count": len(nets)}
    setups = []
    for setup, values in sorted(net_by_setup.items()):
        rs = r_by_setup.get(setup, [])
        setups.append({"setup": setup, "count": len(values), "net_inr": round(sum(values), 2),
                       "win_rate": sum(v > 0 for v in values) / len(values),
                       "avg_r": sum(rs) / len(rs) if rs else None})
    return {"stats": stats, "curve": curve, "setups": setups,
            "monthly": [{"month": month, "net_inr": round(net, 2)} for month, net in sorted(monthly.items())],
            "r_distribution": [{"range": label, "count": distribution[i]} for i, label in enumerate(
                ("Below -1 R", "-1 to < 0 R", "0 to < 1 R", "1 to < 2 R", "2 R or more"))] if r_values else []}


def compare_trades(paper_trades, live_trades):
    def by_signal(trades):
        indexed = {}
        for trade in trades:
            signal = trade.get("signal_id") or trade.get("intent_id") or trade.get("order_intent_id")
            if isinstance(signal, str) and signal:
                indexed.setdefault(signal, []).append(trade)
        return indexed

    paper, live = by_signal(paper_trades), by_signal(live_trades)
    results = []
    for signal, simulated in paper.items():
        filled = live.get(signal, [])
        if len(simulated) != 1 or len(filled) != 1:
            continue
        p, l = simulated[0], filled[0]
        paper_instrument = instrument_key(p.get("symbol"), p.get("exchange"))
        if not paper_instrument[1] or paper_instrument != instrument_key(l.get("symbol"), l.get("exchange")):
            continue
        paper_net, live_net = finite_number(p.get("net_inr")), finite_number(l.get("net_inr"))
        details = ("entry_price", "exit_price", "entry_slippage_ticks", "exit_slippage_ticks", "net_inr", "qty")
        results.append({"signal": signal, "symbol": p.get("symbol"), "date": p.get("date"),
                        "paper": {k: finite_number(p.get(k)) for k in details},
                        "live": {k: finite_number(l.get(k)) for k in details},
                        "net_difference": round(live_net - paper_net, 2) if live_net is not None and paper_net is not None else None})
    return results


def monthly_projection(trades, current_month):
    counts = {}
    risks, r_values = [], []
    for trade in trades:
        try:
            month = datetime.date.fromisoformat(str(trade.get("exit_time") or trade.get("date") or "")[:10]).isoformat()[:7]
        except ValueError:
            continue
        if month >= current_month:
            continue
        counts[month] = counts.get(month, 0) + 1
        entry, stop, qty, result = (finite_number(trade.get(k)) for k in ("entry_price", "stop", "qty", "r_multiple"))
        if entry is None or stop is None or qty is None or result is None or not (entry > stop > 0 and qty > 0):
            continue
        risk = finite_number((entry - stop) * qty)
        if risk is not None and risk > 0:
            risks.append(risk)
            r_values.append(result)
    if not risks:
        return None
    projection = realism_check(r_history=r_values, trades_per_month=round(sum(counts.values()) / len(counts)),
                               avg_risk_inr=sum(risks) / len(risks))
    return {"p10_inr": projection["p10_inr"], "p90_inr": projection["p90_inr"],
            "trades_sample": projection["trades_sample"], "months": len(counts)} if projection["sufficient_data"] else None


def risk_overview(mode, cfg, risk, holdings, trades, day, stop_active):
    lane = "live" if mode == "live" else "paper"
    book = holdings.get(lane)
    positions = book["positions"] if book else []
    covered = [p for p in positions if p["cost_inr"] is not None and p["stop"] is not None]
    open_risk = sum(max(0, p["cost_inr"] - p["stop"] * p["shares"]) for p in covered)
    risk = risk if isinstance(risk, dict) else {}
    today = risk.get("today") if risk.get("date") == day and risk.get("paper") is (lane == "paper") else None
    today = today if isinstance(today, dict) else {}
    losses = compute_lane_loss_usage(trades[lane], datetime.date.fromisoformat(day)) if trades[lane] else {}
    return {"lane": lane, "stop_active": stop_active, "checked_at": risk.get("now_ist"),
            "risk_positions_missing": len(positions) - len(covered),
            "limits": [
                {"label": label, "used": finite_number(used), "cap": finite_number(cfg.get(key)), "money": money}
                for label, used, key, money in (
                    ("Daily entries", today.get("entries_placed"), "max_trades_per_day", False),
                    ("Daily risk reserved", today.get("loss_at_risk"), "max_daily_loss_inr", True),
                    ("Weekly realized losses", losses.get("weekly_realised_loss_inr"), "max_weekly_loss_inr", True),
                    ("Monthly realized losses", losses.get("monthly_realised_loss_inr"), "max_monthly_loss_inr", True),
                    ("Open risk with known stops", round(open_risk, 2) if book and (covered or not positions) else None,
                     "max_open_risk_inr", True),
                )]}


def recent_preflights(path):
    results = []
    for line in reversed(tail(path, 60)):
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if isinstance(record, dict) and record.get("verdict") in ("PASS", "BLOCK"):
            results.append(record)
    return results[:30]


def recent_autopilot_notifications(path):
    notifications = []
    for line in reversed(tail(path, 30)):
        try:
            row = json.loads(line)
        except ValueError:
            continue
        if not isinstance(row, dict) or any(not isinstance(row.get(key), str) for key in ("kind", "ts_ist", "message")):
            continue
        message = "Live ticket is waiting for approval." if row["kind"] == "live_approval_waiting" else row["message"]
        notifications.append({"kind": row["kind"], "at": row["ts_ist"], "message": message})
    return notifications[:15]


def tail(path, n=15):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().splitlines()[-n:]
    except OSError:
        return []


_TASK_KEYS = {"TaskName": "name", "Next Run Time": "next_run", "Status": "status", "Last Run Time": "last_run",
              "Last Result": "last_result"}


def parse_task_list(text):
    """Tasks from `schtasks /query /fo list /v` (the CSV form leaves quotes in commands unescaped)."""
    tasks, cur = [], None
    for line in text.splitlines():
        m = re.match(r"^(HostName|TaskName|Next Run Time|Status|Last Run Time|Last Result):\s*(.*?)\s*$", line)
        if not m:
            continue
        if m.group(1) == "HostName":
            cur = {}
            tasks.append(cur)
        elif cur is not None:
            cur[_TASK_KEYS[m.group(1)]] = m.group(2)
    return [t for t in tasks if t.get("name", "").lower().startswith(TASK_FOLDER.lower())]


def scheduled_tasks():
    """The india-trader folder of Windows scheduled tasks (read-only query of that folder only, cached a minute)."""
    with _TASKS_LOCK:
        if time.time() - _TASKS["at"] < 60 and _TASKS["data"] is not None:
            return _TASKS["data"]
        data = {"available": False, "tasks": [], "note": None}
        if os.name != "nt":
            data["note"] = "Windows Task Scheduler only"
        else:
            try:
                out = subprocess.run(["schtasks", "/query", "/tn", TASK_FOLDER, "/fo", "list", "/v"],
                                     stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
                raw = out.stdout or b""
                try:
                    text = raw.decode("utf-8")
                except UnicodeDecodeError:
                    text = raw.decode("mbcs", "replace")
                data["tasks"] = parse_task_list(text)
                data["available"] = True     # an error here means the folder does not exist: no tasks
            except (OSError, subprocess.SubprocessError) as e:
                data["note"] = "could not query Task Scheduler: %s" % e
        _TASKS.update(at=time.time(), data=data)
        return data


def requirements_progress(root):
    path = os.path.join(root, "docs", "requirements.md")
    if not os.path.exists(path):
        return None
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    details, section, other = text.partition("## 18. Master checklist")
    if not section:
        return None
    checklist = other.partition("## 19.")[0]
    notes = {}
    requirement = None
    for line in details.splitlines():
        if line.startswith("#"):
            heading = re.match(r"^#### (REQ-[A-Z]+-\d+) ", line)
            requirement = heading.group(1) if heading else None
        elif requirement and line.startswith("- **Status:** partial"):
            notes[requirement] = [line[len("- **Status:** "):]]
        elif requirement in notes and line.startswith("  "):
            notes[requirement].append(line.strip())
        elif requirement in notes:
            requirement = None

    phases, current = [], None
    done, partial, pending, items = [], [], [], []
    for line in checklist.splitlines():
        m = re.fullmatch(r"\*\*(Phase \d+[^*]*|Cross-cutting[^*]*|Board-raised)\*\*", line)
        if m:
            current = {"phase": m.group(1), "done": 0, "partial": 0, "pending": 0, "total": 0}
            phases.append(current)
            continue
        item = re.fullmatch(r"- \[([ x])\] (REQ-[A-Z]+-\d+) (.+)", line)
        if not current or not item:
            continue
        checked, key, title = item.groups()
        current["total"] += 1
        row = {"id": key, "title": title, "phase": current["phase"]}
        if checked == "x":
            current["done"] += 1
            done.append(key + " " + title)
            row["status"] = "completed"
        elif key in notes or re.search(r"\(partial\b", title):
            current["partial"] += 1
            row.update(status="in_progress", detail=" ".join(notes.get(key, [])))
            partial.append(row)
        else:
            current["pending"] += 1
            row["status"] = "pending"
            pending.append(row)
        items.append(row)
    return {"done": len(done), "partial": len(partial), "pending": len(pending),
            "total": len(done) + len(partial) + len(pending), "phases": phases,
            "done_items": done, "partial_items": partial, "pending_items": pending, "items": items}


# ---------------------------------------------------------------- the whole picture

def collect(s=None, now_utc=None, env=None):
    env = os.environ if env is None else env
    s = s or ds.load(env=env)
    now_utc = now_utc or datetime.datetime.now(datetime.timezone.utc)
    root, w = s["_paths"]["root"], s["_paths"]["working"]
    J = lambda *p: os.path.join(w, *p)  # noqa: E731

    cfg_path = J("config.json")
    cfg, cfg_err = ds.read_json(cfg_path)
    cfg_source = "trader-in/config.json"
    if cfg is None:
        cfg, _ = ds.read_json(os.path.join(root, "india-budget", "config.example.json"))
        cfg_source = "india-budget/config.example.json (example defaults: copy it to trader-in/config.json)"
    cfg = cfg or {}
    sess = session(now_utc, cfg, J("holidays.json"))
    mopen = sess["open"]
    files = []

    def track(path, kind):
        files.append(dict(_info(path, kind, now_utc, mopen), name=_rel(path, root)))
        return files[-1]

    # watchlist
    wl, _ = ds.read_json(J("watchlist.json"))
    wl_info = track(J("watchlist.json"), "watchlist")
    watch = None
    if wl:
        counts = {}
        for h in wl.get("hits", []):
            for st in h.get("setups", []):
                counts[st] = counts.get(st, 0) + 1
        watch = {"mode": wl.get("mode"), "as_of": wl.get("as_of"), "universe": wl.get("universe"),
                 "scanned": wl.get("scanned"), "source": wl.get("source"), "hits": wl.get("hits", [])[:150],
                 "hit_count": len(wl.get("hits", [])), "setup_counts": counts, "file": wl_info}

    # entries and plans (the live ones and the replays under eval/)
    entries = []
    for p in sorted(glob.glob(J("entry*.json")) + glob.glob(J("eval", "entry-*.json"))):
        d, err = ds.read_json(p)
        info = track(p, "entry")
        if d:
            checked = parse_saved_time(d.get("checked_at"), datetime.timezone.utc)
            entries.append({"file": _rel(p, root), "symbol": d.get("symbol"), "status": d.get("status"),
                            "date": d.get("date"), "time": d.get("time"), "price": d.get("price"),
                            "checked_at_ist": ds.now_ist(checked).strftime("%Y-%m-%d %H:%M:%S IST") if checked else None,
                            "signal_time": d.get("signal_time", d.get("time")), "late": bool(d.get("late")),
                            "trigger_age_seconds": d.get("trigger_age_seconds"),
                            "level": d.get("level"), "setup": d.get("setup"), "reason": d.get("reason"),
                            "side": d.get("side"), "source": d.get("source"),
                            "replay": "/eval/" in _rel(p, root), "age": info})
    plans = []
    for p in sorted(glob.glob(J("plan*.json")) + glob.glob(J("eval", "plan-*.json"))):
        d, _ = ds.read_json(p)
        info = track(p, "plan")
        if d:
            plans.append({"file": _rel(p, root), "symbol": d.get("symbol"), "date": d.get("date"),
                          "entry": d.get("entry"), "stop": d.get("stop"), "target": d.get("target"),
                          "target_r": d.get("target_r"), "risk_per_share": d.get("risk_per_share"),
                          "side": d.get("side"), "flat_by": d.get("flat_by"), "product": d.get("product"), "cas": d.get("cas"),
                          "replay": "/eval/" in _rel(p, root), "age": info})
    tms = []
    for p in sorted(glob.glob(J("timemachine*.json")) + glob.glob(J("eval", "tm-*.json"))):
        d, _ = ds.read_json(p)
        track(p, "timemachine")
        if d:
            tms.append(dict(tm_summary(d, p, root), replay="/eval/" in _rel(p, root)))

    # orders, risk, broker log, portfolio (today's single files and the planned paper/live lanes)
    orders, _ = ds.read_json(J("orders.json"))
    track(J("orders.json"), "orders")
    risk, _ = ds.read_json(J("state", "risk.json"))
    track(J("state", "risk.json"), "risk")
    broker, _ = ds.read_json(J("state", "broker.json"))
    track(J("state", "broker.json"), "broker_log")
    portfolios = {}
    for lane, p in (("current", J("portfolio.json")), ("paper", J("paper", "portfolio.json")),
                    ("live", J("live", "portfolio.json"))):
        d, _ = ds.read_json(p)
        if isinstance(d, dict):
            portfolios[lane] = d
            track(p, "portfolio")
    prices, _ = ds.read_json(J("prices.json"))
    track(J("prices.json"), "prices")
    marks = saved_quotes(prices, now_utc, mopen)
    holdings = holding_values(portfolios, marks)
    quote_coverage = set(marks)
    quote_coverage.update(instrument_key(h.get("symbol") or h.get("ticker"), h.get("exchange"))
                          for h in (watch or {}).get("hits", []) if isinstance(h, dict))
    quote_coverage.update((p["exchange"], p["symbol"]) for book in holdings.values() for p in book["positions"])
    trades = {lane: [trade for trade in (portfolios.get(lane, {}).get("closed_trades") or [])
                     if isinstance(trade, dict) and finite_number(trade.get("net_inr")) is not None]
              for lane in ("paper", "live")}
    allocation, _ = ds.read_json(J("allocation.json"))
    tier_stats, _ = ds.read_json(J("paper", "tier-stats.json"))
    profile, profile_error = ds.read_json(J("profile.json"))
    track(J("allocation.json"), "allocation")
    track(J("paper", "tier-stats.json"), "calibration")
    track(J("profile.json"), "profile")
    profile_editor = None
    if isinstance(profile, dict) or profile_error == "missing":
        fields = ("capital_total_inr", "capital_trading_inr", "target_return_pct", "max_drawdown_pct", "loss_limits",
                  "style", "style_split", "attention", "experience", "exclusions", "autonomy")
        profile_editor = {"base_revision": json_revision(profile),
                          "values": {key: profile[key] for key in fields if isinstance(profile, dict) and key in profile}}
    profile = profile if isinstance(profile, dict) else {}
    capital, rate = finite_number(profile.get("capital_trading_inr")), finite_number(profile.get("target_return_pct"))
    target = finite_number(capital * rate / 100) if capital is not None and rate is not None else None
    pf_path = J("state", "preflight.jsonl")
    track(pf_path, "preflight")
    swing, _ = ds.read_json(J("swing", "portfolio.json"))
    track(J("swing", "portfolio.json"), "portfolio")

    # alerts
    rules, _ = ds.read_json(J("alerts.json"))
    track(J("alerts.json"), "alerts_rules")
    astate, _ = ds.read_json(J("state", "alerts.json"))
    track(J("state", "alerts.json"), "alerts_state")

    # journal, logs, reference files
    journal = read_journal(J("journal.csv"))
    track(J("journal.csv"), "journal")
    logs = []
    for p in sorted(glob.glob(J("logs", "*.log")), key=os.path.getmtime, reverse=True)[:8]:
        logs.append({"file": _rel(p, root), "age": track(p, "watch_log"), "tail": tail(p)})
    for name, kind in (("universe.txt", "universe"), ("sec_list.csv", "sec_list"), ("fo_list.txt", "fo_list")):
        track(J(name), kind)
    track(cfg_path, "config")
    track(s["_paths"]["mode_file"], "mode")

    ap_state, _ = ds.read_json(J("autopilot", "state.json"))
    ap_hb, _ = ds.read_json(J("autopilot", "heartbeat.json"))
    ap_state = {key: value for key, value in ap_state.items() if key != "pending_approvals"} if isinstance(ap_state, dict) else None
    notification_path = J("autopilot", "notifications.jsonl")
    track(J("autopilot", "state.json"), "autopilot_state")
    track(J("autopilot", "heartbeat.json"), "autopilot_heartbeat")
    track(notification_path, "autopilot_notifications")

    mode = resolve_mode(s, cfg if cfg_source.startswith("trader-in") else None, cfg_err, now_utc)
    try:
        lane_cfg = read_trading_config(cfg_path, lane="live" if mode["mode"] == "live" else "paper")
    except (OSError, ValueError):
        lane_cfg = {}
    connections = build_connections(s, cfg, cfg_source, mode, sess, now_utc, env, files)
    state = {
        "meta": {"version": VERSION, "generated": ds.now_ist(now_utc).strftime("%Y-%m-%d %H:%M:%S IST"),
                 "working": w, "root": root, "settings_source": s["_source"], "problems": s["_problems"],
                 "refresh_seconds": s["dashboard"].get("refresh_seconds", 10), "controls": "read-only"},
        "mode": mode, "session": sess,
        "autopilot": {"state": ap_state, "heartbeat": ap_hb,
                      "step": (ap_state or {}).get("step"),
                      "notifications": recent_autopilot_notifications(notification_path),
                      "missed_or_failed_run": bool((ap_state or {}).get("missed_or_failed_run") or (ap_hb or {}).get("missed_or_failed_run"))},
        "rules": {"source": cfg_source, "config": cfg, "market_versions": rule_versions(sess["date"])},
        "watchlist": watch, "entries": entries, "plans": plans, "timemachine": tms,
        "orders": orders, "risk": risk, "broker_log": broker, "portfolios": portfolios,
        "holdings": holdings,
        "risk_overview": risk_overview(mode["mode"], lane_cfg, risk, holdings, trades, sess["date"], os.path.exists(J("STOP"))),
        "allocation": allocation if isinstance(allocation, dict) else None,
        "tier_stats": tier_stats if isinstance(tier_stats, dict) else None,
        "calibration_gate": evaluate_calibration_gate(tier_stats) if isinstance(tier_stats, dict) else None,
        "performance": {lane: {**trade_performance(records), "projection": monthly_projection(records, sess["date"][:7])}
                        for lane, records in trades.items()},
        "monthly_target_inr": target,
        "profile_editor": profile_editor,
        "trade_comparison": compare_trades(trades["paper"], trades["live"]),
        "preflights": recent_preflights(pf_path),
        "quotes": [{"symbol": symbol, "exchange": exchange, **marks.get((exchange, symbol), {})}
                   for exchange, symbol in sorted(quote_coverage) if symbol],
        "swing": swing if isinstance(swing, dict) else None,
        "alerts": {"rules": (rules or {}).get("rules", []), "state": astate},
        "journal": journal, "logs": logs, "files": files,
        "connections": connections, "storage": connections_storage(s),
        "schedule": scheduled_tasks(), "board": board_status(root),
        "progress": requirements_progress(root),
    }
    return ds.mask(state, ds.secret_values(env))


def connections_storage(s):
    st = arch.status(s["_paths"]["archive"])
    st["drive_target"] = s["_paths"]["drive"]
    st["drive_connected"] = os.path.isdir(os.path.dirname(s["_paths"]["drive"].rstrip("\\/"))) and \
        os.path.exists(os.path.splitdrive(s["_paths"]["drive"])[0] + os.sep)
    st["archive_from"] = s["_archive_from"]
    return st


def board_members(path):
    """The seats from docs/board-reviews/MEMBERS.md section 2 (seat, code, member, skill, responsibility)."""
    out = []
    try:
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
    except OSError:
        return out
    for m in re.finditer(r"^\| (\d\d) \| ([A-Z]{3}) \| ([^|]+?) \| `(/[a-z-]+)` \| ([^|]+?) \|", text, re.M):
        out.append({"seat": m.group(1), "code": m.group(2), "member": m.group(3), "skill": m.group(4),
                    "role": m.group(5)})
    return out


def board_status(root):
    d = os.path.join(root, "docs", "board-reviews")
    if not os.path.isdir(d):
        return {"reviews": [], "members": [], "note": "board not formed yet (REQ-BOARD-01)"}
    revs = sorted(x for x in os.listdir(d) if os.path.isdir(os.path.join(d, x)))
    report = next((os.path.join(d, review, "BOARD-REPORT.md") for review in reversed(revs)
                   if os.path.isfile(os.path.join(d, review, "BOARD-REPORT.md"))), None)
    if report:
        report_lines = tail(report, 500)
        headings = [line for line in report_lines if line.startswith("##")]
        score_rows = []
        if "## Scorecard" in headings:
            section = report_lines[report_lines.index("## Scorecard") + 1:]
            for line in section:
                if line.startswith("##"):
                    break
                cells = [cell.strip() for cell in line.strip("|").split("|")]
                if len(cells) >= 3 and re.fullmatch(r"[A-Z]{3}", cells[0]):
                    score_rows.append({"seat": cells[0], "member": cells[1], "score": cells[2]})
    else:
        score_rows = []
    tracker = os.path.join(d, "ACTION-TRACKER.md")
    actions = []
    for line in tail(tracker, 1000):
        if not line.startswith("| BR-"):
            continue
        cells = [cell.strip() for cell in line.strip("|").split("|")]
        if len(cells) >= 10:
            actions.append(dict(zip(("id", "priority", "title", "seats", "area", "requirement", "status", "raised", "checked", "note"), cells)))
    return {"reviews": revs, "tracker": os.path.exists(tracker), "scores": score_rows, "actions": actions,
            "latest_report": os.path.basename(os.path.dirname(report)) if report else None,
            "members": board_members(os.path.join(d, "MEMBERS.md")),
            "note": None if revs else "board formed; no review yet (first full review REQ-BOARD-03, W12): run /india-board"}


def build_connections(s, cfg, cfg_source, mode, sess, now_utc, env, files):
    """The Settings and connections panels (REQ-UI-11): status ok / warn / bad / info, never a secret."""
    P = []
    w, root = s["_paths"]["working"], s["_paths"]["root"]
    today = sess["date"]

    def panel(name, status, summary, details=None):
        P.append({"name": name, "status": status, "summary": summary, "details": details or []})

    label = {"paper": "PAPER", "shadow": "SHADOW", "live": "LIVE, REAL MONEY"}[mode["mode"]]
    panel("Mode", "ok" if mode["mode"] == "paper" else "warn" if mode["mode"] == "shadow" else "bad",
          label, ["source: %s" % mode["source"]] + (["expires: %s" % mode.get("expires")] if mode.get("expires") else []))

    bdir = os.path.join(w, "broker")
    latest = None
    if os.path.isdir(bdir):
        fs = [os.path.join(bdir, f) for f in os.listdir(bdir)]
        fs = [f for f in fs if os.path.isfile(f)]
        if fs:
            latest = max(fs, key=os.path.getmtime)
    det = ["connection: %s (%s)" % (s["broker"]["connection"], s["broker"]["mcp_url"]),
           "log in each trading day in Claude (\"login to kite\") on Zerodha's own page; nothing is stored here"]
    if latest:
        info = ds.file_info(latest, now_utc)
        fresh_today = info["modified"].startswith(today)
        panel("Broker (Kite MCP)", "ok" if fresh_today else "warn",
              ("broker data received today at %s" % info["modified"][11:16]) if fresh_today else
              ("no broker data today (last %s): log in to Kite before 09:00; prices fall back to Yahoo"
               % info["modified"]), det)
    else:
        panel("Broker (Kite MCP)", "warn", "no broker data saved yet: the tools use free Yahoo data", det)
    kc = s["broker"]["kite_connect"]
    if kc.get("enabled"):
        tok = s["_paths"]["token_file"]
        ti = ds.file_info(tok, now_utc)
        have_key = bool(env.get(kc.get("api_key_env", ""))) and bool(env.get(kc.get("api_secret_env", "")))
        ok = have_key and ti["exists"] and ti["modified"].startswith(today)
        panel("Broker (Kite Connect API)", "ok" if ok else "bad",
              "API key %s; today's token %s" % ("set" if have_key else "NOT set",
                                                 "present" if ti["exists"] and ti["modified"].startswith(today)
                                                 else "missing or old"),
              ["token file: %s (contents never read here)" % tok])
    else:
        panel("Broker (Kite Connect API)", "info", "not enabled (optional, REQ-PILOT-13)", [])

    mlog = os.path.join(root, "docs", "maintenance-log.md")
    confirmed = None
    if os.path.exists(mlog):
        with open(mlog, encoding="utf-8") as fh:
            hits = re.findall(r"(\d{4}-\d{2}-\d{2}).*\bM3\b", fh.read())
        confirmed = hits[-1] if hits else None
    panel("Order tools approval", "ok" if confirmed else "warn",
          ("every Kite order tool on \"Needs approval\", last confirmed %s" % confirmed) if confirmed else
          "confirm every Kite order tool is on \"Needs approval\" (log it as M3 in docs/maintenance-log.md)",
          ["place_order, modify_order, cancel_order, place_gtt_order, ..."])

    pdir = os.path.join(w, "paper")
    engine = os.path.isdir(os.path.join(root, "india-paper"))
    pdet = ["price feed: %s, poll every %ss" % (s["paper"]["price_feed"], s["paper"]["poll_seconds"]),
            "fill model: %s" % s["paper"]["fill_model"]]
    if engine and os.path.isdir(pdir):
        panel("Paper trading", "ok", "india-paper engine present; ledger in %s" % _rel(pdir, root), pdet)
    else:
        panel("Paper trading", "info" if mode["mode"] == "paper" else "warn",
              "paper mode on: /india-broker records simulated fills locally (india-paper engine not built yet, "
              "REQ-PAPER-01, W4-W6)", pdet)

    panel("Trading rules", "ok" if cfg_source.startswith("trader-in") else "warn",
          "budget %s, max loss %s/trade and %s/day, %s trades/day, entries %s-%s, flat-by %s" % (
              cfg.get("budget"), cfg.get("max_loss_per_trade_inr"), cfg.get("max_daily_loss_inr"),
              cfg.get("max_trades_per_day"), cfg.get("no_entries_before"), cfg.get("no_entries_after"),
              cfg.get("flat_by")), ["from %s" % cfg_source])

    st = connections_storage(s)
    if st["sync_folder"]:
        status, summ = "ok", "archiving to the synced folder %s" % st["archive"]
    elif st["days"]:
        status, summ = "warn", "Google Drive not connected: archiving on the local disk (%s)" % st["archive"]
    else:
        status, summ = "warn", "no archive yet: run india-dashboard/archive.py run (local until Drive is connected)"
    det = ["archive folder from %s" % st["archive_from"]]
    det.append(("days archived: %d, last %s, %s" % (st["days"], st["last"], "verified" if st.get("last_ok") else
                "PROBLEM: %s" % "; ".join(st.get("last_problems") or []))) if st["days"] else "days archived: none yet")
    det.append("Drive target %s: %s" % (st["drive_target"], "drive present" if st["drive_connected"] else
                                        "not available (install Google Drive for desktop, then archive.py migrate)"))
    if st["days"] and not st.get("last_ok"):
        status = "bad"
    panel("Google Drive / archive", status, summ, det)

    sec = ds.secret_status(env)
    panel("Secrets (optional)", "info",
          ", ".join("%s %s" % (k, "set" if v else "not set") for k, v in sec.items()),
          ["values are never read into this page; see docs/configuration.md"])

    tasks = scheduled_tasks()
    if tasks["available"]:
        if tasks["tasks"]:
            panel("Scheduled tasks", "ok", "%d india-trader task(s)" % len(tasks["tasks"]),
                  ["%s  next: %s  status: %s" % (t["name"], t["next_run"], t["status"]) for t in tasks["tasks"]])
        else:
            panel("Scheduled tasks", "warn", "no \\india-trader\\ tasks in Task Scheduler", [])
    else:
        panel("Scheduled tasks", "info", tasks.get("note") or "not available", [])

    stale = [f for f in files if f.get("exists") and f.get("stale")]
    panel("Data health", "ok" if not stale else "warn",
          "all data files fresh" if not stale else "%d stale file(s): %s" % (
              len(stale), ", ".join(f["name"] for f in stale[:5])),
          ["preflight gate active (REQ-DATA-02)"])
    for p in s["_problems"]:
        panel("Settings file", "bad", p)
    return P


# ---------------------------------------------------------------- the server

REDUCE_ONLY_ROUTES = ("/api/controls/stop", "/api/controls/disarm", "/api/controls/alert-seen")


def publish_snapshot(state, out_path, env=None):
    """Sanitize and verify state/report snapshot before atomic write (REQ-UI-05, REQ-UI-10)."""
    from india_core.secrets import scan_text_for_secrets, secret_values
    from india_core.state import atomic_write_json
    secrets_list = secret_values(env)
    raw_text = json.dumps(state, indent=2, default=str, ensure_ascii=False)
    hits = scan_text_for_secrets(raw_text, extra_secrets=secrets_list)
    if hits:
        raise ValueError("snapshot blocked: secret/account patterns matched (%s)" % ", ".join(str(h[0]) for h in hits[:5]))
    atomic_write_json(out_path, state)
    return out_path


def build_private_report_snapshot(working_dir, out_path, settings=None, env=None):
    """Build sanitized private summary snapshot of daily/weekly reports (REQ-UI-10)."""
    s = settings if settings is not None else ds.load(env=env)
    state = collect(s, env=env)
    rep_dir = os.path.join(working_dir, "paper", "reports")
    reports = {}
    if os.path.isdir(rep_dir):
        for fname in sorted(os.listdir(rep_dir))[-5:]:
            if fname.endswith(".md"):
                with open(os.path.join(rep_dir, fname), encoding="utf-8") as fh:
                    reports[fname] = fh.read()
    snap = {
        "generated": state["meta"]["generated"],
        "mode": state["mode"]["mode"],
        "rules": state["rules"],
        "journal_stats": (state.get("journal") or {}).get("stats"),
        "portfolios": state.get("portfolios"),
        "reports": reports,
    }
    return publish_snapshot(snap, out_path, env=env)


def handle_reduce_only_control(path, body_bytes, settings, now_utc=None):
    """Execute risk-reducing control actions matching CLI logging (REQ-UI-06)."""
    if path not in REDUCE_ONLY_ROUTES:
        return 405, {"error": "route not allowed"}
    from india_core.state import append_jsonl, atomic_write_json, atomic_write_text
    now = now_utc or datetime.datetime.now(datetime.timezone.utc)
    stamp = ds.now_ist(now).replace(microsecond=0).isoformat()
    w = settings["_paths"]["working"]
    payload = {}
    if body_bytes:
        try:
            payload = json.loads(body_bytes.decode("utf-8"))
        except ValueError:
            return 400, {"error": "invalid JSON body"}
    reason = str((payload or {}).get("reason") or "dashboard reduce-only control").strip()
    mode_log = os.path.join(w, "live", "mode-log.jsonl")
    if path == "/api/controls/stop":
        sp = os.path.join(w, "STOP")
        atomic_write_text(sp, "%s  %s\n" % (stamp, reason))
        append_jsonl(mode_log, {"at": stamp, "action": "stop", "from": "active", "to": "STOP", "reason": reason, "who": "dashboard"})
        return 200, {"ok": True, "action": "stop", "stop_file": sp}
    if path == "/api/controls/disarm":
        mp = settings["_paths"]["mode_file"]
        old_mode = "paper"
        if os.path.exists(mp):
            d, _ = ds.read_json(mp)
            if isinstance(d, dict):
                old_mode = str(d.get("mode") or "paper")
        atomic_write_json(mp, {"mode": "paper", "paper_enabled": True, "armed_by": "dashboard", "armed_at": stamp, "expires": None, "live_limits": {}, "reason": reason})
        append_jsonl(mode_log, {"at": stamp, "action": "mode_change", "from": old_mode, "to": "paper", "reason": reason, "who": "dashboard"})
        return 200, {"ok": True, "action": "disarm", "mode": "paper"}
    # /api/controls/alert-seen
    alert_id = str((payload or {}).get("id") or "").strip()
    if not alert_id:
        return 400, {"error": "missing alert id"}
    st_path = os.path.join(w, "state", "alerts.json")
    st, _ = ds.read_json(st_path)
    st = st if isinstance(st, dict) else {}
    seen = st.setdefault("seen", {})
    seen[alert_id] = stamp
    atomic_write_json(st_path, st)
    return 200, {"ok": True, "action": "alert-seen", "id": alert_id}


class Handler(BaseHTTPRequestHandler):
    server_version = "india-dashboard/" + VERSION
    settings = None
    allowed_hosts = ()

    def log_message(self, fmt, *args):  # quiet
        pass

    def _send(self, code, body, ctype="application/json; charset=utf-8"):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self'; script-src 'self'; img-src 'self' data:")
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(data)

    def _host_ok(self):
        host = (self.headers.get("Host") or "").lower()
        return host in self.allowed_hosts

    def do_GET(self):
        if not self._host_ok():
            return self._send(403, json.dumps({"error": "host not allowed"}))
        path = self.path.split("?", 1)[0]
        if path == "/api/state":
            try:
                state = collect(self.settings)
                return self._send(200, json.dumps(state, default=str))
            except Exception as e:  # show the problem on the page instead of a blank screen
                return self._send(500, json.dumps({"error": "dashboard failed to read the data: %s" % e}))
        if path == "/api/health":
            return self._send(200, json.dumps({"ok": True, "version": VERSION}))
        if path in STATIC:
            name, ctype = STATIC[path]
            try:
                with open(os.path.join(HERE, name), "rb") as fh:
                    return self._send(200, fh.read(), ctype)
            except OSError:
                return self._send(404, json.dumps({"error": "missing %s" % name}))
        return self._send(404, json.dumps({"error": "not found"}))

    do_HEAD = do_GET

    def _refuse(self):
        self._send(405, json.dumps({"error": "read-only dashboard: only GET"}))

    def do_POST(self):
        if not self._host_ok():
            return self._send(403, json.dumps({"error": "host not allowed"}))
        controls = str((self.settings.get("dashboard") or {}).get("controls") or "read-only").lower()
        path = self.path.split("?", 1)[0]
        if controls != "reduce-only" or path not in REDUCE_ONLY_ROUTES:
            return self._refuse()
        n = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(n) if n > 0 else b""
        code, res = handle_reduce_only_control(path, body, self.settings)
        return self._send(code, json.dumps(res))

    do_PUT = do_DELETE = do_PATCH = do_OPTIONS = _refuse


def make_server(host, port, settings, allow_remote=False):
    if host not in ds.LOOPBACK and not allow_remote:
        raise ValueError("refusing to listen on %s: the dashboard listens on 127.0.0.1 only "
                         "(pass --allow-remote to override, not recommended)" % host)
    handler = type("BoundHandler", (Handler,), {"settings": settings})
    srv = ThreadingHTTPServer((host, port), handler)
    real = srv.server_address[1]
    handler.allowed_hosts = tuple("%s:%d" % (h, real) for h in ("127.0.0.1", "localhost", "[::1]")) + \
        ((host + ":%d" % real,) if allow_remote else ())
    return srv


def main(argv=None):
    ap = argparse.ArgumentParser(description="Local read-only dashboard for the India day-trader skills.")
    ap.add_argument("--host", help="default from settings: 127.0.0.1")
    ap.add_argument("--port", type=int, help="default from settings: 8765")
    ap.add_argument("--allow-remote", action="store_true", help="listen on a non-loopback address (not recommended)")
    ap.add_argument("--open", action="store_true", help="open the browser")
    ap.add_argument("--once", action="store_true", help="print the dashboard data as JSON and exit")
    ap.add_argument("--snapshot", metavar="OUT", help="write verified secret-free state snapshot JSON")
    ap.add_argument("--publish-report", metavar="OUT", help="write verified secret-free private report artifact JSON")
    a = ap.parse_args(argv)
    s = ds.load()
    if a.snapshot:
        publish_snapshot(collect(s), a.snapshot)
        return 0
    if a.publish_report:
        build_private_report_snapshot(s["_paths"]["working"], a.publish_report, settings=s)
        return 0
    if a.once:
        print(json.dumps(collect(s), indent=1, default=str))
        return 0
    host = a.host or s["dashboard"]["host"]
    port = a.port if a.port is not None else int(s["dashboard"]["port"])
    try:
        srv = make_server(host, port, s, a.allow_remote)
    except (ValueError, OSError) as e:
        print("serve.py: %s" % e, file=sys.stderr)
        return 1
    url = "http://%s:%d/" % ("127.0.0.1" if host in ds.LOOPBACK else host, srv.server_address[1])
    print("India day-trader dashboard: %s  (read-only; Ctrl+C to stop)" % url)
    print("In VS Code: Command Palette > \"Simple Browser: Show\" > %s" % url)
    if a.open:
        import webbrowser
        threading.Timer(0.5, lambda: webbrowser.open(url)).start()
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())
