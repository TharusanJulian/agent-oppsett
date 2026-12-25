import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = str(Path(__file__).with_name("neste_chat.py"))


class NesteChat(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name)
        (self.home / "handover").mkdir()
        self.file = self.home / "handover" / "butikk-søk.md"
        self.file.write_text("HEMMELIG INNHOLD", encoding="utf-8")
        self.note = self.home / "state" / "neste-chat.json"

    def run_it(self, *args):
        return subprocess.run([sys.executable, SCRIPT, *args], input="{}", capture_output=True, text=True,
                              env={**os.environ, "CLAUDE_CONFIG_DIR": str(self.home), "PYTHONIOENCODING": "utf-8"})

    def test_tells_the_new_chat_once(self):
        self.assertEqual(self.run_it("sett", str(self.file)).returncode, 0)
        told = json.loads(self.run_it().stdout)
        self.assertIn("butikk-søk.md", told["systemMessage"])
        self.assertIn(str(self.file.resolve()), told["hookSpecificOutput"]["additionalContext"])
        self.assertNotIn("HEMMELIG", json.dumps(told, ensure_ascii=False))
        self.assertEqual(self.run_it().stdout, "")

    def test_an_ordinary_clear_stays_empty(self):
        done = self.run_it()
        self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""))

    def test_an_old_note_is_dropped(self):
        self.run_it("sett", str(self.file))
        self.note.write_text(json.dumps({"file": str(self.file), "saved": time.time() - 3600}), encoding="utf-8")
        self.assertEqual(self.run_it().stdout, "")
        self.assertFalse(self.note.exists())

    def test_a_broken_note_or_a_deleted_file_is_silent(self):
        self.note.parent.mkdir()
        for text in ("{", "[]", '{"file": 3, "saved": "x"}', json.dumps({"file": str(self.home / "handover" / "borte.md"), "saved": time.time()})):
            self.note.write_text(text, encoding="utf-8")
            done = self.run_it()
            self.assertEqual((done.returncode, done.stdout, done.stderr), (0, "", ""), text)

    def test_only_handover_files(self):
        outside = self.home / "privat.md"
        outside.write_text("x", encoding="utf-8")
        for name in (str(outside), str(self.home / "handover" / ".." / "privat.md"), str(self.home / "handover")):
            self.assertEqual(self.run_it("sett", name).returncode, 1, name)
        self.assertFalse(self.note.exists())


if __name__ == "__main__":
    unittest.main()
