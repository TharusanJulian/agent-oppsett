import importlib.util, json, os, subprocess, sys, tempfile, unittest
from pathlib import Path
HER = Path(__file__).resolve().parent
def kjor(fil, *a):
    return subprocess.run([sys.executable, str(HER / "logg.py"), *a], capture_output=True, text=True, env={**os.environ, "ARBEIDSLOGG": str(fil)})
class Logg(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.f = Path(self.d.name) / "l.jsonl"; self.addCleanup(self.d.cleanup)
    def test_runder_legges_sammen(self):
        kjor(self.f, "ferdig", "1", "bygg=Codex", "sjekk=Claude", "funn=7", "ekte=4"); kjor(self.f, "ferdig", "1", "funn=2", "ekte=1"); kjor(self.f, "slapp", "1", "feil")
        ut = kjor(self.f).stdout
        self.assertIn("5 av 9 funn var ekte (56 %)", ut); self.assertIn("1: feil", ut); self.assertIn("Codex", ut)
    def test_avviser_feil(self):
        for a in (["funn=1", "ekte=2"], ["funn=x"], ["tull=1"], ["funn=-1"]):
            self.assertNotEqual(kjor(self.f, "ferdig", "1", *a).returncode, 0, a)
        self.assertFalse(self.f.exists())
    def test_tom_og_odelagt(self):
        self.assertIn("tom", kjor(self.f).stdout); self.f.write_text("{halv\n"); self.assertEqual(kjor(self.f).returncode, 0)
unittest.main()
