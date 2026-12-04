"""Archive the trading working folder (trader-in/) after the close, verify it, and migrate it.

    python india-dashboard/archive.py run                 # today's copy -> the archive folder
    python india-dashboard/archive.py run --day 2026-12-04
    python india-dashboard/archive.py status              # days archived, sizes, last check
    python india-dashboard/archive.py verify [--day D]    # re-check every checksum
    python india-dashboard/archive.py migrate --to "G:/My Drive/india-trader/archive"

Where the archive goes: TRADER_ARCHIVE if set, else config/settings.json -> storage.archive_dir,
else ~/india-trader/archive on the local disk. While Google Drive is not connected, the archive stays
local; once it is, `migrate --to <Drive folder>` copies and verifies every day, then point
TRADER_ARCHIVE at the Drive folder.

Each day is one folder <archive>/<YYYY-MM-DD>/ with trader-in.zip and manifest.json (size and SHA-256
of every file and of the zip). It is built under a temporary name and renamed only when complete, so
an interrupted run never leaves a half day. Secrets files (*.env, *token*, secrets*) are never copied.
The working folder is only read. Standard library only, Python 3.8+.
"""

import argparse
import datetime
import fnmatch
import hashlib
import json
import os
import shutil
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dash_settings as ds  # noqa: E402

SKIP = ("*.env", "*token*", "secrets*", "*.tmp", "*.lock", "~$*")
DAY_FMT = "%Y-%m-%d"


class ArchiveError(Exception):
    pass


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _skip(name):
    low = name.lower()
    return any(fnmatch.fnmatch(low, p) for p in SKIP)


def _inside(child, parent):
    child, parent = os.path.normcase(os.path.abspath(child)), os.path.normcase(os.path.abspath(parent))
    return child == parent or child.startswith(parent.rstrip("\\/") + os.sep)


def check_paths(working, archive, force_sync=False):
    if not os.path.isdir(working):
        raise ArchiveError("no working folder at %s: nothing to archive" % working)
    if _inside(archive, working):
        raise ArchiveError("the archive %s is inside the working folder %s: choose a folder outside it"
                           % (archive, working))
    if _inside(working, archive):
        raise ArchiveError("the working folder is inside the archive folder: choose another archive folder")
    if ds.is_sync_folder(working) and not force_sync:
        raise ArchiveError("the working folder %s is inside a synced folder (Drive, OneDrive, Dropbox). Keep "
                           "trader-in on the local disk; only the archive belongs on Drive." % working)


def files_to_archive(working):
    out = []
    for base, dirs, files in os.walk(working):
        dirs[:] = sorted(d for d in dirs if not _skip(d) and d != "__pycache__")
        for f in sorted(files):
            if _skip(f):
                continue
            full = os.path.join(base, f)
            out.append((full, os.path.relpath(full, working).replace("\\", "/")))
    return out


def run(working, archive, day, now_utc=None, force_sync=False, _fail_before_rename=False):
    """Build <archive>/<day>/ atomically. Returns the manifest."""
    check_paths(working, archive, force_sync)
    datetime.datetime.strptime(day, DAY_FMT)
    os.makedirs(archive, exist_ok=True)
    final = os.path.join(archive, day)
    tmp = os.path.join(archive, ".%s.tmp-%d" % (day, os.getpid()))
    if os.path.exists(tmp):
        shutil.rmtree(tmp)
    os.makedirs(tmp)
    try:
        entries = []
        known_secrets = ds.secret_values()
        zpath = os.path.join(tmp, "trader-in.zip")
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
            for full, rel in files_to_archive(working):
                try:
                    with open(full, "rb") as fh:
                        data = fh.read()
                except OSError as e:
                    raise ArchiveError("cannot read %s: %s" % (rel, e)) from e
                text = data.decode("utf-8", errors="ignore")
                findings = ds.scan_text_for_secrets(text, known_secrets)
                if findings:
                    label, masked = findings[0]
                    raise ArchiveError("secret or account pattern (%s) detected in %s (%s): archive aborted"
                                       % (label, rel, masked))
                z.writestr(rel, data)
                entries.append({"path": rel, "size": len(data), "sha256": hashlib.sha256(data).hexdigest()})
        now = ds.now_ist(now_utc)
        manifest = {
            "created_by": "india-dashboard/archive.py", "version": 1, "day": day,
            "created_at": now.strftime("%Y-%m-%d %H:%M:%S IST"), "source": working,
            "files": entries, "file_count": sum(1 for e in entries if "sha256" in e),
            "zip": {"name": "trader-in.zip", "size": os.path.getsize(zpath), "sha256": _sha(zpath)},
        }
        with open(os.path.join(tmp, "manifest.json"), "w", encoding="utf-8") as fh:
            json.dump(manifest, fh, indent=1)
        if _fail_before_rename:
            raise ArchiveError("simulated interruption")
        old = None
        if os.path.exists(final):
            old = final + ".old-%d" % os.getpid()
            os.rename(final, old)
        os.rename(tmp, final)
        if old:
            shutil.rmtree(old, ignore_errors=True)
        return manifest
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise


