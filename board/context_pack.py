"""Evidence pack generator for /india-board (REQ-BOARD-02)."""

import argparse
import datetime
import glob
import hashlib
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from india_core.eval_framework import count_setup_variants, evaluate_calibration_gate
from india_core.market import rule_versions, to_ist
from india_core.paths import working_directory
from india_core.secrets import mask, mask_text
from india_core.state import atomic_write_text
from india_core.trading_config import live_lane_status, read_trading_config


def _git_snapshot(repo_root):
    git_dir = os.path.join(repo_root, ".git")
    if not os.path.isdir(git_dir):
        h = hashlib.sha256()
        count = 0
        for dirpath, dirnames, filenames in os.walk(repo_root):
            dirnames[:] = sorted(d for d in dirnames if d not in (".git", "__pycache__", "trader-in", "archive"))
            for fn in sorted(filenames):
                if fn.endswith(".pyc"):
                    continue
                count += 1
                rel = os.path.relpath(os.path.join(dirpath, fn), repo_root).replace("\\", "/")
                h.update(rel.encode("utf-8"))
        return {
            "mode": "tree_digest",
            "branch": "working-tree",
            "sha": h.hexdigest()[:12],
            "status": "not a git checkout (%d tracked source/doc files)" % count,
            "commits": [],
            "diff_stat": "none (non-git workspace)",
        }

    def run(args):
        proc = subprocess.run(["git"] + args, cwd=repo_root, capture_output=True, text=True, check=False)
        return proc.stdout.strip() if proc.returncode == 0 else ""

    return {
        "mode": "git",
        "branch": run(["rev-parse", "--abbrev-ref", "HEAD"]) or "unknown",
        "sha": run(["rev-parse", "--short", "HEAD"]) or "unknown",
        "status": run(["status", "--short"]) or "clean",
        "commits": [line for line in run(["log", "-n", "15", "--oneline"]).splitlines() if line],
        "diff_stat": run(["diff", "--stat"]) or "clean",
    }


def _run_test_summary(repo_root):
    proc = subprocess.run(
        [sys.executable, os.path.join(repo_root, "tests", "run_isolated.py")],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=False,
    )
    out = (proc.stdout or "") + "\n" + (proc.stderr or "")
    matches = re.findall(r"Ran (\d+) tests in ([\d.]+)s", out)
    total = sum(int(m[0]) for m in matches) if matches else 0
    return {
        "exit_code": proc.returncode,
        "ran_tests_total": total,
        "passes": len(matches),
        "status": "passed" if proc.returncode == 0 else "failed",
    }


def _read_jsonl_tail(path, limit=20):
    if not os.path.isfile(path):
        return []
    rows = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    return rows[-limit:]


def _open_actions_by_seat(tracker_path):
    if not os.path.isfile(tracker_path):
        return {}
    by_seat = {}
    with open(tracker_path, encoding="utf-8") as fh:
        for line in fh:
            if not line.startswith("|"):
                continue
            parts = [p.strip() for p in line.strip().strip("|").split("|")]
            if len(parts) < 5 or parts[0].startswith("---") or parts[0].lower() in ("id", "action"):
                continue
            status = parts[-1].lower()
            if "done" in status or "won't do" in status or "closed" in status:
                continue
            owner = parts[1] if len(parts) > 1 else "CHR"
            by_seat.setdefault(owner, []).append(" | ".join(parts))
    return by_seat


def _skill_inventory(repo_root):
    rows = []
    for entry in sorted(os.listdir(repo_root)):
        skill_md = os.path.join(repo_root, entry, "SKILL.md")
        if not os.path.isfile(skill_md):
            continue
        py_files = sorted(glob.glob(os.path.join(repo_root, entry, "*.py")))
        tool_name = os.path.basename(py_files[0]) if py_files else "none"
        lines = 0
        if py_files:
            with open(py_files[0], encoding="utf-8") as fh:
                lines = sum(1 for _ in fh)
        rows.append((entry, tool_name, lines))
    return rows


def _requirements_summary(repo_root):
    req_path = os.path.join(repo_root, "docs", "requirements.md")
    if not os.path.isfile(req_path):
        return {"total": 0, "done": 0, "partial": 0, "pending": 0}
    with open(req_path, encoding="utf-8") as fh:
        text = fh.read()
    lines = text.splitlines()
    done = sum(1 for line in lines if re.match(r"^- \[x\] REQ-", line))
    partial = sum(1 for line in lines if re.match(r"^- \[ \] REQ-", line) and "(partial" in line)
    pending = sum(1 for line in lines if re.match(r"^- \[ \] REQ-", line) and "(partial" not in line)
    return {"total": done + partial + pending, "done": done, "partial": partial, "pending": pending}


