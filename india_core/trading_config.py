"""Validate the trading mode at the boundary where tools read their rules."""

import datetime
import json
import os


def paper_mode(config):
    if not isinstance(config, dict):
        raise ValueError("trading config must be a JSON object")
    paper = config.get("paper", True)
    if type(paper) is not bool:
        raise ValueError('trading config "paper" must be the JSON boolean true or false')
    return paper


def validate_live_adapter(config):
    """Refuse configs that enable a live order adapter alongside paper mode."""
    paper = paper_mode(config)
    adapter = str(config.get("order_adapter") or "").strip().lower()
    live_flag = config.get("live_order_adapter") is True or config.get("live_adapter") is True
    if paper and (live_flag or adapter in ("live", "kite-live", "broker-live")):
        raise ValueError("live order adapter cannot be enabled with paper config")
    return config


def _load_json_object(path, label):
    try:
        with open(path, encoding="utf-8-sig") as stream:
            doc = json.load(stream)
    except (OSError, ValueError) as exc:
        raise ValueError("cannot read %s %s: %s" % (label, path, exc)) from exc
    if not isinstance(doc, dict):
        raise ValueError("%s %s must be a JSON object" % (label, path))
    return doc


def validate_lane_files(directory):
    """Ensure config.paper.json and config.live.json never claim the same lane."""
    if not directory or not os.path.isdir(directory):
        return
    paper_path = os.path.join(directory, "config.paper.json")
    live_path = os.path.join(directory, "config.live.json")
    paper_cfg = None
    live_cfg = None
    if os.path.exists(paper_path):
        paper_cfg = _load_json_object(paper_path, "paper config")
        if paper_mode(paper_cfg) is not True:
            raise ValueError("config.paper.json claims live mode (paper=false); paper and live configs cannot claim the same lane")
        validate_live_adapter(paper_cfg)
    if os.path.exists(live_path):
        live_cfg = _load_json_object(live_path, "live config")
        if "paper" not in live_cfg or paper_mode(live_cfg) is not False:
            raise ValueError("config.live.json claims paper mode (must set \"paper\": false); paper and live configs cannot claim the same lane")
        validate_live_adapter(live_cfg)
    if paper_cfg is not None and live_cfg is not None and paper_mode(paper_cfg) == paper_mode(live_cfg):
        raise ValueError("config.paper.json and config.live.json claim the same lane")


def read_trading_config(path, *, lane=None):
    if not path:
        if lane == "live":
            raise ValueError("live config missing; safe fallback is paper")
        return {}
    directory = os.path.dirname(os.path.abspath(path))
    validate_lane_files(directory)
    base = os.path.basename(path)
    target = path
    if lane == "paper":
        paper_path = os.path.join(directory, "config.paper.json")
        if os.path.exists(paper_path):
            target = paper_path
        elif not os.path.exists(target):
            raise ValueError("paper config %s is missing; safe fallback is paper" % target)
    elif lane == "live":
        live_path = os.path.join(directory, "config.live.json")
        if os.path.exists(live_path):
            target = live_path
        elif base != "config.live.json" or not os.path.exists(target):
            raise ValueError("live config %s is missing; safe fallback is paper" % live_path)
    if not os.path.exists(target):
        if base in ("config.paper.json", "config.live.json"):
            raise ValueError("trading config %s is missing; safe fallback is paper" % target)
        paper_path = os.path.join(directory, "config.paper.json")
        if base == "config.json" and os.path.exists(paper_path):
            target = paper_path
        else:
            return {}
    config = _load_json_object(target, "trading config")
    is_paper = paper_mode(config)
    target_base = os.path.basename(target)
    if (lane == "paper" or target_base == "config.paper.json") and not is_paper:
        raise ValueError("paper config %s cannot set paper=false" % target)
    if (lane == "live" or target_base == "config.live.json") and ("paper" not in config or is_paper):
        raise ValueError("live config %s must set \"paper\": false" % target)
    validate_live_adapter(config)
    return config


def _parse_expiry_utc(text):
    if not text or not isinstance(text, str):
        return None
    try:
        dt = datetime.datetime.fromisoformat(text.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=datetime.timezone(datetime.timedelta(hours=5, minutes=30)))
    return dt.astimezone(datetime.timezone.utc).replace(tzinfo=None)