def verify_day(folder):
    """(ok, problems) for one archived day folder."""
    problems = []
    mpath = os.path.join(folder, "manifest.json")
    zpath = os.path.join(folder, "trader-in.zip")
    man, err = ds.read_json(mpath)
    if err:
        return False, ["manifest.json %s" % err]
    if not os.path.exists(zpath):
        return False, ["trader-in.zip missing"]
    if _sha(zpath) != man.get("zip", {}).get("sha256"):
        problems.append("trader-in.zip checksum differs from the manifest")
    try:
        with zipfile.ZipFile(zpath) as z:
            names = set(z.namelist())
            for e in man.get("files", []):
                if "error" in e or "sha256" not in e:
                    problems.append("%s failed to archive (%s)" % (e.get("path", "?"), e.get("error", "no checksum")))
                    continue
                if e["path"] not in names:
                    problems.append("%s missing from the zip" % e["path"])
                elif hashlib.sha256(z.read(e["path"])).hexdigest() != e["sha256"]:
                    problems.append("%s checksum differs" % e["path"])
    except zipfile.BadZipFile as e:
        problems.append("trader-in.zip unreadable: %s" % e)
    return not problems, problems


def days(archive):
    if not os.path.isdir(archive):
        return []
    out = []
    for name in sorted(os.listdir(archive)):
        try:
            datetime.datetime.strptime(name, DAY_FMT)
        except ValueError:
            continue
        if os.path.isdir(os.path.join(archive, name)):
            out.append(name)
    return out


def _size(folder):
    total = 0
    for base, _, files in os.walk(folder):
        for f in files:
            try:
                total += os.path.getsize(os.path.join(base, f))
            except OSError:
                pass
    return total


def status(archive, verify_last=True, quota_bytes=None, warn_pct=80.0):
    ds_ = days(archive)
    size_b = _size(archive) if os.path.isdir(archive) else 0
    info = {"archive": archive, "exists": os.path.isdir(archive), "days": len(ds_),
            "first": ds_[0] if ds_ else None, "last": ds_[-1] if ds_ else None,
            "size_bytes": size_b,
            "sync_folder": ds.is_sync_folder(archive)}
    if quota_bytes is not None and float(quota_bytes) > 0:
        pct = round(100.0 * size_b / float(quota_bytes), 2)
        info["quota_bytes"] = int(quota_bytes)
        info["quota_pct"] = pct
        info["quota_warning"] = pct >= float(warn_pct)
    if ds_ and verify_last:
        ok, problems = verify_day(os.path.join(archive, ds_[-1]))
        man, _ = ds.read_json(os.path.join(archive, ds_[-1], "manifest.json"))
        info.update({"last_ok": ok, "last_problems": problems,
                     "last_created_at": (man or {}).get("created_at"),
                     "last_file_count": (man or {}).get("file_count")})
    return info


