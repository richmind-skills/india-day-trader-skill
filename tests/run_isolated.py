"""Run the suite in temporary copies with and without working-folder data."""

import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[1]


def folder_snapshot(folder):
    if not folder.exists():
        return None
    return {
        path.relative_to(folder).as_posix():
        hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else None
        for path in folder.rglob("*")
    }


def run_suite(populated):
    label = "populated" if populated else "absent"
    with tempfile.TemporaryDirectory(prefix="india-trader-tests-") as directory:
        sandbox = Path(directory)
        repo = sandbox / "repo"
        repo.mkdir()
        ignored = shutil.ignore_patterns("__pycache__", "*.pyc", "settings.json", "secrets", "secrets.env", "*.env")
        for name in (".claude-plugin", "board", "colab", "config", "docs", "india_core", "tests"):
            if (ROOT / name).is_dir():
                shutil.copytree(ROOT / name, repo / name, ignore=ignored)
        for folder in ROOT.glob("india-*"):
            if folder.is_dir():
                shutil.copytree(folder, repo / folder.name, ignore=ignored)
        for name in ("README.md", "LICENSE", ".gitignore", "mode.py"):
            if (ROOT / name).exists():
                shutil.copy2(ROOT / name, repo / name)

        working = repo / "trader-in"
        if populated:
            working.mkdir()
            (working / "universe.txt").write_text("NOT_A_FIXTURE\n", encoding="utf-8")
            (working / "config.json").write_text('{"paper": true, "max_trades_per_day": 2}\n', encoding="utf-8")
        before = folder_snapshot(working)
        cwd = sandbox / "run"
        cwd.mkdir()
        env = {key: value for key, value in os.environ.items() if key not in ("TRADER_IN", "TRADER_ARCHIVE")}
        print("Running suite with repository trader-in " + label, flush=True)
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "discover", "-s", str(repo / "tests"), *sys.argv[1:]],
            cwd=cwd, env=env,
        )
        if folder_snapshot(working) != before:
            print("FAILED: tests created or changed files in the copied repository's trader-in", file=sys.stderr)
            return False
        return result.returncode == 0


if __name__ == "__main__":
    results = [run_suite(populated) for populated in (False, True)]
    sys.exit(0 if all(results) else 1)