def live_lane_status(config_path, config, now_utc=None):
    """Return (armed_live, lane_name). Invalid, expired, paper or shadow state fails closed to non-executable."""
    if paper_mode(config):
        return False, "paper"
    directory = os.path.dirname(os.path.abspath(config_path)) if config_path else ""
    mode_path = os.path.join(directory, "mode.json") if directory else ""
    if mode_path and os.path.exists(mode_path):
        try:
            with open(mode_path, encoding="utf-8-sig") as stream:
                doc = json.load(stream)
        except (OSError, ValueError):
            return False, "paper"
        if not isinstance(doc, dict):
            return False, "paper"
        mode = str(doc.get("mode") or "").strip().lower()
        if mode not in ("paper", "shadow", "live"):
            return False, "paper"
        if mode == "paper":
            return False, "paper"
        exp = _parse_expiry_utc(doc.get("expires"))
        if doc.get("expires") is not None and exp is None:
            return False, "paper"
        ref_now = now_utc or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
        if exp is not None and ref_now > exp:
            return False, "paper"
        if mode == "shadow":
            return False, "shadow"
        return True, "live"
    return True, "live"


def validate_artifact_mode(artifact, config, label):
    """Keep paper and live artifacts from crossing modes."""
    if artifact is None:
        return
    paper = paper_mode(config)
    if not isinstance(artifact, dict) or "paper" not in artifact:
        if not paper:
            raise ValueError("%s has no paper/live marker. Regenerate it with the live config." % label)
        return
    artifact_mode = artifact["paper"]
    if type(artifact_mode) is not bool or artifact_mode is not paper:
        raise ValueError("%s paper/live mode does not match the trading config. Regenerate it in the active mode." % label)


def validate_mcp_config(doc):
    """Reject unpinned/floating npx transport packages such as unversioned mcp-remote (REQ-BRD-04)."""
    import re
    servers = (doc or {}).get("mcpServers") if isinstance(doc, dict) else None
    if not isinstance(servers, dict):
        raise ValueError("mcpServers must be a JSON object")
    for name, srv in servers.items():
        if not isinstance(srv, dict):
            continue
        cmd = str(srv.get("command") or "").strip()
        args = [str(x) for x in (srv.get("args") or [])]
        if cmd == "npx":
            for arg in args:
                if arg == "mcp-remote" or arg.startswith("mcp-remote@latest") or arg.startswith("mcp-remote@^") or arg.startswith("mcp-remote@~"):
                    raise ValueError("MCP server %s uses unpinned mcp-remote (%s); pin an exact reviewed version" % (name, arg))
                if arg.startswith("mcp-remote@") and not re.fullmatch(r"mcp-remote@\d+\.\d+\.\d+", arg):
                    raise ValueError("MCP server %s uses non-exact mcp-remote version (%s)" % (name, arg))
    return True


def read_mode_file(working_dir, now_utc=None):
    """Read mode.json fail-closed: missing, invalid, or expired returns mode='paper' (REQ-TOG-02, REQ-TOG-07)."""
    mode_path = os.path.join(working_dir, "mode.json")
    default = {"mode": "paper", "paper_enabled": True, "live_limits": {}, "expired": False}
    if not os.path.exists(mode_path):
        return default
    try:
        with open(mode_path, encoding="utf-8-sig") as stream:
            doc = json.load(stream)
    except (OSError, ValueError):
        return dict(default, reason="unreadable mode.json")
    if not isinstance(doc, dict):
        return dict(default, reason="invalid mode.json type")
    mode = str(doc.get("mode") or "").strip().lower()
    if mode not in ("paper", "shadow", "live"):
        return dict(default, reason="unknown mode %r" % doc.get("mode"))
    exp = _parse_expiry_utc(doc.get("expires"))
    if doc.get("expires") is not None and exp is None:
        return dict(default, reason="invalid expires timestamp")
    ref_now = now_utc or datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    if ref_now.tzinfo is not None:
        ref_now = ref_now.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    if exp is not None and ref_now > exp:
        return dict(default, expired=True, reason="arming expired")
    out = dict(doc)
    out["mode"] = mode
    out["paper_enabled"] = True  # Paper lane always stays on (REQ-TOG-03)
    out["expired"] = False
    return out


def merge_live_limits(cfg, mode_doc):
    """Return effective live config where stricter limit between main config and mode.json live_limits wins (REQ-TOG-04)."""
    out = dict(cfg or {})
    limits = (mode_doc or {}).get("live_limits") or {}
    if not isinstance(limits, dict):
        return out
    for key in ("max_loss_per_trade_inr", "max_daily_loss_inr", "max_trades_per_day", "max_orders_per_day", "max_order_inr"):
        if limits.get(key) is not None:
            try:
                lv = float(limits[key])
                cv = float(out[key]) if out.get(key) is not None else lv
                val = min(cv, lv)
                out[key] = int(val) if key in ("max_trades_per_day", "max_orders_per_day") else val
            except (TypeError, ValueError):
                pass
    for key in ("allowed_setups", "allowed_symbols"):
        if limits.get(key) is not None:
            out[key] = [str(x).upper() if key == "allowed_symbols" else str(x).lower() for x in (limits.get(key) or [])]
    return out


