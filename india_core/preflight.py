"""Shared preflight gate before every new entry (REQ-DATA-02)."""

import argparse
import datetime
import json
import os
import sys

from india_core.calendar import NSE_HOLIDAYS_2026, parse_holidays, trading_day
from india_core.market import ist_to_utc, session_rules, tick_size, to_ist
from india_core.paths import work_path
from india_core.provenance import validate_provenance
from india_core.state import append_jsonl

DEFAULT_BROKER_MAX_AGE_S = 10
DEFAULT_OTHER_MAX_AGE_S = 90
DEFAULT_MAX_TICK_DIFF = 2


def _parse_dt_utc(value):
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return datetime.datetime.utcfromtimestamp(float(value))
    if isinstance(value, datetime.datetime):
        if value.tzinfo is None:
            return value
        return value.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    text = str(value).strip()
    if not text:
        return None
    try:
        dt = datetime.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        return ist_to_utc(dt)
    return dt.astimezone(datetime.timezone.utc).replace(tzinfo=None)


def check_bars_sequence(bars, *, interval_seconds=300, max_missing_bars=0):
    """Verify bar timestamps are strictly increasing with no duplicates or unexpected gaps."""
    if not bars:
        return []
    reasons = []
    prev_t = None
    for idx, bar in enumerate(bars):
        raw_t = bar.get("t") if isinstance(bar, dict) else bar
        if raw_t is None and isinstance(bar, dict):
            raw_t = bar.get("timestamp") or bar.get("time")
        dt = _parse_dt_utc(raw_t)
        if dt is None:
            reasons.append("bars: bar %d has unreadable timestamp %r" % (idx, raw_t))
            continue
        if prev_t is not None:
            if dt == prev_t:
                reasons.append("bars: duplicate bar timestamp %s" % dt.isoformat())
            elif dt < prev_t:
                reasons.append("bars: out-of-order bar timestamp %s < %s" % (dt.isoformat(), prev_t.isoformat()))
            elif interval_seconds and max_missing_bars is not None:
                gap = (dt - prev_t).total_seconds()
                if gap > interval_seconds * (max_missing_bars + 1) + 1:
                    # Ignore overnight session gaps cleanly (same IST date check)
                    if to_ist(dt).date() == to_ist(prev_t).date():
                        reasons.append("bars: missing bar gap of %ds at %s" % (int(gap), dt.isoformat()))
        prev_t = dt
    return reasons


