"""The review board (board/): ten skills that agree with each other and with docs/board-reviews/MEMBERS.md."""

import os
import re
import unittest

from _load import ROOT

BOARD = os.path.join(ROOT, "board")
SEATS = [("01", "MKT", "india-board-market"), ("02", "QNT", "india-board-quant"), ("03", "RSK", "india-board-risk"),
         ("04", "EXE", "india-board-execution"), ("05", "ENG", "india-board-engineer"),
         ("06", "SEC", "india-board-security"), ("07", "SWG", "india-board-swing"), ("08", "PSY", "india-board-coach"),
         ("09", "CMP", "india-board-compliance")]


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as fh:
        return fh.read()


def frontmatter(text):
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    return m.group(1) if m else ""


class Board(unittest.TestCase):
    def test_ten_board_skills_and_nothing_at_the_root(self):
        found = sorted(d for d in os.listdir(BOARD) if os.path.isfile(os.path.join(BOARD, d, "SKILL.md")))
        self.assertEqual(found, sorted(["india-board"] + [s[2] for s in SEATS]))
        for _, _, skill in SEATS:
            self.assertFalse(os.path.exists(os.path.join(ROOT, skill)), skill)

    def test_frontmatter_names_match_folders(self):
        for skill in ["india-board"] + [s[2] for s in SEATS]:
            fm = frontmatter(read(BOARD, skill, "SKILL.md"))
            self.assertIn("name: %s\n" % skill, fm + "\n", skill)
            self.assertGreater(len(fm), 300, skill)

    def test_every_seat_has_its_parts(self):
        for nn, code, skill in SEATS:
            text = read(BOARD, skill, "SKILL.md")
            self.assertIn("# Seat %s:" % nn, text, skill)
            self.assertIn("(code %s)" % code, text, skill)
            self.assertIn("%s-%s.md" % (nn, code.lower()), text, skill)
            for part in ("**Persona.**", "**Your question:**", "## Where to look", "## Checks",
                         "## Scorecard criteria", "## Your special sections", "member-report.md", "Read-only"):
                self.assertIn(part, text, "%s: %s" % (skill, part))
            crit = text.split("## Scorecard criteria", 1)[1].split("##", 1)[0]
            self.assertEqual(len(re.findall(r"(?m)^\d+\. ", crit)), 6, skill)
            self.assertIn("never call a", " ".join(text.split()), skill)

    def test_chair_roster_and_members_file_agree(self):
        chair = read(BOARD, "india-board", "SKILL.md")
        members = read(ROOT, "docs", "board-reviews", "MEMBERS.md")
        for nn, code, skill in SEATS:
            self.assertRegex(chair, r"\| %s \| `%s` \| %s \|" % (nn, skill, code))
            self.assertRegex(members, r"\| %s \| %s \| [^|]+ \| `/%s` \|" % (nn, code, skill))
        self.assertIn("| 10 | CHR |", members)
        for preset in ("`code`", "`weekly`", "`incident`", "`full`", "`gate`"):
            self.assertIn(preset, chair)

    def test_member_format_and_requirements_flow(self):
        fmt = read(BOARD, "india-board", "references", "member-report.md")
        for h in ("## 1. Verdict", "## 2. Scorecard", "## 3. What works", "## 4. Findings summary",
                  "## 5. Findings", "## 6. Votes", "## 7. Guidance", "## 8. Follow-up", "## 9. Recommended order"):
            self.assertIn(h, fmt)
        self.assertIn("BRQ-<CODE>-NN", fmt)
        chair = read(BOARD, "india-board", "SKILL.md")
        self.assertIn("REQ-BRD-NN", chair)
        self.assertIn("**Count:**", chair)
        self.assertIn("7/10", chair)

    def test_human_reviewers_listed(self):
        members = read(ROOT, "docs", "board-reviews", "MEMBERS.md")
        for role in ("Independent reviewer", "Chartered Accountant", "SEBI-registered adviser"):
            self.assertIn(role, members)


class ContextPackAndColab(unittest.TestCase):
    def test_context_pack_generator_and_secret_scrubbing(self):
        import json
        import tempfile
        import sys
        sys.path.insert(0, os.path.join(ROOT, "board"))
        import context_pack

        with tempfile.TemporaryDirectory() as tmp:
            wdir = os.path.join(tmp, "work")
            os.makedirs(os.path.join(wdir, "state"), exist_ok=True)
            with open(os.path.join(wdir, "config.json"), "w", encoding="utf-8") as fh:
                json.dump({"paper": True, "api_secret": "SUPERSECRET999", "budget_inr": 50000}, fh)
            out_md = os.path.join(tmp, "_context.md")
            res = context_pack.build_context_pack(
                repo_root=ROOT,
                workdir=wdir,
                date_str="2026-12-05",
                scope="weekly",
                focus="REQ-BOARD-02 test",
                run_tests=False,
                output_path=out_md,
            )
            self.assertEqual(res["date"], "2026-12-05")
            with open(out_md, encoding="utf-8") as fh:
                text = fh.read()
            self.assertNotIn("SUPERSECRET999", text)
            self.assertIn("Fill model version", text)
            self.assertIn("Requirements state", text)
            self.assertIn("Experiments variant counts", text)

    def test_colab_notebook_reproduces_local_walkforward(self):
        import json
        nb_path = os.path.join(ROOT, "colab", "walkforward_evaluation.ipynb")
        with open(nb_path, encoding="utf-8") as fh:
            nb = json.load(fh)
        self.assertGreaterEqual(len(nb["cells"]), 3)
        code = "\n".join("".join(c.get("source", [])) for c in nb["cells"] if c.get("cell_type") == "code")
        ns = {"__file__": nb_path}
        exec(compile(code, nb_path, "exec"), ns, ns)

        records = [
            {"date": "2026-10-%02d" % (d + 1), "r_multiple": 1.0 if d % 2 == 0 else -0.5, "net_inr": 475.0 if d % 2 == 0 else -275.0, "charges_inr": 25.0, "gross_inr": 500.0 if d % 2 == 0 else -250.0}
            for d in range(20)
        ]
        cfg = {"budget_inr": 50000.0, "stop_pct": 1.0}
        from india_core.eval_framework import build_reproducibility_record, chronological_splits, compute_baselines, compute_setup_metrics, walk_forward_folds

        colab_out = ns["run_archived_walkforward"](records, cfg, data_version="tape-v9", seed=77, repo_root=ROOT, rules_version="v1")
        splits = chronological_splits(records)
        dev = splits["train"] + splits["validation"]
        local_out = {
            "reproducibility": build_reproducibility_record(repo_root=ROOT, config=cfg, data_version="tape-v9", rules_version="v1", seed=77),
            "fold_count": len(walk_forward_folds(dev, train_size=3, val_size=2, step_size=2)),
            "validation_metrics": compute_setup_metrics(splits["validation"]),
            "baselines": compute_baselines(splits["validation"], capital=50000.0, seed=77),
        }
        self.assertEqual(colab_out, local_out)


if __name__ == "__main__":
    unittest.main()