def migrate_legacy_to_paper_lane(working_dir):
    """Migrate legacy root portfolio/broker files into trader-in/paper/ cleanly without overwriting (REQ-TOG-01)."""
    import shutil
    paper_dir = os.path.join(working_dir, "paper")
    live_dir = os.path.join(working_dir, "live")
    os.makedirs(paper_dir, exist_ok=True)
    os.makedirs(live_dir, exist_ok=True)
    moved = []
    for src_rel, dst_name in (
        ("portfolio.json", "portfolio.json"),
        (os.path.join("state", "broker.json"), "broker.json"),
        (os.path.join("state", "risk.json"), "risk.json"),
    ):
        src = os.path.join(working_dir, src_rel)
        dst = os.path.join(paper_dir, dst_name)
        if os.path.exists(src) and not os.path.exists(dst):
            shutil.copy2(src, dst)
            moved.append(dst_name)
    return {"paper_dir": paper_dir, "live_dir": live_dir, "migrated": moved}


def evaluate_arm_live_checks(
    *,
    working_dir,
    gate_file,
    allowed_setups,
    allowed_symbols,
    shadow_days,
    shadow_failures=0,
    tests_passed=False,
    clean_repo=False,
    broker_login_valid=False,
    reconciliation_clean=False,
    confirmation_phrase="",
    day_str="",
):
    """Evaluate all REQ-TOG-06 gates; returns list of failing condition strings (empty = ready)."""
    failures = []
    if not gate_file or not os.path.exists(gate_file):
        failures.append("gate_file is missing (%s)" % gate_file)
    else:
        try:
            with open(gate_file, encoding="utf-8") as fh:
                gtxt = fh.read()
            low = gtxt.lower()
            if "approved" not in low:
                failures.append("gate_file does not record board approval")
            for stp in (allowed_setups or []):
                if str(stp).lower() not in low:
                    failures.append("gate_file does not cover allowed setup %s" % stp)
        except OSError as exc:
            failures.append("unreadable gate_file: %s" % exc)
    if int(shadow_days or 0) < 14:
        failures.append("shadow rehearsal has %d day(s), requires at least 14 days" % int(shadow_days or 0))
    if int(shadow_failures or 0) > 0:
        failures.append("shadow rehearsal has %d failed live-path check(s)" % int(shadow_failures))
    if not tests_passed:
        failures.append("unit tests have not passed")
    if not clean_repo:
        failures.append("git status is not clean")
    if not broker_login_valid:
        failures.append("broker login is not valid today")
    if not reconciliation_clean:
        failures.append("broker reconciliation is not clean")
    if os.path.exists(os.path.join(working_dir, "STOP")):
        failures.append("kill switch STOP file is present")
    expected_syms = ",".join(s.upper() for s in (allowed_symbols or []))
    expected_phrase = ("ARM LIVE %s %s" % (day_str, expected_syms)).strip()
    if str(confirmation_phrase or "").strip() != expected_phrase:
        failures.append("confirmation phrase mismatch (expected %r)" % expected_phrase)
    return failures


def check_auto_disarm(
    *,
    working_dir,
    now_utc=None,
    live_daily_limit_hit=False,
    preflight_failed=False,
    reconciliation_mismatch=False,
    unknown_order_result=False,
    stop_rule_breached=False,
):
    """Detect REQ-TOG-08 automatic disarm triggers while keeping open position exits intact."""
    mode_doc = read_mode_file(working_dir, now_utc=now_utc)
    if mode_doc.get("mode") != "live" and not mode_doc.get("expired"):
        return {"should_disarm": False, "reasons": [], "open_exits_cancelled": False}
    reasons = []
    if mode_doc.get("expired"):
        reasons.append("daily expiry reached")
    if os.path.exists(os.path.join(working_dir, "STOP")):
        reasons.append("STOP file present")
    if live_daily_limit_hit:
        reasons.append("live daily loss or trade limit reached")
    if preflight_failed:
        reasons.append("preflight failure or stale feed")
    if reconciliation_mismatch:
        reasons.append("broker reconciliation mismatch")
    if unknown_order_result:
        reasons.append("unknown order result")
    if stop_rule_breached:
        reasons.append("promotion stop rule breached")
    return {
        "should_disarm": bool(reasons),
        "reasons": reasons,
        "open_exits_cancelled": False,
    }

