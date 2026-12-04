"""Shared calculations for the market rules already used by the tools."""

import datetime
import json
import math
import os
import re
from decimal import Decimal, ROUND_CEILING, ROUND_FLOOR, ROUND_HALF_UP
from functools import lru_cache, partial
from pathlib import Path

IST_OFFSET = datetime.timedelta(hours=5, minutes=30)
IST = datetime.timezone(IST_OFFSET)

_DIRECTORY = Path(__file__).resolve().parent
_TABLES = json.loads((_DIRECTORY / "market_rules.json").read_text(encoding="utf-8"))
_TABLES["charges"] = json.loads((_DIRECTORY / "charges.json").read_text(encoding="utf-8"))

for _name, _rows in _TABLES.items():
    _dates = [datetime.date.fromisoformat(row["effective_from"]) for row in _rows]
    if not _dates or _dates != sorted(set(_dates)) or len({row["version"] for row in _rows}) != len(_rows):
        raise ValueError("Invalid effective dates or version IDs in market table: " + _name)


@lru_cache(maxsize=512)
def _profile(table, day=None):
    rows = _TABLES[table]
    if day is None:
        return rows[0]  # Undated legacy callers keep the original model.
    if isinstance(day, datetime.date):
        day = day.isoformat()[:10]
    else:
        day = datetime.date.fromisoformat(day[:10]).isoformat()
    return next((row for row in reversed(rows) if day >= row["effective_from"]), rows[0])


def rule_versions(day):
    """Identify the versions selected for an IST trading date."""
    return {name: _profile(name, day)["version"] for name in _TABLES}


def format_rule_versions(versions):
    return ", ".join(versions[key] for key in ("sessions", "pre_open", "ticks", "charges") if versions.get(key))


CAS_START = datetime.date.fromisoformat(_TABLES["sessions"][1]["effective_from"])
CAS_REVISION = datetime.date.fromisoformat(_TABLES["sessions"][2]["effective_from"])
PREOPEN_NEW = datetime.date.fromisoformat(_TABLES["pre_open"][1]["effective_from"])


def to_ist(utc):
    """Convert a UTC datetime to the tools' naive IST representation."""
    if utc.tzinfo is None:
        utc = utc.replace(tzinfo=datetime.timezone.utc)
    return utc.astimezone(IST).replace(tzinfo=None)


def ist_to_utc(local):
    """Convert an IST wall clock datetime to naive UTC."""
    return local.replace(tzinfo=None) - IST_OFFSET


def session_rules(cas, day, *, detailed=False):
    profile = _profile("sessions", day)
    auction = profile.get("auction", {}) if cas is not False else {}
    rules = {key: auction.get(key, profile[key]) for key in (
        "open", "close", "square_off", "flat_by_default", "no_entries_after_default", "bars_5m", "label",
    )}
    rules.update(cas=cas, auction_start=auction.get("auction_start"), auction_end=auction.get("auction_end"),
                 session_version=profile["version"])
    if detailed:
        if cas is None and "unknown_label" in auction:
            rules["label"] = auction["unknown_label"]
        rules.update(strict=rules["close"] < profile["close"], pre_open=_profile("pre_open", day)["window"])
    return rules


detailed_session_rules = partial(session_rules, detailed=True)


def decimal_tick_size(price, *, day=None):
    for upper, tick in _profile("ticks", day)["bands"]:
        if upper is None or price < upper:
            return Decimal(tick)
    raise ValueError("Tick table has no upper band")


def tick_size(price, *, day=None):
    return float(decimal_tick_size(float(price), day=day))


def round_to_tick(price, mode="nearest", tick=None, *, day=None):
    step = int(round((tick or tick_size(price, day=day)) * 100))
    ticks = round(price * 100, 4) / step
    if mode == "down":
        count = math.floor(ticks + 1e-9)
    elif mode == "up":
        count = math.ceil(ticks - 1e-9)
    else:
        count = math.floor(ticks + 0.5)
    return round(count * step / 100, 2)


def round_quote(price, mode="nearest", tick=None, *, tolerance=1e-6, day=None):
    """Preserve the nearest-even rounding used for quotes."""
    step = tick or tick_size(price, day=day)
    ticks = float(price) / step
    if mode == "down":
        count = math.floor(ticks + tolerance)
    elif mode == "up":
        count = math.ceil(ticks - tolerance)
    else:
        count = round(ticks)
    return round(count * step, 2)


def round_scanner_quote(price, mode="nearest", *, day=None):
    """Preserve the scanner's historical circuit-band rounding."""
    step = tick_size(price, day=day)
    ticks = float(price) / step
    if mode == "down":
        count = int(ticks + 1e-9) if ticks >= 0 else -int(-ticks + 1 - 1e-9)
    elif mode == "up":
        count = int(ticks - 1e-9) + (0 if abs(ticks - round(ticks)) < 1e-9 else 1)
    else:
        count = int(round(ticks))
    return round(count * step, 2)