def build_context_pack(repo_root=None, workdir=None, date_str=None, scope="full",
                       focus="", run_tests=False, output_path=None, paper_report_dir=None):
    """Build docs/board-reviews/<date>/_context.md and return its metadata + text."""
    repo_root = os.path.abspath(repo_root or ROOT)
    wdir = os.path.abspath(workdir or working_directory())
    now_local = to_ist(datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None))
    date_str = date_str or now_local.date().isoformat()
    day_obj = datetime.date.fromisoformat(date_str)

    snap = _git_snapshot(repo_root)
    test_info = _run_test_summary(repo_root) if run_tests else {"status": "skipped (--skip-tests)", "exit_code": None, "ran_tests_total": None}
    skills = _skill_inventory(repo_root)

    cfg_path = os.path.join(wdir, "config.json")
    cfg = read_trading_config(cfg_path)
    if not cfg:
        ex_cfg = os.path.join(repo_root, "india-budget", "config.example.json")
        if os.path.isfile(ex_cfg):
            with open(ex_cfg, encoding="utf-8") as fh:
                cfg = json.load(fh)
    _armed_live, lane_name = live_lane_status(cfg_path, cfg)
    mode_info = {"effective_mode": lane_name, "reason": "live_lane_status"}
    cfg_clean = mask(cfg)

    settings_path = os.path.join(repo_root, "config", "settings.json")
    if not os.path.isfile(settings_path):
        settings_path = os.path.join(repo_root, "config", "settings.example.json")
    settings_clean = {}
    if os.path.isfile(settings_path):
        with open(settings_path, encoding="utf-8") as fh:
            settings_clean = mask(json.load(fh))

    fill_path = os.path.join(repo_root, "india-paper", "fillmodel.json")
    fill_ver = "missing"
    if os.path.isfile(fill_path):
        with open(fill_path, encoding="utf-8") as fh:
            fill_data = json.load(fh)
            fill_ver = str(fill_data.get("version") or fill_data.get("checked_on") or "present")
    rules_ver = rule_versions(day_obj)
    charges_ver = rules_ver.get("charges", {})

    ledger_rows = _read_jsonl_tail(os.path.join(wdir, "paper", "ledger.jsonl"), limit=50)
    weekly_reports = sorted(glob.glob(os.path.join(wdir, "reports", "*.md")))
    paper_report_dir = paper_report_dir or os.path.join(wdir, "paper", "reports")
    week_report = os.path.join(paper_report_dir, "week-%s.md" % date_str)
    tier_report = os.path.join(paper_report_dir, "tier-stats-%s.json" % date_str)
    paper_evidence = []
    if os.path.isfile(week_report):
        paper_evidence.append("- Paper weekly report `%s`" % os.path.basename(week_report))
    if os.path.isfile(tier_report):
        with open(tier_report, encoding="utf-8") as fh:
            tier_stats = json.load(fh)
        gate = evaluate_calibration_gate(tier_stats)
        paper_evidence.append("- Paper confidence calibration %s (%s)" % ("passed" if gate["active"] else "blocked", gate["reason"]))
        for tier in ("high", "medium", "low"):
            row = tier_stats[tier]
            paper_evidence.append("  - %s tier, %d closed orders, predicted R %s, realized R %s" % (
                tier.title(), row["trades"], row["predicted_avg_r"] if row["trades"] else "n/a", row["avg_r"] if row["trades"] else "n/a"))
    eval_files = sorted(glob.glob(os.path.join(wdir, "eval", "*.json")))
    incidents_path = os.path.join(repo_root, "docs", "incidents.md")
    incident_lines = []
    if os.path.isfile(incidents_path):
        with open(incidents_path, encoding="utf-8") as fh:
            incident_lines = [l for l in fh.read().splitlines() if l.startswith("| INC-")]
    overrides = _read_jsonl_tail(os.path.join(wdir, "state", "overrides.jsonl"), limit=20)
    exp_path = os.path.join(repo_root, "docs", "experiments.md")
    variants = count_setup_variants(exp_path) if os.path.isfile(exp_path) else {}
    req_sum = _requirements_summary(repo_root)
    open_actions = _open_actions_by_seat(os.path.join(repo_root, "docs", "board-reviews", "ACTION-TRACKER.md"))

    setup_specs = []
    for doc_name in ("docs/swing-spec.md", "india-scanner/SKILL.md", "india-entry/SKILL.md", "india-exit/SKILL.md"):
        p = os.path.join(repo_root, doc_name)
        if os.path.isfile(p):
            setup_specs.append(doc_name)

    lines = [
        "# Evidence pack: board review %s" % date_str,
        "",
        "Generated automatically from repo and working directory files. Facts only.",
        "Repo: `%s`" % repo_root,
        "Workdir: `%s`" % wdir,
        "Scope: `%s` | Focus: `%s`" % (scope, focus or "none"),
        "",
        "## 1. Snapshot",
        "",
        "- Mode: `%s`, Branch: `%s`, Revision/Digest: `%s`" % (snap["mode"], snap["branch"], snap["sha"]),
        "- Status: %s" % snap["status"],
        "- Diff summary: %s" % snap["diff_stat"],
        "",
        "## 2. Tests",
        "",
        "- Status: `%s` (tests observed: %s, exit code: %s)" % (
            test_info["status"],
            test_info["ran_tests_total"] if test_info["ran_tests_total"] is not None else "n/a",
            test_info["exit_code"] if test_info["exit_code"] is not None else "n/a",
        ),
        "",
        "## 3. Map and Versions",
        "",
        "- Skills registered at repo root (%d):" % len(skills),
    ]
    for sk, tool, ln in skills:
        lines.append("  - `%s`: `%s` (%d lines)" % (sk, tool, ln))
    lines.extend([
        "- Fill model version: `%s`" % fill_ver,
        "- Charges version: `%s` (rules `%s`)" % (charges_ver, json.dumps(rules_ver, sort_keys=True)),
        "- Setup specifications present: %s" % (", ".join(setup_specs) if setup_specs else "none"),
        "",
        "## 4. Config in use (secrets scrubbed)",
        "",
        "- Effective mode: `%s` (reason: `%s`)" % (mode_info.get("effective_mode", "paper"), mode_info.get("reason", "")),
        "- Active trading config keys: `%s`" % json.dumps(cfg_clean, sort_keys=True),
        "- Settings keys: `%s`" % json.dumps(sorted(settings_clean.keys())),
        "",
        "## 5. Results since last review",
        "",
        "- Paper ledger events read (tail): %d" % len(ledger_rows),
        "- Weekly/progress reports in workdir: %s" % (", ".join(os.path.basename(p) for p in weekly_reports[-5:]) if weekly_reports else "none yet"),
        *paper_evidence,
        "- Walk-forward / holdout eval files: %s" % (", ".join(os.path.basename(p) for p in eval_files[-5:]) if eval_files else "none yet"),
        "",
        "## 6. Incidents, Overrides, and Experiments",
        "",
        "- Incident rows in `docs/incidents.md`: %d" % len(incident_lines),
        "- Logged overrides in `state/overrides.jsonl`: %d" % len(overrides),
        "- Experiments variant counts by setup: %s" % (json.dumps(variants, sort_keys=True) if variants else "0"),
        "",
        "## 7. Requirements state",
        "",
        "- Total: %d | Done: %d | Partial: %d | Pending: %d" % (
            req_sum["total"], req_sum["done"], req_sum["partial"], req_sum["pending"]
        ),
        "",
        "## 8. Open actions",
        "",
    ])
    if open_actions:
        for seat, rows in sorted(open_actions.items()):
            lines.append("- **%s**:" % seat)
            for row in rows:
                lines.append("  - %s" % mask_text(row))
    else:
        lines.append("- None")

    lines.extend([
        "",
        "## 9. For decision",
        "",
        "- Scope `%s` focus `%s`" % (scope, focus or "general review"),
        "",
    ])
    text = mask_text("\n".join(lines))

    if output_path is None:
        out_dir = os.path.join(repo_root, "docs", "board-reviews", date_str)
        output_path = os.path.join(out_dir, "_context.md")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    atomic_write_text(output_path, text)
    return {
        "output_path": output_path,
        "generated_at_ist": now_local.strftime("%Y-%m-%dT%H:%M:%S+05:30"),
        "date": date_str,
        "requirements": req_sum,
        "variants": variants,
        "incidents": len(incident_lines),
        "overrides": len(overrides),
    }


def main(argv=None):
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except Exception:
            pass
    parser = argparse.ArgumentParser(description="Generate /india-board evidence pack (_context.md).")
    parser.add_argument("--date", default=None, help="Review date YYYY-MM-DD (default today IST)")
    parser.add_argument("--scope", default="full")
    parser.add_argument("--focus", default="")
    parser.add_argument("--workdir", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--skip-tests", action="store_true", help="Skip running the full test suite")
    args = parser.parse_args(argv)

    res = build_context_pack(
        repo_root=ROOT,
        workdir=args.workdir,
        date_str=args.date,
        scope=args.scope,
        focus=args.focus,
        run_tests=not args.skip_tests,
        output_path=args.out,
    )
    print("Wrote %s (%d reqs total, %d done)" % (
        res["output_path"], res["requirements"]["total"], res["requirements"]["done"]
    ))


if __name__ == "__main__":
    main()
