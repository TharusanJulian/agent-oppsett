import os
import signal
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

SCRIPT = str(Path(__file__).with_name("one-at-a-time.py"))
# Writes when it starts and ends, so that two jobs at once would show up as start, start.
JOB = "import sys,time; f=open(sys.argv[1],'a',buffering=1); f.write('start\\n'); time.sleep(float(sys.argv[2])); f.write('end\\n')"


class OneAtATime(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.log = Path(self.folder.name, "log")
        self.env = {**os.environ, "ONE_AT_A_TIME_LOCK": str(Path(self.folder.name, "state", "lock"))}

    def start(self, *command):
        job = subprocess.Popen([sys.executable, SCRIPT, *command], env=self.env, stderr=subprocess.PIPE, text=True)
        self.addCleanup(job.stderr.close)
        return job

    def job(self, seconds):
        return self.start(sys.executable, "-c", JOB, str(self.log), str(seconds))

    def wait_for_start(self):
        until = time.time() + 10
        while time.time() < until:
            if self.log.exists() and "start" in self.log.read_text():
                return
            time.sleep(0.02)
        self.fail("the job never started")

    def test_jobs_never_overlap(self):
        jobs = [self.job(0.2) for _ in range(4)]
        self.assertEqual([job.wait(20) for job in jobs], [0] * 4)
        self.assertEqual(self.log.read_text().split(), ["start", "end"] * 4)

    def test_says_who_it_waits_for(self):
        first = self.job(0.8)
        self.wait_for_start()
        second = self.job(0)
        self.assertEqual((first.wait(20), second.wait(20)), (0, 0))
        self.assertIn(f"process {first.pid}", second.stderr.read())

    def test_passes_the_exit_code_on(self):
        self.assertEqual(self.start(sys.executable, "-c", "raise SystemExit(7)").wait(20), 7)
        self.assertEqual(self.start("no-such-command-here").wait(20), 127)
        self.assertEqual(self.start().wait(20), 2)

    def test_stopping_it_stops_the_job_and_frees_the_lock(self):
        first = self.job(60)
        self.wait_for_start()
        first.send_signal(signal.SIGTERM)
        self.assertEqual(first.wait(20), 128 + signal.SIGTERM)
        self.assertEqual(self.job(0).wait(20), 0)

    def test_a_crash_leaves_no_lock_behind(self):
        first = self.job(1)
        self.wait_for_start()
        first.kill()
        first.wait(20)
        self.assertEqual(self.job(0).wait(20), 0)


if __name__ == "__main__":
    unittest.main()
