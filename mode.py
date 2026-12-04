#!/usr/bin/env python3
"""Kill switch, lane separation, and paper/shadow/live toggle helper (REQ-RISK-04, REQ-TOG-01..08)."""

import argparse
import datetime
import json
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from india_core.market import IST  # noqa: E402
from india_core.paths import work_path  # noqa: E402
from india_core.state import append_jsonl, atomic_write_json, atomic_write_text  # noqa: E402
from india_core.trading_config import (  # noqa: E402
    check_auto_disarm,
    evaluate_arm_live_checks,
    live_lane_status,
    migrate_legacy_to_paper_lane,
    read_mode_file,
    read_trading_config,
)


def _now_ist_dt(now_raw=None):
    if now_raw:
        s = str(now_raw).strip()
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        try:
            dt = datetime.datetime.fromisoformat(s)
        except ValueError:
            dt = datetime.datetime.strptime(s, "%Y-%m-%d %H:%M")
        return dt.replace(tzinfo=IST) if dt.tzinfo is None else dt.astimezone(IST)
    return datetime.datetime.now(datetime.timezone.utc).astimezone(IST)


def _now_ist_iso(now_raw=None):
    return _now_ist_dt(now_raw).replace(microsecond=0).isoformat()


def working_dir_for(working_dir=None):
    return os.path.abspath(working_dir) if working_dir else os.path.abspath(os.path.dirname(work_path("STOP")))


def stop_path_for(working_dir=None):
    if working_dir:
        return os.path.join(working_dir, "STOP")
    return work_path("STOP")


def mode_path_for(working_dir=None):
    if working_dir:
        return os.path.join(working_dir, "mode.json")
    return work_path("mode.json")


def mode_log_path_for(working_dir=None):
    if working_dir:
        return os.path.join(working_dir, "live", "mode-log.jsonl")
    return work_path("live/mode-log.jsonl")


def _write_mode_and_log(*, working_dir, new_mode, old_mode, reason, who="user",
                        expires=None, live_limits=None, gate_file=None, now_raw=None):
    stamp = _now_ist_iso(now_raw)
    doc = {
        "mode": new_mode,
        "paper_enabled": True,
        "armed_by": who,
        "armed_at": stamp,
        "expires": expires,
        "live_limits": live_limits or {},
        "gate_file": gate_file,
        "reason": reason,
    }
    atomic_write_json(mode_path_for(working_dir), doc)
    append_jsonl(
        mode_log_path_for(working_dir),
        {"at": stamp, "action": "mode_change", "from": old_mode, "to": new_mode, "reason": reason, "who": who},
    )
    return doc


def cmd_stop(a):
    sp = stop_path_for(a.working_dir)
    reason = a.reason or "manual kill switch activated"
    stamp = _now_ist_iso(getattr(a, "now", None))
    atomic_write_text(sp, "%s  %s\n" % (stamp, reason))
    append_jsonl(
        mode_log_path_for(a.working_dir),
        {"at": stamp, "action": "stop", "from": "active", "to": "STOP", "reason": reason, "who": "mode.py"},
    )
    print("STOP active (%s): all new entries blocked; exits remain allowed." % sp)
    return 0


def cmd_resume(a):
    sp = stop_path_for(a.working_dir)
    reason = a.reason or "manual kill switch cleared"
    stamp = _now_ist_iso(getattr(a, "now", None))
    existed = os.path.exists(sp)
    if existed:
        os.unlink(sp)
    append_jsonl(
        mode_log_path_for(a.working_dir),
        {"at": stamp, "action": "resume", "from": "STOP" if existed else "clear", "to": "clear",
         "reason": reason, "who": "mode.py"},
    )
    print("STOP cleared (%s)." % sp if existed else "STOP was not present (%s)." % sp)
    return 0


def cmd_arm(a):
    w = working_dir_for(a.working_dir)
    dt_ist = _now_ist_dt(a.now)
    now_utc = dt_ist.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    cur = read_mode_file(w, now_utc=now_utc)
    old_mode = cur.get("mode", "paper")
    exp_dt = dt_ist.replace(hour=15, minute=30, second=0, microsecond=0)
    exp_iso = exp_dt.isoformat()
    limits = json.loads(a.live_limits) if getattr(a, "live_limits", None) else {}

    if a.target_mode == "shadow":
        if os.path.exists(stop_path_for(w)):
            print("Error: cannot arm shadow while STOP file is present", file=sys.stderr)
            return 1
        doc = _write_mode_and_log(
            working_dir=w, new_mode="shadow", old_mode=old_mode,
            reason=a.reason or "shadow mode armed", who=a.who,
            expires=exp_iso, live_limits=limits, gate_file=a.gate_file, now_raw=a.now,
        )
        print("Mode armed: SHADOW (expires %s, executable=false, paper=ON)." % doc["expires"])
        return 0

    failures = evaluate_arm_live_checks(
        working_dir=w,
        gate_file=a.gate_file,
        allowed_setups=limits.get("allowed_setups") or (a.allowed_setups.split(",") if a.allowed_setups else []),
        allowed_symbols=limits.get("allowed_symbols") or (a.allowed_symbols.split(",") if a.allowed_symbols else []),
        shadow_days=a.shadow_days,
        shadow_failures=a.shadow_failures,
        tests_passed=a.tests_passed,
        clean_repo=a.clean_repo,
        broker_login_valid=a.broker_login_valid,
        reconciliation_clean=a.reconciliation_clean,
        confirmation_phrase=a.confirm,
        day_str=dt_ist.date().isoformat(),
    )
    if failures:
        print("Refused arm live:", file=sys.stderr)
        for msg in failures:
            print("  - %s" % msg, file=sys.stderr)
        return 1

    doc = _write_mode_and_log(
        working_dir=w, new_mode="live", old_mode=old_mode,
        reason=a.reason or "all arm live gates verified", who=a.who,
        expires=exp_iso, live_limits=limits, gate_file=a.gate_file, now_raw=a.now,
    )
    print("Mode armed: LIVE (expires %s, paper=ON)." % doc["expires"])
    return 0


