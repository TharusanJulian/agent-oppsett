import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = str(Path(__file__).with_name("chatvakt.py"))


def answer(tokens, **more):
    return json.dumps({"type": "assistant", "message": {"content": "HEMMELIG", "usage": {
        "input_tokens": 4, "cache_creation_input_tokens": 1000, "cache_read_input_tokens": tokens - 1004}}, **more})


class ChatVakt(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        self.chat = self.home / "chat.jsonl"

    def ask(self, *lines, prompt="bygg en ny skjerm", session="a", raw=None):
        if lines:
            self.chat.write_text("\n".join(lines) + "\n", encoding="utf-8")
        event = {"session_id": session, "transcript_path": str(self.chat), "prompt": prompt}
        done = subprocess.run([sys.executable, SCRIPT], input=raw if raw is not None else json.dumps(event), capture_output=True,
                              text=True, env={**os.environ, "CLAUDE_CONFIG_DIR": str(self.home), "PYTHONIOENCODING": "utf-8"})
        self.assertEqual((done.returncode, done.stderr), (0, ""))
        return json.loads(done.stdout) if done.stdout else None

    def test_is_silent_in_a_short_chat(self):
        self.assertIsNone(self.ask(answer(149_000)))

    def test_tells_the_user_once_and_the_agent_every_time(self):
        first = self.ask(answer(151_000))
        self.assertIn("151 000", first["systemMessage"])
        self.assertIn("ny-chat", first["hookSpecificOutput"]["additionalContext"])
        self.assertEqual(first["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit")
        again = self.ask(answer(190_000))
        self.assertNotIn("systemMessage", again)
        self.assertIn("ny-chat", again["hookSpecificOutput"]["additionalContext"])
        self.assertIn("systemMessage", self.ask(answer(251_000)))

    def test_a_summary_does_not_make_the_chat_new(self):
        self.ask(answer(200_000))
        after = self.ask(answer(40_000))
        self.assertIn("ny-chat", after["hookSpecificOutput"]["additionalContext"])
        self.assertNotIn("systemMessage", after)

    def test_each_chat_is_counted_by_itself(self):
        self.ask(answer(200_000))
        self.assertIsNone(self.ask(answer(40_000), session="b"))

    def test_uses_the_newest_answer_in_the_main_chat(self):
        self.assertIsNone(self.ask(answer(200_000), answer(30_000), answer(300_000, isSidechain=True)))

    def test_leaves_commands_and_automatic_messages_alone(self):
        for prompt in ("/ny-chat", "  /clear", "<task-notification>ferdig</task-notification>"):
            self.assertIsNone(self.ask(answer(200_000), prompt=prompt))

    def test_never_repeats_what_is_in_the_chat(self):
        self.assertNotIn("HEMMELIG", json.dumps(self.ask(answer(200_000))))
        self.assertNotIn("HEMMELIG", (self.home / "state" / "chatvakt.json").read_text())

    def test_finds_the_answer_behind_a_large_picture_and_stays_fast(self):
        start = time.time()
        found = self.ask(answer(200_000), json.dumps({"type": "user", "picture": "x" * 12_000_000}))
        self.assertIsNotNone(found)
        self.assertLess(time.time() - start, 3)

    def test_a_reminder_never_stops_the_work(self):
        self.assertIsNone(self.ask(raw="ikke json"))
        self.assertIsNone(self.ask())
        self.assertIsNone(self.ask("ødelagt {", '{"type":"assistant","message":{"usage":null}}'))
        (self.home / "state").mkdir(exist_ok=True)
        (self.home / "state" / "chatvakt.json").write_text("[1]")
        self.assertIsNotNone(self.ask(answer(200_000)))


if __name__ == "__main__":
    unittest.main()