def round_decimal(price, mode="nearest", tick=None, *, day=None):
    step = tick or decimal_tick_size(price, day=day)
    rounding = {"down": ROUND_FLOOR, "up": ROUND_CEILING, "nearest": ROUND_HALF_UP}[mode]
    out = (price / step).quantize(Decimal("1"), rounding=rounding) * step
    if tick is None and mode == "down" and out > 0:
        lower_step = decimal_tick_size(out, day=day)
        if lower_step != step:
            out = (price / lower_step).quantize(Decimal("1"), rounding=rounding) * lower_step
    return out.quantize(Decimal("0.01"))


def charges(buy_value, sell_value, product="MIS", exchange="NSE", *, day=None, square_off=False):
    rates = _profile("charges", day)
    intraday = str(product).upper() != "CNC"
    exch_key = str(exchange).upper()
    turnover = buy_value + sell_value
    brokerage = (sum(min(rates["brokerage_cap"], rates["brokerage_rate"] * v)
                     for v in (buy_value, sell_value) if v > 0) if intraday else 0.0)
    stt = rates["stt_mis_sell"] * sell_value if intraday else rates["stt_cnc"] * turnover
    exch = rates["exchange_rates"].get(exch_key, rates["exchange_rates"]["NSE"]) * turnover
    ipft_rates = rates.get("ipft_rates") or {}
    ipft = ipft_rates.get(exch_key, ipft_rates.get("NSE", 0.0)) * turnover
    sebi = rates["sebi_rate"] * turnover
    stamp = rates["stamp_mis_buy" if intraday else "stamp_cnc_buy"] * buy_value
    dp = (rates.get("dp_sell_charge", 0.0) if (not intraday and sell_value > 0) else 0.0)
    sq_fee = (rates.get("auto_square_off_fee", 0.0) if (intraday and square_off) else 0.0)
    gst = rates["gst_rate"] * (brokerage + exch + ipft + sebi + dp + sq_fee)
    parts = {"brokerage": brokerage, "stt": stt, "exchange": exch,
             "sebi": sebi, "stamp": stamp, "gst": gst}
    if "ipft_rates" in rates:
        parts["ipft"] = ipft
    if dp > 0:
        parts["dp"] = dp
    if sq_fee > 0:
        parts["square_off"] = sq_fee
    return dict({key: round(value, 2) for key, value in parts.items()},
                total=round(sum(parts.values()), 2))


def resolve_flat_by(value, rules):
    """Resolve the default or clamp an explicit time to a safe session limit."""
    v = str(value or "auto").strip()
    if v.lower() == "auto":
        return rules["flat_by_default"], None
    if not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", v):
        return rules["flat_by_default"], "flat_by %r is not HH:MM: using %s" % (value, rules["flat_by_default"])
    if v >= rules["square_off"]:
        return rules["flat_by_default"], ("flat_by %s is at or after Zerodha's %s MIS square-off for this stock: "
                                          "using %s" % (v, rules["square_off"], rules["flat_by_default"]))
    return v, None


def check_rule_freshness(as_of=None, max_age_days=35):
    """Check that dated core/paper rule tables have checked_on within `max_age_days` (REQ-MAINT-03)."""
    ref = as_of or datetime.date.today()
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    candidates = [
        ("market_rules", os.path.join(os.path.dirname(os.path.abspath(__file__)), "market_rules.json")),
        ("charges", os.path.join(os.path.dirname(os.path.abspath(__file__)), "charges.json")),
        ("data_sources", os.path.join(os.path.dirname(os.path.abspath(__file__)), "data_sources.json")),
        ("fillmodel", os.path.join(root, "india-paper", "fillmodel.json")),
    ]
    stale = []
    checked = {}
    for name, path in candidates:
        if not os.path.exists(path):
            stale.append("%s: missing" % name)
            continue
        with open(path, encoding="utf-8") as fh:
            doc = json.load(fh)
        dates = []

        def _collect_checked(obj):
            if isinstance(obj, dict):
                if obj.get("checked_on"):
                    dates.append(str(obj["checked_on"]))
                for val in obj.values():
                    if isinstance(val, (list, dict)):
                        _collect_checked(val)
            elif isinstance(obj, list):
                for item in obj:
                    _collect_checked(item)

        _collect_checked(doc)
        latest = max(dates) if dates else None
        checked[name] = latest
        if not latest:
            stale.append("%s: missing checked_on" % name)
        else:
            age = (ref - datetime.date.fromisoformat(latest)).days
            if age > max_age_days:
                stale.append("%s: checked_on %s is %d days old (> %d)" % (name, latest, age, max_age_days))
    return {"ok": not stale, "checked_on": checked, "stale": stale}


def guard_stop_update(current_stop, new_stop=None, *, entry=None, last_price=None, auto_breakeven_1r=False):
    """Enforce long-side stop ratchet: never move a stop down; optional break-even after +1R (REQ-EDGE-02)."""
    cur = float(current_stop)
    if new_stop is not None:
        nxt = float(new_stop)
        if nxt < cur - 1e-9:
            raise ValueError("stop refused: new stop %.2f is below current long stop %.2f" % (nxt, cur))
        return round(nxt, 2)
    if auto_breakeven_1r and entry is not None and last_price is not None:
        ent = float(entry)
        risk = ent - cur
        if risk > 0 and float(last_price) >= ent + risk - 1e-9:
            return round(max(cur, ent), 2)
    return round(cur, 2)


