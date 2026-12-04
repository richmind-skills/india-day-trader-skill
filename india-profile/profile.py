"""Personal trading profile, bootstrap realism check, limit generator, and progress reports (india-profile)."""

import argparse
import datetime
import json
import math
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from india_core.eval_framework import compute_setup_metrics, realism_check  # noqa: E402
from india_core.market import IST  # noqa: E402
from india_core.paths import work_path  # noqa: E402
from india_core.state import atomic_write_json, atomic_write_text, json_revision, locked_file  # noqa: E402

SAFEST_DEFAULTS = {
    "capital_total_inr": 100000.0,
    "capital_trading_inr": 50000.0,
    "target_return_pct": 2.0,
    "max_drawdown_pct": 10.0,
    "loss_limits": {"day": 1500.0, "week": 3500.0, "month": 8000.0},
    "style": "intraday",
    "style_split": {"intraday": 1.0, "swing": 0.0},
    "attention": "moderate",
    "experience": "beginner",
    "exclusions": [],
    "autonomy": 1,
}


class ProfileError(Exception):
    pass


def build_profile(answers=None):
    """Build deterministic profile.json falling back to safest defaults on missing/invalid inputs (REQ-GOAL-01)."""
    raw = dict(answers or {})
    autonomy = int(raw.get("autonomy") if raw.get("autonomy") is not None else SAFEST_DEFAULTS["autonomy"])
    if autonomy == 3:
        raise ProfileError("autonomy level 3 is out of scope and refused (REQ-AUTO-01)")
    if autonomy not in (0, 1, 2):
        autonomy = SAFEST_DEFAULTS["autonomy"]

    cap_total = max(1000.0, float(raw.get("capital_total_inr") or SAFEST_DEFAULTS["capital_total_inr"]))
    cap_trade = min(cap_total, max(1000.0, float(raw.get("capital_trading_inr") or SAFEST_DEFAULTS["capital_trading_inr"])))
    target_pct = raw.get("target_return_pct")
    if target_pct is None or target_pct == "":
        target_pct = SAFEST_DEFAULTS["target_return_pct"]
    dd_pct = min(25.0, max(1.0, float(raw.get("max_drawdown_pct") or SAFEST_DEFAULTS["max_drawdown_pct"])))
    raw_losses = raw.get("loss_limits") if isinstance(raw.get("loss_limits"), dict) else {}
    def_l = SAFEST_DEFAULTS["loss_limits"]
    loss_limits = {
        "day": round(float(raw_losses.get("day") or def_l["day"]), 2),
        "week": round(float(raw_losses.get("week") or def_l["week"]), 2),
        "month": round(float(raw_losses.get("month") or def_l["month"]), 2),
    }
    split_raw = raw.get("style_split") if isinstance(raw.get("style_split"), dict) else SAFEST_DEFAULTS["style_split"]
    intra = float(split_raw.get("intraday", 1.0))
    swing = float(split_raw.get("swing", 0.0))
    tot_s = intra + swing
    if tot_s <= 0:
        intra, swing = 1.0, 0.0
    else:
        intra, swing = round(intra / tot_s, 4), round(swing / tot_s, 4)

    return {
        "capital_total_inr": round(cap_total, 2),
        "capital_trading_inr": round(cap_trade, 2),
        "target_return_pct": round(float(target_pct), 2),
        "max_drawdown_pct": round(dd_pct, 2),
        "loss_limits": loss_limits,
        "style": str(raw.get("style") or SAFEST_DEFAULTS["style"]).lower(),
        "style_split": {"intraday": intra, "swing": swing},
        "attention": str(raw.get("attention") or SAFEST_DEFAULTS["attention"]).lower(),
        "experience": str(raw.get("experience") or SAFEST_DEFAULTS["experience"]).lower(),
        "exclusions": sorted({str(x).upper() for x in (raw.get("exclusions") or []) if str(x).strip()}),
        "autonomy": autonomy,
    }


