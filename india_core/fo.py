"""Parse NSE F&O underlyings and resolve CAS status with local overrides."""

import csv
import datetime
import io
import os
import re
import tempfile
import time

FO_LIST_URL = "https://nsearchives.nseindia.com/content/fo/fo_mktlots.csv"
_INDEXES = {"NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY", "NIFTYNXT50", "NIFTYFPI"}
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


def parse_fo_list(text, *, csv_format=False):
    lines = [line.strip() for line in text.lstrip("\ufeff").splitlines() if line.strip()]
    if csv_format or (lines and "," in lines[0] and lines[0].upper().startswith("UNDERLYING")):
        symbols = set()
        for row in csv.reader(io.StringIO("\n".join(lines))):
            if len(row) < 2:
                continue
            underlying, symbol = row[0].strip().upper(), row[1].strip().upper()
            if (symbol and symbol != "SYMBOL" and symbol not in _INDEXES
                    and underlying != "UNDERLYING" and not underlying.startswith("NIFTY")):
                symbols.add(symbol)
        return symbols
    return {line.split(",", 1)[0].strip().upper() for line in lines if not line.startswith("#")}


def read_fo_list(path):
    """Return (symbols, date string), with None for a missing or undated cache."""
    if not path:
        return None, None
    path = os.fspath(path)
    try:
        with open(path, encoding="utf-8-sig", errors="replace") as stream:
            text = stream.read()
    except FileNotFoundError:
        return None, None
    is_csv = path.lower().endswith(".csv") or text.lstrip().upper().startswith("UNDERLYING,")
    fields = [os.path.basename(path)] if is_csv else [line for line in text.splitlines() if line.lstrip().startswith("#")]
    for field in fields:
        match = _DATE.search(field)
        if match:
            try:
                when = datetime.date.fromisoformat(match.group()).isoformat()
            except ValueError:
                continue
            return parse_fo_list(text, csv_format=is_csv), when
    return parse_fo_list(text, csv_format=is_csv), None


def write_fo_list(path, symbols, day, suffix=""):
    """Publish an entire cache file at once, even if two tools refresh it."""
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=directory,
                                         prefix=".fo-list-", suffix=".tmp", delete=False) as stream:
            tmp = stream.name
            stream.write("# fetched %s%s\n" % (day, suffix))
            stream.write("\n".join(sorted(symbols)) + "\n")
        os.replace(tmp, path)
    finally:
        if tmp and os.path.exists(tmp):
            os.unlink(tmp)


def refresh_fo_list(path, fetch_text=None):
    """Weekly cache policy shared by the entry and exit tools."""
    today = datetime.date.today()
    try:
        cached, date = read_fo_list(path)
        age = None
        if cached:
            age = ((today - datetime.date.fromisoformat(date)).days * 86400
                   if date else time.time() - os.path.getmtime(path))
    except (OSError, ValueError):
        cached, age = None, None
    if cached and (fetch_text is None or age <= 7 * 86400):
        return cached, ""
    if fetch_text is None:
        return None, "no F&O list (%s) offline: using the stricter CAS rules" % path
    try:
        fresh = parse_fo_list(fetch_text(FO_LIST_URL), csv_format=True)
        if not fresh:
            raise OSError("empty list")
    except OSError as exc:
        if cached:
            return cached, "NSE's F&O list did not refresh (%s): using the cached one" % exc
        return None, "NSE's F&O list did not load (%s): using the stricter CAS rules" % exc
    if path:
        try:
            write_fo_list(path, fresh, today, " from " + FO_LIST_URL)
        except OSError:
            pass
    return fresh, ""


def configured_cas(symbol, config, *, prefer_included=False):
    symbol = str(symbol or "").upper()
    config = config if isinstance(config, dict) else {}
    rules = (("non_cas_symbols", False), ("cas_symbols_extra", True))
    if prefer_included:
        rules = rules[::-1]
    for key, value in rules:
        if symbol in {str(item).upper() for item in config.get(key) or []}:
            return value, key
    return None, None


def cas_status(symbol, plan=None, cfg=None, fo=None, flag=None):
    """Resolve CAS from a flag, a recorded plan, local overrides, or the list."""
    if flag in ("yes", "no"):
        return flag == "yes", "--cas %s" % flag
    if isinstance(plan, dict) and isinstance(plan.get("cas"), bool):
        return plan["cas"], "the plan"
    value, key = configured_cas(symbol, cfg)
    if key:
        return value, key + " in the config"
    if fo is not None:
        return str(symbol or "").upper() in fo, "the NSE F&O list"
    return None, "unknown (no F&O list): the stricter CAS rules apply"


def parse_cas_flag(flag):
    text = str(flag or "").strip().lower()
    if text in ("yes", "y", "true", "1"):
        return "yes"
    if text in ("no", "n", "false", "0"):
        return "no"
    if text in ("auto", ""):
        return None
    raise ValueError("--cas is yes, no or auto, not %r" % flag)
