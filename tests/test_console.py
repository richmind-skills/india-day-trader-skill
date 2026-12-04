"""Every tool prints the rupee sign. A Windows console uses cp1252, which cannot encode it, so the
tools must switch their own output to UTF-8 instead of crashing with UnicodeEncodeError."""

import os
import subprocess
import sys
import tempfile
import shutil
import unittest

from _load import ROOT, FIX

TOOLS = ["india-alerts/alerts.py", "india-allocate/allocate.py", "india-analyst/results.py",
         "india-autopilot/autopilot.py", "india-broker/ticket.py", "india-budget/size.py",
         "india-entry/entry.py", "india-exit/exit.py", "india-insiders/insiders.py",
         "india-news/news.py", "india-paper/paper.py", "india-profile/profile.py",
         "india-risk/check.py", "india-scanner/scan.py", "india-timemachine/timemachine.py"]

SDIR = os.path.join(FIX, "india-scanner")
NSE = os.path.join(SDIR, "nse")
FO = os.path.join(FIX, "shared", "fo_mktlots-2026-10-23.csv")
WALL = os.path.join(SDIR, "nifty50-5m-2026-10-19.json.gz")


class Console(unittest.TestCase):
    def test_every_tool_writes_utf8_when_run(self):
        for rel in TOOLS:
            with open(os.path.join(ROOT, rel), encoding="utf-8") as fh:
                src = fh.read()
            main_block = src[src.index('if __name__ == "__main__":'):]
            self.assertIn('reconfigure(encoding="utf-8"', main_block, rel)

    def test_scanner_prints_rupees_on_a_cp1252_console(self):
        d = tempfile.mkdtemp()
        try:
            uni = os.path.join(d, "universe.txt")
            env = dict(os.environ, PYTHONIOENCODING="cp1252")   # what a Windows console gives
            scan = os.path.join(ROOT, "india-scanner", "scan.py")
            for argv in (["universe", "--offline", NSE, "--out", uni, "--fo-list", FO],
                         ["orb", "--offline", WALL, "--now", "2026-10-19 10:15", "--universe", uni,
                          "--no-write"]):
                p = subprocess.run([sys.executable, scan] + argv, cwd=d, env=env,
                                   stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                err = p.stderr.decode("utf-8", "replace")
                self.assertEqual(p.returncode, 0, err)
                self.assertNotIn("UnicodeEncodeError", err)
            self.assertIn("₹", p.stdout.decode("utf-8"))
        finally:
            shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
