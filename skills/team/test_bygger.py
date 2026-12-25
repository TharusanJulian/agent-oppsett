import unittest

import bygger_hook
import kvote

NOW = 1_800_000_000


def result(claude, codex, claude_reset=3, codex_reset=6):
    def side(tool, five, week, days):
        return kvote.assess(tool, {"five": {"used_percent": 100 - five, "resets_at": NOW + 3600},
                                   "week": {"used_percent": 100 - week, "resets_at": NOW + days * 86400}, "ts": NOW}, NOW)
    return {"claude": side("claude", *claude, claude_reset), "codex": side("codex", *codex, codex_reset)}


class NextBuilder(unittest.TestCase):
    def test_the_evening_the_user_had_to_point_it_out(self):
        r = result((34, 48), (78, 70))
        self.assertEqual(r["codex"]["nivå"], "spar")
        self.assertEqual(kvote.next_builder(r)[0], "codex")
        self.assertIn("Neste byggejobb: Codex", kvote.render(r, NOW))

    def test_claude_when_codex_has_least(self):
        self.assertEqual(kvote.next_builder(result((80, 60), (40, 30)))[0], "claude")

    def test_about_equal_uses_what_resets_first(self):
        self.assertEqual(kvote.next_builder(result((60, 60), (65, 65)))[0], "claude")

    def test_never_one_that_is_nearly_empty(self):
        self.assertEqual(kvote.next_builder(result((20, 90), (30, 30)))[0], "codex")
        self.assertIsNone(kvote.next_builder(result((10, 90), (10, 90))))

    def test_unknown_numbers_give_no_advice(self):
        r = {"claude": kvote.assess("claude", None, NOW), "codex": kvote.assess("codex", None, NOW)}
        self.assertIsNone(kvote.next_builder(r))


class Hook(unittest.TestCase):
    def test_reminds_only_when_a_claude_agent_can_build_and_codex_has_most(self):
        r = result((34, 48), (78, 70))
        event = {"tool_name": "Agent", "tool_input": {"subagent_type": "general-purpose"}}
        self.assertIn("Codex", bygger_hook.message(event, r))
        self.assertIsNone(bygger_hook.message({"tool_name": "Agent", "tool_input": {"subagent_type": "Explore"}}, r))
        self.assertIsNone(bygger_hook.message(event, result((90, 90), (30, 30))))


if __name__ == "__main__":
    unittest.main()
