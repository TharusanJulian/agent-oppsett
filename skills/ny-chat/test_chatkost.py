import json, tempfile, unittest
from pathlib import Path
from chatkost import svar, tabell
def linje(navn, **bruk): return json.dumps({"type": "assistant", "message": {"id": navn, "usage": bruk}})
class Chatkost(unittest.TestCase):
    def les(self, *linjer):
        with tempfile.TemporaryDirectory() as d:
            (Path(d) / "a.jsonl").write_text("\n".join(linjer)); return list(svar(d))
    def test_vekter(self):
        self.assertEqual(self.les(linje("1", input_tokens=10, cache_creation_input_tokens=100, cache_read_input_tokens=1000)), [(1110, 235.0)])
        self.assertEqual(self.les(linje("1", cache_creation_input_tokens=100, cache_creation={"ephemeral_1h_input_tokens": 100})), [(100, 200.0)])
    def test_lesing_etter_modell(self):
        rad = json.loads(linje("1", cache_read_input_tokens=1000))
        for modell, kost in (("claude-opus-5-6", 50), ("claude-fable-5-2", 25), ("claude-opus-4-8", 100)):
            rad["message"]["model"] = modell
            self.assertEqual(self.les(json.dumps(rad)), [(1000, kost)])
    def test_samme_svar_telles_en_gang(self):
        self.assertEqual(len(self.les(linje("1", input_tokens=5), linje("1", input_tokens=5), linje("2", input_tokens=5))), 2)
    def test_taler_odelagte_linjer(self):
        self.assertEqual(self.les('{"usage" halv', '{"usage": 1}', linje("1"), '{"message": {"id": "x", "usage": null}}'), [])
    def test_tabell(self):
        self.assertEqual(tabell([(10_000, 1), (300_000, 3)]), [("0–50k", 1, 1.0, 50.0, 25.0), ("over 250k", 1, 3.0, 50.0, 75.0)])
unittest.main()
