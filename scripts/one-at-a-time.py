#!/usr/bin/env python3
"""Run a heavy command, but wait first if another one is running on this machine.

    python3 scripts/one-at-a-time.py npm test

The system holds the lock and lets go of it when this process ends, also after a crash,
so there is never an old lock file to clean up. Works on macOS and Linux.
"""
import fcntl
import os
import signal
import subprocess
import sys
from pathlib import Path

LOCK = Path(os.environ.get("ONE_AT_A_TIME_LOCK", "~/.claude/state/one-at-a-time.lock")).expanduser()


def main(command):
    if not command:
        print("Usage: one-at-a-time.py <command> [arguments]", file=sys.stderr)
        return 2
    LOCK.parent.mkdir(parents=True, exist_ok=True)
    with open(LOCK, "a+", encoding="utf-8") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            lock.seek(0)
            print(f"Waiting for another heavy job: {lock.read().strip() or 'unknown'}", file=sys.stderr, flush=True)
            fcntl.flock(lock, fcntl.LOCK_EX)
        # The folder and process are enough to find the job. The command itself may hold secrets.
        lock.truncate(0)
        lock.write(f"{Path.cwd().name} (process {os.getpid()})\n")
        lock.flush()
        try:
            job = subprocess.Popen(command)
        except OSError as error:
            print(f"Could not start {command[0]}: {error.strerror}", file=sys.stderr)
            return 127
        for name in (signal.SIGINT, signal.SIGTERM):
            signal.signal(name, lambda number, _frame: job.send_signal(number))
        code = job.wait()
        return code if code >= 0 else 128 - code


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
