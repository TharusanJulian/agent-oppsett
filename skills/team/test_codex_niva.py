"""Kjør: python3 test_codex_niva.py"""
import contextlib
import io
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import codex_niva as c
import kvote as k

NOW = 1_800_000_000
STERK, RIMELIG = k.MODELS["codex_sterk"], k.MODELS["codex_rimelig"]


def codex(five=10, week=50, known=True):
    data = {"five": {"used_percent": five, "resets_at": NOW + 3600}, "week": {"used_percent": week, "resets_at": NOW + k.WEEK / 2}, "ts": NOW}
    return k.assess("codex", data if known else None, NOW)


class Valg(unittest.TestCase):
    def test_level_follows_the_job(self):
        self.assertEqual(c.velg("kontroll", codex())[:2], (RIMELIG, "medium"))
        self.assertEqual(c.velg("bygg", codex())[:2], (RIMELIG, "high"))
        self.assertEqual(c.velg("risiko", codex())[:2], (STERK, "high"))
        self.assertEqual(c.velg("full", codex())[:2], (STERK, "xhigh"))

    def test_low_quota_saves_on_everything_but_risk(self):
        low = codex(five=80)
        self.assertEqual(low["nivå"], "spar")
        self.assertEqual(c.velg("bygg", low)[:2], (RIMELIG, "medium"))
        self.assertEqual(c.velg("full", low)[:2], (STERK, "high"))
        self.assertEqual(c.velg("risiko", low)[:2], (STERK, "high"))

    def test_extra_high_needs_both_windows(self):
        self.assertEqual(c.velg("full", codex(five=50, week=60))[1], "xhigh")
        self.assertEqual(c.velg("full", codex(five=51))[1], "high")
        self.assertEqual(c.velg("full", codex(week=61))[1], "high")
        self.assertEqual(c.velg("full", codex(known=False))[1], "high")

    def test_empty_starts_nothing(self):
        for jobb in ("kontroll", "bygg", "risiko", "full"):
            self.assertIsNone(c.velg(jobb, codex(five=95)))

    def test_unknown_quota_still_gives_an_answer(self):
        self.assertEqual(c.velg("kontroll", codex(known=False))[:2], (RIMELIG, "medium"))


class Auto(unittest.TestCase):
    def test_risky_paths(self):
        for f in ("supabase/migrations/1_x.sql", "app/auth.py", "lib/account/delete.ts", "app/login/page.tsx", "db/seed.sql", "lib/security/csp.ts", "api/session-store.ts"):
            self.assertEqual(c.finn_jobb(["README.md", f], 3), "risiko", f)

    def test_harmless_paths_go_by_size(self):
        files = ["docs/authors.md", "components/Button.tsx", "lib/tokenizer.ts", "lib/i18n/en/account.ts", "docs/security/plan.md", "lib/auth.test.ts", "tests/test_login.py"]
        self.assertEqual(c.finn_jobb(files, 1499), "kontroll")
        self.assertEqual(c.finn_jobb(files, 1500), "bygg")
        self.assertEqual(c.finn_jobb([], 0), "kontroll")

    def test_reads_the_branch_the_working_tree_and_new_files(self):
        here = os.getcwd()
        with tempfile.TemporaryDirectory() as d:
            def git(*a):
                subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@example.com", "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *a], cwd=d, check=True, capture_output=True)
            git("init", "-q", "-b", "main")
            Path(d, "a.txt").write_text("1\n")
            git("add", "."), git("commit", "-qm", "a"), git("update-ref", "refs/remotes/origin/main", "HEAD")
            Path(d, "b.txt").write_text("1\n2\n")
            git("add", "."), git("commit", "-qm", "b")
            Path(d, "a.txt").write_text("1\n2\n")
            Path(d, "ny.txt").write_text("1\n2\n3\n")
            try:
                os.chdir(d)
                files, lines = c.endringer()
            finally:
                os.chdir(here)
        self.assertEqual((sorted(files), lines), (["a.txt", "b.txt", "ny.txt"], 6))


class Start(unittest.TestCase):
    def run_main(self, *argv, data=None):
        err = io.StringIO()
        with mock.patch.object(c.kvote, "read_codex", return_value=data), mock.patch.object(c.os, "execvp") as start, \
                mock.patch.object(c, "endringer", return_value=(["a.sql"], 1)), contextlib.redirect_stderr(err):
            code = c.main(argv, home="/nowhere", now=NOW)
        return code, start, err.getvalue()

    def test_options_go_after_exec_and_the_rest_is_untouched(self):
        _, start, _ = self.run_main("kontroll", "exec", "--sandbox", "read-only", "les; rm -rf x")
        start.assert_called_once_with("codex", ["codex", "exec", "-m", RIMELIG, "-c", "model_reasoning_effort=medium", "--sandbox", "read-only", "les; rm -rf x"])

    def test_without_a_job_it_looks_at_the_changes(self):
        _, start, said = self.run_main()
        self.assertEqual(start.call_args[0][1], ["codex", "-m", STERK, "-c", "model_reasoning_effort=high"])
        self.assertIn("risiko", said)

    def test_show_starts_nothing(self):
        code, start, said = self.run_main("bygg", "--vis")
        self.assertEqual(code, 0)
        start.assert_not_called()
        self.assertIn(f"{RIMELIG} high", said)

    def test_used_up_starts_nothing_and_says_when(self):
        data = {"five": {"used_percent": 99, "resets_at": NOW + 3600}, "week": {"used_percent": 20, "resets_at": NOW + 9999}, "ts": NOW}
        code, start, said = self.run_main("risiko", "exec", "x", data=data)
        self.assertEqual(code, c.TOMT)
        start.assert_not_called()
        self.assertIn("nullstilles", said)


if __name__ == "__main__":
    unittest.main()
