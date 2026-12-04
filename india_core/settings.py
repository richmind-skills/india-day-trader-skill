"""Shared settings loader with environment overrides and safe defaults.

Reads config/settings.json (template: config/settings.example.json) over safe defaults,
expands %VAR% / $VAR / ~ paths, lets TRADER_IN and TRADER_ARCHIVE override folders,
validates settings, and falls back to safe paper defaults on broken files.
"""

import copy
import datetime
import json
import os
import re

from india_core.market import IST
from india_core.paths import archive_directory, is_sync_folder, working_directory

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOOPBACK = ("127.0.0.1", "localhost", "::1")
VALID_PRICE_FEEDS = ("kite-mcp", "yahoo", "kite-ticker")
VALID_CONTROLS = ("read-only", "reduce-risk")

DEFAULTS = {
    "broker": {
        "name": "zerodha",
        "connection": "kite-mcp",
        "mcp_url": "https://mcp.kite.trade/mcp",
        "order_tools_need_approval": True,
        "kite_connect": {
            "enabled": False,
            "api_key_env": "KITE_API_KEY",
            "api_secret_env": "KITE_API_SECRET",
            "access_token_file": "%LOCALAPPDATA%/india-trader/kite_token.json",
        },
    },
    "paper": {
        "enabled": True,
        "engine": "india-paper",
        "price_feed": "kite-mcp",
        "poll_seconds": 60,
        "fill_model": "india-paper/fillmodel.json",
        "ledger_dir": "trader-in/paper",
        "record_tape": True,
        "tape_dir": "trader-in/tape",
    },
    "mode_file": "trader-in/mode.json",
    "storage": {
        "working_dir": "trader-in",
        "archive_dir": "~/india-trader/archive",
        "drive_archive_dir": "G:/My Drive/india-trader/archive",
        "archive_after": "16:00",
        "keep_local_days": 30,
    },
    "dashboard": {
        "host": "127.0.0.1",
        "port": 8765,
        "refresh_seconds": 10,
        "controls": "read-only",
        "snapshot": {"enabled": False, "target": "private-artifact", "every_minutes": 60},
    },
    "notifications": {
        "channel": "windows-popup",
        "telegram_bot_token_env": "TELEGRAM_BOT_TOKEN",
        "telegram_chat_id_env": "TELEGRAM_CHAT_ID",
    },
}


class SettingsError(Exception):
    pass


def _merge(base, extra):
    out = copy.deepcopy(base)
    for k, v in (extra or {}).items():
        if str(k).startswith("_"):
            continue
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


def expand(path, root=ROOT, env=None):
    """%VAR%, $VAR and ~ expanded; a relative path is taken from the repo root."""
    env = os.environ if env is None else env
    text = str(path)

    def sub(m):
        name = m.group(1) or m.group(2)
        return env.get(name, m.group(0))

    text = re.sub(r"%([A-Za-z_][A-Za-z0-9_]*)%|\$\{?([A-Za-z_][A-Za-z0-9_]*)\}?", sub, text)
    if text.startswith("~"):
        home = env.get("USERPROFILE") or env.get("HOME") or os.path.expanduser("~")
        text = home + text[1:]
    if not os.path.isabs(text):
        text = os.path.join(root, text)
    return os.path.normpath(text)


def _validate(s, problems):
    if not isinstance(s.get("paper"), dict):
        problems.append("paper settings invalid: reset to safe defaults")
        s["paper"] = copy.deepcopy(DEFAULTS["paper"])
    if s["paper"].get("enabled") is not True:
        problems.append("paper.enabled must stay true (paper is always on): reset to true")
        s["paper"]["enabled"] = True
    if s["paper"].get("price_feed") not in VALID_PRICE_FEEDS:
        problems.append("paper.price_feed %r unsupported: using kite-mcp" % s["paper"].get("price_feed"))
        s["paper"]["price_feed"] = DEFAULTS["paper"]["price_feed"]
    if not isinstance(s.get("dashboard"), dict):
        problems.append("dashboard settings invalid: reset to safe defaults")
        s["dashboard"] = copy.deepcopy(DEFAULTS["dashboard"])
    if s["dashboard"].get("controls") not in VALID_CONTROLS:
        problems.append("dashboard.controls %r invalid: using read-only" % s["dashboard"].get("controls"))
        s["dashboard"]["controls"] = "read-only"


def load(root=ROOT, env=None, path=None):
    """Return settings with '_paths' (absolute folders) and '_problems' (validation errors)."""
    env = os.environ if env is None else env
    path = path or os.path.join(root, "config", "settings.json")
    problems, source = [], "defaults (config/settings.json not found)"
    data = {}
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as fh:
                data = json.load(fh)
            if not isinstance(data, dict):
                raise ValueError("not a JSON object")
            source = os.path.relpath(path, root)
        except (OSError, ValueError) as e:
            problems.append("config/settings.json could not be read (%s): safe defaults used" % e)
            data, source = {}, "defaults (config/settings.json unreadable)"
    s = _merge(DEFAULTS, data)
    _validate(s, problems)
    working = working_directory(env, default=s["storage"]["working_dir"], allow_sync=True)
    archive = archive_directory(env, default=s["storage"]["archive_dir"])
    working_abs = expand(working, root, env)
    mode_file = str(s["mode_file"]).replace("\\", "/")
    mode_abs = (
        os.path.join(working_abs, mode_file[len("trader-in/"):])
        if mode_file.startswith("trader-in/")
        else expand(mode_file, root, env)
    )
    s["_paths"] = {
        "root": root,
        "working": working_abs,
        "archive": expand(archive, root, env),
        "drive": expand(s["storage"]["drive_archive_dir"], root, env),
        "mode_file": os.path.normpath(mode_abs),
        "token_file": expand(s["broker"]["kite_connect"]["access_token_file"], root, env),
    }
    s["_source"] = source
    s["_archive_from"] = "TRADER_ARCHIVE" if env.get("TRADER_ARCHIVE") else "settings"
    s["_problems"] = problems
    if is_sync_folder(s["_paths"]["working"]):
        problems.append(
            "the working folder %s is inside a synced folder (Drive, OneDrive, Dropbox): keep "
            "trader-in on the local disk" % s["_paths"]["working"]
        )
    return s


def now_ist(now_utc=None):
    now_utc = now_utc or datetime.datetime.now(datetime.timezone.utc)
    return now_utc.astimezone(IST)


def file_info(path, now_utc=None, stale_minutes=None):
    """Exists, modified time in IST, age in seconds, stale flag."""
    now_utc = now_utc or datetime.datetime.now(datetime.timezone.utc)
    if not os.path.exists(path):
        return {"exists": False, "path": path}
    mtime = datetime.datetime.fromtimestamp(os.path.getmtime(path), datetime.timezone.utc)
    age = max(0, int((now_utc - mtime).total_seconds()))
    info = {
        "exists": True,
        "path": path,
        "modified": mtime.astimezone(IST).strftime("%Y-%m-%d %H:%M:%S"),
        "age_s": age,
        "size": os.path.getsize(path) if os.path.isfile(path) else None,
    }
    if stale_minutes is not None:
        info["stale_minutes"] = stale_minutes
        info["stale"] = age > stale_minutes * 60
    return info


def read_json(path):
    """(data, error): never raises."""
    try:
        with open(path, encoding="utf-8") as fh:
            return json.load(fh), None
    except FileNotFoundError:
        return None, "missing"
    except (OSError, ValueError) as e:
        return None, "unreadable: %s" % e