def cmd_disarm(a):
    w = working_dir_for(a.working_dir)
    dt_ist = _now_ist_dt(a.now)
    now_utc = dt_ist.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    cur = read_mode_file(w, now_utc=now_utc)
    old_mode = cur.get("mode", "paper")
    _write_mode_and_log(
        working_dir=w, new_mode="paper", old_mode=old_mode,
        reason=a.reason or "manual disarm to paper", who=a.who,
        expires=None, live_limits={}, gate_file=cur.get("gate_file"), now_raw=a.now,
    )
    print("Mode disarmed to PAPER (open position exits unchanged).")
    return 0


def cmd_migrate(a):
    res = migrate_legacy_to_paper_lane(working_dir_for(a.working_dir))
    print(json.dumps(res, indent=2) if a.json else "Migrated legacy files to %s: %s" % (res["paper_dir"], res["migrated"]))
    return 0


def cmd_status(a):
    w = working_dir_for(a.working_dir)
    dt_ist = _now_ist_dt(getattr(a, "now", None))
    now_utc = dt_ist.astimezone(datetime.timezone.utc).replace(tzinfo=None)
    sp = stop_path_for(a.working_dir)
    cfg_path = os.path.join(w, "config.json")
    try:
        cfg = read_trading_config(cfg_path)
    except ValueError:
        cfg = {"paper": True}
    mode_doc = read_mode_file(w, now_utc=now_utc)
    armed_live, lane = live_lane_status(cfg_path, cfg, now_utc=now_utc)
    if os.path.exists(mode_path_for(a.working_dir)):
        lane = mode_doc["mode"]
        armed_live = lane == "live" and not os.path.exists(sp)
    auto = check_auto_disarm(working_dir=w, now_utc=now_utc)
    stopped = os.path.exists(sp)
    out = {
        "lane": lane,
        "paper_enabled": True,
        "armed_live": armed_live and not stopped,
        "kill_switch": stopped,
        "stop_file": sp,
        "expires": mode_doc.get("expires"),
        "expired": mode_doc.get("expired", False),
        "auto_disarm": auto,
    }
    if a.json:
        print(json.dumps(out, indent=2))
    else:
        print("Mode: %s | Paper: ON | Kill switch: %s (%s)" % (lane.upper(), "ACTIVE" if stopped else "off", sp))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Kill switch, lane, and paper/shadow/live mode controller.")
    sub = ap.add_subparsers(dest="cmd")

    for name in ("stop", "resume"):
        p = sub.add_parser(name)
        p.add_argument("--working-dir")
        p.add_argument("--reason")
        p.add_argument("--now")

    p_st = sub.add_parser("status")
    p_st.add_argument("--working-dir")
    p_st.add_argument("--now")
    p_st.add_argument("--json", action="store_true")

    p_mig = sub.add_parser("migrate")
    p_mig.add_argument("--working-dir")
    p_mig.add_argument("--json", action="store_true")

    p_dis = sub.add_parser("disarm")
    p_dis.add_argument("--working-dir")
    p_dis.add_argument("--reason")
    p_dis.add_argument("--who", default="user")
    p_dis.add_argument("--now")

    p_arm = sub.add_parser("arm")
    p_arm.add_argument("target_mode", choices=("shadow", "live"))
    p_arm.add_argument("--working-dir")
    p_arm.add_argument("--reason")
    p_arm.add_argument("--who", default="user")
    p_arm.add_argument("--now")
    p_arm.add_argument("--gate-file")
    p_arm.add_argument("--live-limits")
    p_arm.add_argument("--allowed-setups", default="orb")
    p_arm.add_argument("--allowed-symbols", default="")
    p_arm.add_argument("--shadow-days", type=int, default=0)
    p_arm.add_argument("--shadow-failures", type=int, default=0)
    p_arm.add_argument("--tests-passed", action="store_true")
    p_arm.add_argument("--clean-repo", action="store_true")
    p_arm.add_argument("--broker-login-valid", action="store_true")
    p_arm.add_argument("--reconciliation-clean", action="store_true")
    p_arm.add_argument("--confirm", default="")

    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 1
    return {
        "stop": cmd_stop,
        "resume": cmd_resume,
        "status": cmd_status,
        "arm": cmd_arm,
        "disarm": cmd_disarm,
        "migrate": cmd_migrate,
    }[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