def apply_draft(draft, profile_path, *, confirm=False):
    """Review or atomically apply a browser draft against its source profile."""
    if not isinstance(draft, dict) or draft.get("version") != 1 or "base_revision" not in draft:
        raise ProfileError("invalid profile draft")
    changes = draft.get("changes")
    if not isinstance(changes, dict) or not changes or changes.keys() - SAFEST_DEFAULTS.keys():
        raise ProfileError("profile draft must contain supported profile fields")

    def read_active():
        try:
            with open(profile_path, encoding="utf-8-sig") as stream:
                current = json.load(stream)
        except FileNotFoundError:
            return None
        if not isinstance(current, dict):
            raise ProfileError("active profile must be a JSON object")
        return current

    def preview(current):
        if json_revision(current) != draft["base_revision"]:
            raise ProfileError("the active profile changed since this draft was prepared")
        merged = {**(current or {}), **changes}
        for key in ("loss_limits", "style_split"):
            if key in changes:
                values = changes[key]
                if not isinstance(values, dict) or values.keys() - SAFEST_DEFAULTS[key].keys():
                    raise ProfileError("invalid %s in profile draft" % key)
                merged[key] = {**((current or {}).get(key) or {}), **values}
        for key in ("style", "attention", "experience"):
            if key in changes and (not isinstance(changes[key], str) or not changes[key].strip()):
                raise ProfileError("%s must be text" % key)
        if "exclusions" in changes and (not isinstance(changes["exclusions"], list) or
                                        not all(isinstance(s, str) for s in changes["exclusions"])):
            raise ProfileError("exclusions must be a list of symbols")
        numeric = {key: changes[key] for key in ("capital_total_inr", "capital_trading_inr", "target_return_pct",
                                                "max_drawdown_pct", "autonomy") if key in changes}
        numeric.update(changes.get("loss_limits", {}))
        numeric.update(changes.get("style_split", {}))
        for key, value in numeric.items():
            if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
                raise ProfileError("%s must be a finite non-negative number" % key)
        if any(numeric.get(key, 1000) < 1000 for key in ("capital_total_inr", "capital_trading_inr")):
            raise ProfileError("capital must be at least 1000 INR")
        if not 1 <= numeric.get("max_drawdown_pct", 10) <= 25:
            raise ProfileError("maximum drawdown must be between 1 and 25 percent")
        if "autonomy" in numeric and numeric["autonomy"] not in (0, 1, 2):
            raise ProfileError("autonomy must be 0, 1, or 2")
        if any(value < 0.01 for value in changes.get("loss_limits", {}).values()):
            raise ProfileError("loss limits must be positive")
        if any(value > 1 for value in changes.get("style_split", {}).values()):
            raise ProfileError("capital shares must be between 0 and 1")
        return {**merged, **build_profile(merged)}

    if not confirm:
        return preview(read_active())
    with locked_file(profile_path):
        proposed = preview(read_active())
        atomic_write_json(profile_path, proposed)
        return proposed


def generate_limits(profile, current_cfg, *, confirm=False):
    """Derive config and live_limits from profile; looser values require explicit confirmation (REQ-GOAL-03)."""
    base_risk = round(min(float(profile["loss_limits"]["day"]) / 3.0, float(profile["capital_trading_inr"]) * 0.01), 2)
    proposed = {
        "budget": profile["capital_trading_inr"],
        "max_loss_per_trade_inr": base_risk,
        "max_daily_loss_inr": profile["loss_limits"]["day"],
        "max_weekly_loss_inr": profile["loss_limits"]["week"],
        "max_monthly_loss_inr": profile["loss_limits"]["month"],
        "blocked": list(profile.get("exclusions") or []),
    }
    live_proposed = {
        "max_loss_per_trade_inr": round(base_risk * 0.5, 2),
        "max_daily_loss_inr": round(profile["loss_limits"]["day"] * 0.5, 2),
        "max_trades_per_day": 2,
    }
    looser = []
    for k in ("max_loss_per_trade_inr", "max_daily_loss_inr", "max_weekly_loss_inr", "max_monthly_loss_inr"):
        cur = current_cfg.get(k)
        if cur is not None and float(proposed[k]) > float(cur):
            looser.append("%s: current %.2f -> proposed %.2f" % (k, float(cur), float(proposed[k])))

    if looser and not confirm:
        return {
            "saved": False,
            "requires_confirmation": True,
            "looser_limits": looser,
            "proposed": proposed,
            "live_limits": live_proposed,
        }
    return {
        "saved": True,
        "requires_confirmation": False,
        "looser_limits": looser,
        "proposed": proposed,
        "live_limits": live_proposed,
    }


