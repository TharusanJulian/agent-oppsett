"""Kjør: /usr/bin/python3 test_kvote.py"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kvote as k
import kvotevakt as v

NOW = 1_800_000_000
HALF = k.WEEK / 2  # 50 % av uken igjen


def w(used, left=HALF):
    return {"used": used, "resets_at": NOW + left, "reset_passed": False}


def lvl(five, week_used, week_left=HALF):
    return k.level(w(five, 3600), w(week_used, week_left), NOW)[0]


class Levels(unittest.TestCase):
    def test_five_hour_boundaries(self):
        self.assertEqual(lvl(74.9, 50), "normal")
        self.assertEqual(lvl(75, 50), "spar")
        self.assertEqual(lvl(89.9, 50), "spar")
        self.assertEqual(lvl(90, 50), "stopp")

    def test_margin_boundaries(self):
        self.assertEqual(lvl(0, 35), "rikelig")    # margin 15
        self.assertEqual(lvl(0, 35.1), "normal")
        self.assertEqual(lvl(0, 59.9), "normal")
        self.assertEqual(lvl(0, 60), "spar")       # margin -10

    def test_week_stop_boundary(self):
        self.assertEqual(lvl(0, 96.9), "spar")
        self.assertEqual(lvl(0, 97), "stopp")
        self.assertEqual(lvl(0, 97, 3600), "stopp")

    def test_under_24_hours(self):
        # margin her er bare ca. 10,8, så det er 24-timersregelen som slår inn
        self.assertEqual(lvl(0, 75, k.DAY - 1), "rikelig")
        self.assertEqual(lvl(0, 75, k.DAY), "normal")
        self.assertEqual(lvl(0, 75.1, k.DAY - 1), "normal")
        self.assertEqual(lvl(75, 75, k.DAY - 1), "spar")
        self.assertEqual(lvl(90, 75, k.DAY - 1), "stopp")

    def test_five_hour_beats_plenty(self):
        self.assertEqual(lvl(80, 0), "spar")
        self.assertEqual(lvl(95, 0), "stopp")

    def test_unknown_is_normal_but_known_limits_still_count(self):
        self.assertEqual(k.level(None, None, NOW), ("normal", False))
        self.assertEqual(k.level(None, w(0), NOW), ("normal", False))
        self.assertEqual(k.level(w(0), None, NOW), ("normal", False))
        self.assertEqual(k.level(w(95), None, NOW), ("stopp", False))
        self.assertEqual(k.level(None, w(99), NOW), ("stopp", False))


class Windows(unittest.TestCase):
    def test_reset_passed_counts_as_zero(self):
        for resets in (NOW - 1, NOW):
            x = k.window({"used_percent": 99, "resets_at": resets}, NOW)
            self.assertEqual((x["used"], x["reset_passed"]), (0, True))
        self.assertEqual(k.window({"used_percent": 99, "resets_at": NOW + 1}, NOW)["used"], 99)

    def test_passed_week_is_a_fresh_week(self):
        week = k.window({"used_percent": 99, "resets_at": NOW - 5}, NOW)
        self.assertEqual(k.week_margin(week, NOW), 0)
        self.assertEqual(k.level(w(0), week, NOW), ("normal", True))

    def test_bad_values_are_unknown(self):
        good = {"used_percentage": 1, "resets_at": NOW + 1}
        for bad in (None, [], "x", {}, {**good, "used_percentage": None}, {**good, "used_percentage": "5"},
                    {**good, "used_percentage": True}, {**good, "used_percentage": float("nan")},
                    {"used_percentage": 5}):
            self.assertIsNone(k.window(bad, NOW), bad)


class Recommendations(unittest.TestCase):
    def test_all(self):
        opus, sonnet = k.MODELS["claude_sterk"], k.MODELS["claude_rimelig"]
        astra, sol = k.MODELS["codex_sterk"], k.MODELS["codex_rimelig"]
        want = {
            ("claude", "rikelig"): ((opus, "xhigh"), (opus, "high")),
            ("claude", "normal"): ((opus, "high"), (sonnet, None)),
            ("claude", "spar"): ((sonnet, None), (sonnet, None)),
            ("claude", "stopp"): (None, None),
            ("codex", "rikelig"): ((astra, "high"), (astra, "high")),
            ("codex", "normal"): ((astra, "high"), (sol, "medium")),
            ("codex", "spar"): ((sol, "medium"), None),
            ("codex", "stopp"): (None, None),
        }
        for (tool, level), expected in want.items():
            r = k.recommend(tool, level)
            got = tuple(p and (p["model"], p["effort"]) for p in (r["krevende"], r["vanlig"]))
            self.assertEqual(got, expected, (tool, level))
            self.assertTrue(r["tekst"])


class Files(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.sessions = self.home / ".codex/sessions/2027/01/15"
        self.sessions.mkdir(parents=True)
        (self.home / ".claude/state").mkdir(parents=True)

    def claude(self, text, age=0):
        f = self.home / ".claude/state/statusline-last.json"
        f.write_text(text)
        os.utime(f, (NOW - age, NOW - age))

    def codex(self, name, *lines, mtime=NOW):
        f = self.sessions / name
        f.write_text("\n".join(lines) + "\n")
        os.utime(f, (mtime, mtime))

    @staticmethod
    def event(used, stamp="2027-01-15T07:00:00.000Z", **extra):  # NOW = 2027-01-15T08:00Z
        return json.dumps({"timestamp": stamp, "type": "event_msg", "payload": {
            "type": "token_count", "rate_limits": {
                "primary": {"used_percent": 1, "window_minutes": 300, "resets_at": NOW + 60},
                "secondary": {"used_percent": used, "window_minutes": 10080, "resets_at": NOW + HALF},
                **extra}}})

    def run_main(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            k.main(list(args), home=self.home, now=NOW)
        return out.getvalue()

    def result(self):
        return json.loads(self.run_main("--json"))

    def test_missing_files(self):
        r = self.result()
        for tool in ("claude", "codex"):
            self.assertEqual((r[tool]["nivå"], r[tool]["ukjent"], r[tool]["uke"]), ("normal", True, None))
        self.assertIn("ukjent", self.run_main())

    def test_malformed_claude(self):
        for text in ("", "{", "[]", "null", "{}", '{"rate_limits": null}', '{"rate_limits": {"five_hour": 3}}'):
            self.claude(text)
            self.assertTrue(self.result()["claude"]["ukjent"], text)

    def test_claude_ok_and_age(self):
        text = json.dumps({"rate_limits": {
            "five_hour": {"used_percentage": 26, "resets_at": NOW + 60},
            "seven_day": {"used_percentage": 15, "resets_at": NOW + HALF}}})
        self.claude(text, age=12 * k.HOUR)
        r = self.result()["claude"]
        self.assertEqual((r["nivå"], r["uke"]["igjen_prosent"], r["gammel"]), ("rikelig", 85, False))
        self.claude(text, age=12 * k.HOUR + 1)
        self.assertTrue(self.result()["claude"]["gammel"])
        self.assertIn("gamle tall", self.run_main())

    def test_codex_skips_malformed_lines(self):
        self.codex("a.jsonl", self.event(40), '{"rate_limits": broken', '"rate_limits"',
                   '{"payload": {"rate_limits": null}}', '{"payload": null, "x": "rate_limits"}',
                   self.event(99, stamp="not a date"), '{"timestamp": "2027-01-15T07:')
        self.assertEqual(self.result()["codex"]["uke"]["igjen_prosent"], 60)

    def test_codex_newest_event_wins_over_newest_file(self):
        self.codex("new-file.jsonl", self.event(10, "2027-01-15T01:00:00Z"), mtime=NOW)
        self.codex("old-file.jsonl", self.event(20, "2027-01-15T05:00:00Z"), self.event(30, "2027-01-15T06:00:00Z"),
                   mtime=NOW - 100)
        self.assertEqual(self.result()["codex"]["uke"]["igjen_prosent"], 70)

    def test_codex_highest_use_in_the_same_window_wins(self):
        """Flere jobber samtidig: en jobb som har ventet, melder et lavere tall enn det som er sant."""
        def five(used, resets):
            return {"used_percent": used, "window_minutes": 300, "resets_at": resets}
        self.codex("full.jsonl", self.event(60, "2027-01-15T07:00:00Z", primary=five(100, NOW + 3000)))
        self.codex("treg.jsonl", self.event(58, "2027-01-15T07:01:00Z", primary=five(85, NOW + 3002)))
        self.codex("forrige-vindu.jsonl", self.event(40, "2027-01-15T01:00:00Z", primary=five(99, NOW - 9000)))
        r = self.result()["codex"]
        self.assertEqual((r["fem_timer"]["igjen_prosent"], r["uke"]["igjen_prosent"]), (0, 40))

    def test_codex_lower_use_after_a_reset_is_believed(self):
        def five(used, resets):
            return {"used_percent": used, "window_minutes": 300, "resets_at": resets}
        self.codex("gammel.jsonl", self.event(40, "2027-01-15T02:00:00Z", primary=five(100, NOW - 9000)))
        self.codex("ny.jsonl", self.event(40, "2027-01-15T07:00:00Z", primary=five(5, NOW + 9000)))
        self.assertEqual(self.result()["codex"]["fem_timer"]["igjen_prosent"], 95)

    def test_codex_line_across_chunks(self):
        old = k.CHUNK
        self.addCleanup(setattr, k, "CHUNK", old)
        self.codex("a.jsonl", self.event(40), "x" * 500, "y" * 500)
        for k.CHUNK in (1, 7, 64, 1000):
            self.assertEqual(self.result()["codex"]["uke"]["igjen_prosent"], 60)

    def test_codex_windows_go_by_length(self):
        self.codex("a.jsonl", self.event(0, primary={"used_percent": 50, "window_minutes": 10080,
                                                      "resets_at": NOW + HALF}, secondary=None))
        r = self.result()["codex"]
        self.assertEqual((r["uke"]["igjen_prosent"], r["fem_timer"], r["ukjent"]), (50, None, True))

    def test_output_is_short_and_leaks_nothing(self):
        self.claude('{"secret": "HEMMELIG"}')
        self.codex("a.jsonl", self.event(40, plan_type="HEMMELIG"))
        for args in ((), ("--json",)):
            self.assertNotIn("HEMMELIG", self.run_main(*args))
        self.assertLessEqual(len(self.run_main().splitlines()), 4)

    def test_exit_code_zero_without_data(self):
        script = str(Path(k.__file__).resolve())
        for home in (self.home, self.home / "finnes-ikke"):
            p = subprocess.run(["/usr/bin/python3", "-I", script], env={"HOME": str(home), "LC_ALL": "C"},
                               capture_output=True)
            self.assertEqual((p.returncode, p.stderr), (0, b""))
            self.assertIn("ukjent", p.stdout.decode())


class Guard(unittest.TestCase):
    def run_steps(self, *lefts, gap=60):
        points, warned, out = [], set(), []
        for i, left in enumerate(lefts):
            out.append(v.step("Codex", left, points, i * gap, warned, 15))
        return out

    def test_warns_once_and_stops_at_the_limit(self):
        out = self.run_steps(47, 30, 24, 20, 15)
        self.assertEqual([bool(text) for text, _ in out], [False, False, True, False, True])
        self.assertEqual([done for _, done in out], [False] * 4 + [True])

    def test_says_how_long_it_lasts(self):
        self.assertIn("ca. 4 min", self.run_steps(36, 30, 24)[2][0])

    def test_unknown_is_silent_and_a_reset_starts_over(self):
        out = self.run_steps(None, 24, 100, 24)
        self.assertEqual([bool(text) for text, _ in out], [False, True, False, True])


if __name__ == "__main__":
    unittest.main()