def run_preflight(
    *,
    symbol,
    kind="entry",
    now_utc=None,
    cas=True,
    holidays=None,
    quote_time=None,
    quote_source="yahoo",
    max_quote_age_s=None,
    bars=None,
    interval_seconds=300,
    max_missing_bars=0,
    instrument=None,
    expected_instrument=None,
    broker_day=None,
    require_today_instrument=False,
    events=None,
    allow_event=False,
    yahoo_price=None,
    broker_price=None,
    max_tick_diff=DEFAULT_MAX_TICK_DIFF,
    turnover=None,
    min_turnover=None,
    provenance=None,
    require_provenance=False,
):
    """Run all preflight checks. New entries require PASS; exits are never blocked."""
    now_utc = now_utc or datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0, tzinfo=None)
    now_ist = to_ist(now_utc)
    today = now_ist.date().isoformat()
    sym = str(symbol or "").strip().upper()
    kind_norm = str(kind or "entry").strip().lower()
    reasons = []
    warnings = []
    checks = {}

    # 1. Provenance check if requested
    if require_provenance or provenance is not None:
        ok_prov, missing_prov = validate_provenance(provenance, allow_null_token=True)
        checks["provenance"] = ok_prov
        if not ok_prov:
            reasons.append("provenance: missing fields %s" % ", ".join(missing_prov))

    # 2. Session, holiday, and closing auction check
    hol = dict(NSE_HOLIDAYS_2026)
    if holidays:
        hol.update(holidays)
    is_open_day, closed_why = trading_day(now_ist.date(), hol)
    rules = session_rules(cas, today)
    hm_now = now_ist.strftime("%H:%M")
    session_ok = True
    if not is_open_day:
        session_ok = False
        reasons.append("session: market closed today (%s)" % closed_why)
    elif hm_now < rules["open"]:
        session_ok = False
        reasons.append("session: market not open yet (%s IST < %s)" % (hm_now, rules["open"]))
    elif hm_now >= rules["close"]:
        session_ok = False
        if rules.get("auction_start") and hm_now <= (rules.get("auction_end") or "15:40"):
            reasons.append("session: closing auction window (%s IST, continuous ended %s)" % (hm_now, rules["close"]))
        else:
            reasons.append("session: market closed (%s IST >= %s)" % (hm_now, rules["close"]))
    checks["session"] = session_ok

    # 3. Quote age check
    src_low = str(quote_source or "").strip().lower()
    limit_s = max_quote_age_s
    if limit_s is None:
        limit_s = DEFAULT_BROKER_MAX_AGE_S if src_low.startswith("broker") or src_low.startswith("kite") else DEFAULT_OTHER_MAX_AGE_S
    quote_ok = True
    if quote_time is not None:
        qt = _parse_dt_utc(quote_time)
        if qt is None:
            quote_ok = False
            reasons.append("stale quote: unreadable timestamp %r" % quote_time)
        else:
            age_s = (now_utc - qt).total_seconds()
            if age_s < -5:
                quote_ok = False
                reasons.append("stale quote: quote timestamp is in the future by %ds" % int(-age_s))
            elif age_s > limit_s:
                quote_ok = False
                reasons.append("stale quote: %s quote age %ds exceeds %ds limit" % (quote_source, int(age_s), int(limit_s)))
    elif max_quote_age_s is not None:
        quote_ok = False
        reasons.append("stale quote: missing quote timestamp")
    checks["quote_fresh"] = quote_ok

    # 4. Bar ordering, duplicates, missing bars
    bar_reasons = check_bars_sequence(bars, interval_seconds=interval_seconds, max_missing_bars=max_missing_bars)
    checks["bars"] = len(bar_reasons) == 0
    reasons.extend(bar_reasons)

    # 5. Instrument identity and tradability
    inst_ok = True
    if instrument is not None or expected_instrument is not None:
        inst = instrument or {}
        exp = expected_instrument or {}
        inst_sym = str(inst.get("symbol") or inst.get("tradingsymbol") or "").strip().upper()
        inst_exch = str(inst.get("exchange") or "").strip().upper()
        inst_series = str(inst.get("series") or "").strip().upper()
        inst_token = inst.get("token") if inst.get("token") is not None else inst.get("instrument_token")
        if exp.get("symbol") and inst_sym != str(exp["symbol"]).strip().upper():
            inst_ok = False
            reasons.append("instrument mismatch: expected symbol %s, got %s" % (exp["symbol"], inst_sym or "missing"))
        elif sym and inst_sym and inst_sym != sym:
            inst_ok = False
            reasons.append("instrument mismatch: expected symbol %s, got %s" % (sym, inst_sym))
        if exp.get("exchange") and inst_exch != str(exp["exchange"]).strip().upper():
            inst_ok = False
            reasons.append("instrument mismatch: expected exchange %s, got %s" % (exp["exchange"], inst_exch or "missing"))
        if exp.get("token") is not None and str(inst_token) != str(exp["token"]):
            inst_ok = False
            reasons.append("instrument mismatch: expected token %s, got %s" % (exp["token"], inst_token))
        if inst_series and inst_series != "EQ":
            inst_ok = False
            reasons.append("instrument: series %s is not EQ" % inst_series)
        if inst.get("tradable") is False:
            inst_ok = False
            reasons.append("instrument: symbol %s is marked non-tradable" % (inst_sym or sym))
        if inst.get("asm") or inst.get("gsm"):
            inst_ok = False
            reasons.append("instrument: %s is under ASM/GSM surveillance" % (inst_sym or sym))
    checks["instrument"] = inst_ok

    # 6. Today's circuit limits and tick from broker (not yesterday's file)
    band_ok = True
    if broker_day is not None and str(broker_day)[:10] != today:
        band_ok = False
        reasons.append("stale band file: broker instrument limits are from %s, not today %s" % (broker_day, today))
    elif require_today_instrument and (instrument is None or broker_day is None):
        band_ok = False
        reasons.append("stale band file: today's broker instrument limits are missing")
    if instrument and isinstance(instrument, dict):
        tick_val = instrument.get("tick") if instrument.get("tick") is not None else instrument.get("tick_size")
        if tick_val is not None and float(tick_val) <= 0:
            band_ok = False
            reasons.append("instrument: invalid tick size %r" % tick_val)
    checks["circuit_and_tick"] = band_ok

    # 7. Corporate event today unless allowed
    event_ok = True
    for ev in (events or []):
        if not isinstance(ev, dict):
            continue
        ev_sym = str(ev.get("symbol") or sym).strip().upper()
        ev_date = str(ev.get("date") or "")[:10]
        if ev_sym == sym and ev_date == today and not allow_event and not ev.get("allowed"):
            event_ok = False
            kind_txt = ev.get("type") or ev.get("event") or "corporate event"
            reasons.append("corporate event today: %s on %s (%s)" % (sym, today, kind_txt))
    checks["events"] = event_ok

    # 8. Yahoo vs broker price agreement within max_tick_diff ticks
    agree_ok = True
    if yahoo_price is not None and broker_price is not None:
        yp, bp = float(yahoo_price), float(broker_price)
        t_step = float((instrument or {}).get("tick") or (instrument or {}).get("tick_size") or tick_size(bp, day=today))
        diff = abs(yp - bp)
        if diff > max_tick_diff * t_step + 1e-9:
            agree_ok = False
            reasons.append(
                "source disagreement: Yahoo %.2f and broker %.2f differ by %.2f (> %d ticks of %.2f)"
                % (yp, bp, diff, max_tick_diff, t_step)
            )
    checks["source_agreement"] = agree_ok

    # 9. Liquidity check if provided
    liq_ok = True
    if min_turnover is not None and turnover is not None and float(turnover) < float(min_turnover):
        liq_ok = False
        reasons.append("liquidity: turnover %.0f is below minimum %.0f" % (float(turnover), float(min_turnover)))
    checks["liquidity"] = liq_ok

    if kind_norm == "exit":
        warnings.extend(reasons)
        reasons = []

    verdict = "PASS" if not reasons else "BLOCK"
    return {
        "symbol": sym,
        "kind": kind_norm,
        "date": today,
        "checked_at": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "verdict": verdict,
        "reasons": reasons,
        "warnings": warnings,
        "checks": checks,
    }