def export_sheets_csv(working_dir, out_path):
    """Export journal.csv as UTF-8 BOM CSV with IST readable timestamps for Google Sheets (REQ-STORE-04)."""
    import csv
    src = os.path.join(working_dir, "journal.csv")
    if not os.path.exists(src):
        raise ArchiveError("no journal.csv at %s" % src)
    with open(src, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    for r in rows:
        for col in ("signal_time", "exit_time"):
            val = str(r.get(col) or "")
            if "+05:30" in val:
                r[col] = val.replace("T", " ").replace("+05:30", " IST")
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    return {"path": out_path, "rows": len(rows), "columns": fields}


def migrate(source, target, remove_source=False):
    """Copy every verified day from source to target (temp name, then rename), verify each copy."""
    if not os.path.isdir(source):
        raise ArchiveError("no archive at %s" % source)
    if _inside(target, source) or _inside(source, target):
        raise ArchiveError("source and target must not contain each other")
    os.makedirs(target, exist_ok=True)
    report = []
    for day in days(source):
        src, dst = os.path.join(source, day), os.path.join(target, day)
        ok, problems = verify_day(src)
        if not ok:
            report.append((day, "skipped: source does not verify (%s)" % "; ".join(problems)))
            continue
        if os.path.exists(dst) and verify_day(dst)[0]:
            same = ds.read_json(os.path.join(src, "manifest.json"))[0]["zip"]["sha256"] == \
                ds.read_json(os.path.join(dst, "manifest.json"))[0]["zip"]["sha256"]
            if same:
                report.append((day, "already there, verified"))
                if remove_source:
                    shutil.rmtree(src)
                continue
        tmp = os.path.join(target, ".%s.tmp-%d" % (day, os.getpid()))
        shutil.rmtree(tmp, ignore_errors=True)
        shutil.copytree(src, tmp)
        if not verify_day(tmp)[0]:
            shutil.rmtree(tmp, ignore_errors=True)
            report.append((day, "copy failed verification: not migrated"))
            continue
        if os.path.exists(dst):
            shutil.rmtree(dst)
        os.rename(tmp, dst)
        report.append((day, "copied and verified"))
        if remove_source:
            shutil.rmtree(src)
    return report


def _human(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return ("%d %s" % (n, unit)) if unit == "B" else ("%.1f %s" % (n, unit))
        n /= 1024.0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Archive trader-in/ after the close (india-dashboard).")
    sub = ap.add_subparsers(dest="cmd")
    p = sub.add_parser("run", help="copy today's working folder into the archive")
    p.add_argument("--day", help="YYYY-MM-DD (default: today in IST)")
    p.add_argument("--force-sync", action="store_true", help="allow a working folder inside a synced folder")
    sub.add_parser("status", help="days archived, size, last check")
    p = sub.add_parser("verify", help="re-check checksums")
    p.add_argument("--day")
    p = sub.add_parser("migrate", help="copy every day to another folder (for example Google Drive)")
    p.add_argument("--to", required=True)
    p.add_argument("--remove-source", action="store_true", help="delete each local day once its copy verifies")
    for p in sub.choices.values():
        p.add_argument("--working", help="working folder (default from settings: trader-in)")
        p.add_argument("--archive", help="archive folder (default TRADER_ARCHIVE or settings)")
    a = ap.parse_args(argv)
    if not a.cmd:
        ap.print_help()
        return 2
    s = ds.load()
    working = os.path.abspath(a.working) if a.working else s["_paths"]["working"]
    archive = os.path.abspath(a.archive) if a.archive else s["_paths"]["archive"]
    try:
        if a.cmd == "run":
            day = a.day or ds.now_ist().strftime(DAY_FMT)
            m = run(working, archive, day, force_sync=a.force_sync)
            print("Archived %d files from %s to %s (%s zipped)." % (
                m["file_count"], working, os.path.join(archive, day), _human(m["zip"]["size"])))
            ok, problems = verify_day(os.path.join(archive, day))
            print("Verified: %s" % ("every checksum matches" if ok else "; ".join(problems)))
            if not ds.is_sync_folder(archive):
                print("This archive is on the local disk. When Google Drive is connected: "
                      "archive.py migrate --to \"G:/My Drive/india-trader/archive\", then set TRADER_ARCHIVE to it.")
            return 0 if ok else 1
        if a.cmd == "status":
            st = status(archive)
            print("Archive %s (%s): %d day(s), %s%s." % (
                archive, "synced folder" if st["sync_folder"] else "local disk", st["days"], _human(st["size_bytes"]),
                (", %s to %s" % (st["first"], st["last"])) if st["days"] else ""))
            if st["days"]:
                print("Last day %s, created %s, %s files: %s." % (
                    st["last"], st["last_created_at"], st["last_file_count"],
                    "verified" if st["last_ok"] else "PROBLEM: " + "; ".join(st["last_problems"])))
            return 0
        if a.cmd == "verify":
            todo = [a.day] if a.day else days(archive)
            bad = 0
            for d in todo:
                ok, problems = verify_day(os.path.join(archive, d))
                bad += 0 if ok else 1
                print("%s  %s" % (d, "ok" if ok else "FAILED: " + "; ".join(problems)))
            if not todo:
                print("No archived days in %s." % archive)
            return 1 if bad else 0
        if a.cmd == "migrate":
            target = os.path.abspath(ds.expand(a.to))
            for day, what in migrate(archive, target, a.remove_source):
                print("%s  %s" % (day, what))
            print("Next: point the archive at the new folder, in PowerShell:\n"
                  "  [Environment]::SetEnvironmentVariable(\"TRADER_ARCHIVE\", \"%s\", \"User\")" % target)
            return 0
    except ArchiveError as e:
        print("archive.py: %s" % e, file=sys.stderr)
        return 1
    return 2


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        try:
            _stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass
    sys.exit(main())