def monthly_progress_report(*, trades_by_setup, profile, realism, month_str, out_path=None):
    """Build weekly calibration & monthly progress report; demote negative-expectancy setups to none (REQ-FEED-01)."""
    demoted = []
    setup_rows = {}
    for setup, items in sorted(trades_by_setup.items()):
        m = compute_setup_metrics(items)
        tier = "none" if m["net_expectancy_r"] <= 0 else ("medium" if m["trades"] >= 30 else "low")
        if m["net_expectancy_r"] <= 0 and m["trades"] > 0:
            demoted.append(setup)
        setup_rows[setup] = dict(m, recommended_tier=tier)

    lines = [
        "# Monthly Profile & Calibration Progress - %s" % month_str,
        "",
        "- Trading capital: Rs %.2f | Target return: %.2f%% | Max drawdown: %.2f%% | Autonomy: %d" % (
            profile["capital_trading_inr"], profile["target_return_pct"], profile["max_drawdown_pct"], profile["autonomy"]),
        "- Realism check: %s" % (
            ("expected Rs %.2f/mo (10th-90th Rs %.2f..%.2f, losing month %.1f%%)"
             % (realism["expected_monthly_profit_inr"], realism["p10_inr"], realism["p90_inr"], realism["losing_month_chance_pct"]))
            if realism.get("sufficient_data") else realism.get("note")
        ),
        "",
        "## Setup calibration",
    ]
    for stp, row in setup_rows.items():
        lines.append("- `%s`: trades=%d, net_expectancy_R=%.3f, tier=%s (%s)" % (
            stp, row["trades"], row["net_expectancy_r"], row["recommended_tier"], row["sample_note"]))
    lines.extend(["", "## Demoted setups (adjusted expectancy <= 0)"])
    lines.append("- " + (", ".join(demoted) if demoted else "None."))
    lines.append("")
    lines.append("Education and tooling, not financial advice.")
    text = "\n".join(lines) + "\n"
    if out_path:
        atomic_write_text(out_path, text)
    return {"text": text, "demoted_setups": demoted, "setups": setup_rows}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Profile, realism check, limit generator, and monthly progress.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p_init = sub.add_parser("init")
    p_init.add_argument("--capital-total", type=float)
    p_init.add_argument("--capital-trading", type=float)
    p_init.add_argument("--autonomy", type=int)
    p_init.add_argument("--out", default=work_path("profile.json"))
    p_init.add_argument("--write", action="store_true")

    p_draft = sub.add_parser("apply-draft", help="review a dashboard profile draft before applying it")
    p_draft.add_argument("draft")
    p_draft.add_argument("--profile", default=work_path("profile.json"))
    p_draft.add_argument("--confirm", action="store_true", help="apply the reviewed profile")

    p_real = sub.add_parser("realism")
    p_real.add_argument("--trades-per-month", type=int, default=40)
    p_real.add_argument("--avg-risk", type=float, default=400.0)
    p_real.add_argument("--target-inr", type=float, default=None)
    p_real.add_argument("--json", action="store_true")

    p_lim = sub.add_parser("limits")
    p_lim.add_argument("--profile", default=work_path("profile.json"))
    p_lim.add_argument("--config", default=work_path("config.json"))
    p_lim.add_argument("--confirm", action="store_true")
    p_lim.add_argument("--json", action="store_true")

    p_prog = sub.add_parser("progress")
    p_prog.add_argument("--profile", default=work_path("profile.json"))
    p_prog.add_argument("--month", default=datetime.datetime.now(datetime.timezone.utc).astimezone(IST).strftime("%Y-%m"))
    p_prog.add_argument("--write", action="store_true")

    a = ap.parse_args(argv)
    try:
        if a.cmd == "init":
            prof = build_profile({"capital_total_inr": a.capital_total, "capital_trading_inr": a.capital_trading, "autonomy": a.autonomy})
            if a.write:
                with locked_file(a.out):
                    atomic_write_json(a.out, prof)
            print(json.dumps(prof, indent=2, sort_keys=True))
            return 0
        if a.cmd == "apply-draft":
            with open(a.draft, encoding="utf-8-sig") as stream:
                draft = json.load(stream)
            result = apply_draft(draft, a.profile, confirm=a.confirm)
            print(json.dumps({"applied": a.confirm, "profile": result}, indent=2))
            return 0
        if a.cmd == "realism":
            res = realism_check(r_history=[0.1] * 30, trades_per_month=a.trades_per_month, avg_risk_inr=a.avg_risk, target_monthly_inr=a.target_inr)
            print(json.dumps(res, indent=2))
            return 0
        if a.cmd == "limits":
            prof = json.load(open(a.profile, encoding="utf-8")) if os.path.exists(a.profile) else build_profile({})
            cfg = json.load(open(a.config, encoding="utf-8")) if os.path.exists(a.config) else {}
            res = generate_limits(prof, cfg, confirm=a.confirm)
            print(json.dumps(res, indent=2))
            return 0 if not res["requires_confirmation"] else 2
        if a.cmd == "progress":
            prof = json.load(open(a.profile, encoding="utf-8")) if os.path.exists(a.profile) else build_profile({})
            real = realism_check(r_history=[], trades_per_month=40, avg_risk_inr=400)
            rep = monthly_progress_report(trades_by_setup={}, profile=prof, realism=real, month_str=a.month,
                                          out_path=work_path("reports/%s.md" % a.month) if a.write else None)
            print(rep["text"], end="")
            return 0
    except (OSError, ProfileError, ValueError, TypeError, OverflowError) as exc:
        print("profile.py: %s" % exc, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