def log_preflight(log_path, result):
    if log_path:
        append_jsonl(log_path, result)


def latest_preflight(log_path, symbol, today):
    """Return the latest preflight record for (symbol, today) from preflight.jsonl, or None."""
    if not log_path or not os.path.exists(log_path):
        return None
    sym = str(symbol or "").strip().upper()
    found = None
    with open(log_path, encoding="utf-8") as fh:
        for line in fh:
            s = line.strip()
            if not s:
                continue
            try:
                rec = json.loads(s)
            except ValueError:
                continue
            if str(rec.get("symbol", "")).upper() == sym and rec.get("date") == today:
                found = rec
    return found


def main(argv=None):
    ap = argparse.ArgumentParser(description="Run market-data preflight check (india_core).")
    ap.add_argument("--symbol", required=True)
    ap.add_argument("--kind", default="entry", choices=["entry", "exit"])
    ap.add_argument("--now", help="IST time YYYY-MM-DD HH:MM")
    ap.add_argument("--quote-time", help="ISO quote timestamp")
    ap.add_argument("--quote-source", default="yahoo")
    ap.add_argument("--max-age", type=int, help="max quote age seconds")
    ap.add_argument("--yahoo-price", type=float)
    ap.add_argument("--broker-price", type=float)
    ap.add_argument("--broker-day")
    ap.add_argument("--holidays", default=work_path("holidays.json"))
    ap.add_argument("--log", default=work_path("state/preflight.jsonl"))
    ap.add_argument("--no-log", action="store_true")
    a = ap.parse_args(argv)
    now_utc = _parse_dt_utc(a.now) if a.now else None
    holidays = None
    if a.holidays and os.path.exists(a.holidays):
        try:
            with open(a.holidays, encoding="utf-8") as fh:
                holidays = parse_holidays(json.load(fh))
        except (OSError, ValueError):
            holidays = None
    res = run_preflight(
        symbol=a.symbol,
        kind=a.kind,
        now_utc=now_utc,
        holidays=holidays,
        quote_time=a.quote_time,
        quote_source=a.quote_source,
        max_quote_age_s=a.max_age,
        yahoo_price=a.yahoo_price,
        broker_price=a.broker_price,
        broker_day=a.broker_day,
    )
    if not a.no_log:
        log_preflight(a.log, res)
    print(json.dumps(res, indent=2, ensure_ascii=False))
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
